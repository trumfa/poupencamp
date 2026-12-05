# -*- coding: utf-8 -*-
"""Ordino: les fitxes de les unitats d'actuació de la revisió excepcional del POUP d'Ordino
(volum II, «Normes urbanístiques. Fitxes unitats d'actuació», aprovació definitiva, octubre 2025),
amb la 1a modificació (febrer 2026), que substitueix algunes fitxes.

    python scripts/ordino/fitxes.py VOLII.pdf [MODIFICACIO.pdf ...] > norma/ordino/fitxes.json

Cada fitxa és una pàgina de text (girada 90°) i, darrere, el plànol de qualificació amb la unitat
ressaltada. El text es llegeix per posició: dues columnes, i a cada una etiquetes a l'esquerra i
valors a la dreta; la taula de sistemes i zones, per files.
"""
import json, re, sys
import pymupdf

def linies(p):
    m = p.rotation_matrix
    L = []
    for b in p.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ''.join(s['text'] for s in l['spans']).replace(' ', ' ').strip()
            if t:
                r = pymupdf.Rect(l['bbox']) * m
                L.append((r.y0, r.x0, r.x1, t, l['spans'][0]['size']))
    # files: les línies a menys de 3 pt d'alçada són de la mateixa fila (una etiqueta i el seu valor
    # no sempre comencen exactament a la mateixa y), i dins la fila, d'esquerra a dreta
    L.sort(key=lambda x: x[0])
    files, out = [], []
    for x in L:
        if files and x[0] - files[-1][0][0] < 3: files[-1].append(x)
        else: files.append([x])
    for f in files: out += sorted(f, key=lambda x: x[1])
    return [x[:4] for x in out], [x for x in out]

NUM = lambda s: float(s.replace('.', '').replace(',', '.')) if s and re.match(r'^-?[\d.]+,?\d*$', s) else None
def m2(s):
    m = re.search(r'([\d.]+,\d+)\s*m', s or '')
    return NUM(m.group(1)) if m else None

def columna(L, x0, x1, labx, valx):
    """seccions → {etiqueta: valor} i text lliure, d'una columna"""
    sec, out = None, {}
    lab, labtxt, vals, ultim_y, ultim_lab_y = None, [], [], -99, -99
    def tanca():
        nonlocal lab, labtxt, vals
        if labtxt:
            k = ' '.join(labtxt).strip()
            if vals or k:
                d = out.setdefault(sec, {'_text': []})
                d[k] = (d.get(k, '') + ' ' + ' '.join(vals)).strip() if k in d else ' '.join(vals).strip()
        labtxt, vals = [], []
    for y, a, b, t in L:
        if a < x0 or a >= x1: continue
        if re.match(r'^\d\.\s+[A-ZÀ-Ú]', t) and a < labx + 5:
            tanca(); sec = re.sub(r'^\d\.\s+', '', t).strip(); out.setdefault(sec, {'_text': []}); ultim_y = y; continue
        if sec is None: continue
        llarg = b > valx + 60
        d_ = out.get(sec, {}).get('_text', [])
        if not llarg and not labtxt and d_ and (t[:1].islower() or (t.rstrip().endswith('.') and re.search(r'\b(aquest|al|als|de|del|el|la|les|els|en|i|amb|per|a)$', d_[-1].strip()))) and y - ultim_y < 13 and not re.search(r'[.:;!?]\s*$', d_[-1]):
            d_[-1] += ' ' + t; ultim_y = y; continue          # final curt d'un paràgraf («aquest POUP.»), no una etiqueta
        if a < valx - 8 and not llarg:                      # etiqueta (pot ocupar dues línies)
            if labtxt and ((not vals and y - ultim_lab_y < 14) or (t[:1].islower() and y - ultim_lab_y < 14)): labtxt.append(t)
            else: tanca(); labtxt = [t]
            ultim_lab_y = y; ultim_y = y
        elif a >= valx - 8:                                  # valor de l'etiqueta
            if labtxt: vals.append(t)
            else: out[sec]['_text'].append(t)
            ultim_y = y
        else:                                                # paràgraf a l'alçada de l'etiqueta
            if labtxt and (not vals or y - ultim_y < 13): vals.append(t)
            else:
                tanca()
                d = out[sec]['_text']
                if d and y - ultim_y < 13: d[-1] += ' ' + t
                else: d.append(t)
            ultim_y = y
    tanca()
    return out

def taula(L, x1, valL=190):
    """files de la taula de sistemes i zones i dels paràmetres que la segueixen (columna esquerra)"""
    files = []
    for y, a, b, t in L:
        if a >= x1: continue
        if files and abs(files[-1][0] - y) < 3: files[-1][1].append((a, t))
        else: files.append([y, [(a, t)]])
    ini = next((i for i, (y, c) in enumerate(files) if any('Reserves sòl públic' in t for a, t in c)), None)
    if ini is None: return {}, {}
    sistemes, zones, params, grup, actual = [], [], {}, None, 'sis'
    fi_taula = False
    for y, c in files[ini:]:
        c.sort()
        txt = ' '.join(t for a, t in c)
        if 'Reserves sòl públic' in txt: actual = 'sis'; continue
        if "Sòl d'aprofitament privat" in txt: actual = 'zon'; continue
        if re.match(r'^\d\.\s', txt): break
        if not fi_taula:
            # codi i nom: de vegades el codi és doble («ZU1 i ZU2», «Z2C/ Z2B», «ZAE / E») i va enganxat al nom
            # o desplaçat de columna: s'ajunten i se separen pel patró dels codis
            junt = ' '.join(t for a, t in c if a < valL + 205 and not t.startswith('Total')).strip()
            mc = re.match(r'^((?:[A-Z][A-Z0-9]*[a-z]?\s*(?:/|\bi\b)?\s*)+?)\s+((?:Zona|Sistema|Total|Zones|TOTAL)\b.*)$', junt)
            if mc: codi, nom = re.sub(r'\s*/\s*', '/', mc.group(1).strip()), mc.group(2).strip()
            else:
                codi = next((t for a, t in c if a < valL - 4 and not t.startswith('Total')), '')
                nom = next((t for a, t in c if valL - 4 <= a < valL + 205), '')
            nums = [t for a, t in c if a >= valL + 205]
            sup = next((m2(t) for t in nums if 'm²' in t or 'm2' in t), None)
            pcts = [t for t in nums if '%' in t]
            fila = {'codi': codi, 'nom': nom, 'sup': sup, 'pct': pcts[0] if pcts else None, 'pct_ch': pcts[1] if len(pcts) > 1 else None}
            if nom.startswith('TOTAL ÀMBIT'): params['total_ambit'] = sup; fi_taula = True; continue
            if nom.startswith('Total sòl públic'): params['total_public'] = sup; params['pct_public'] = fila['pct']; continue
            if nom.startswith('Total sòl privat'): params['total_privat'] = sup; params['pct_privat'] = fila['pct']; continue
            if nom: (sistemes if actual == 'sis' else zones).append(fila)
            continue
        # després de la taula: Edificabilitat, Densitat, Condicions d'ús…
        lab = next((t for a, t in c if a < valL - 40), None)
        if lab: grup = lab
        nom = next((t for a, t in c if valL - 4 <= a < valL + 205), None)
        val = ' '.join(t for a, t in c if a >= valL + 205)
        if nom and len(nom) > 60 and not val: params[(grup or '') + ' (text)'] = nom
        elif nom: params[nom] = val
        elif lab and val: params[lab] = val
    # «Cessió de sistemes» (P-E-A) és la suma de les files P, E i A quan aquestes hi són amb superfície; si no, és l'única fila
    det = [f for f in sistemes if f['codi'] in ('P', 'E', 'A') and f.get('sup')]
    for f in sistemes:
        if det and (f['nom'].startswith('Cessió de sistemes') or re.match(r'^[A-Z](-[A-Z])+$', f['codi'])): f['subtotal'] = True
    return {'sistemes': sistemes, 'zones': zones}, params

def capcalera(LL):
    # la capçalera és la línia de lletra més gran de dalt de tot («UA 02A», «PAU A», «SUC 17»)
    dalt = [x for x in LL if x[0] < 130]
    if not dalt: return '', ''
    g = max(dalt, key=lambda x: x[4])
    if g[4] < 9: return '', ''
    cap = [x[3] for x in dalt if abs(x[0] - g[0]) < 3 and x[1] < 300]
    cls = next((x[3] for x in dalt if abs(x[0] - g[0]) < 4 and 300 <= x[1] < 620), '')
    return ' '.join(cap).strip(), cls.strip()

def columnes(L):
    """on comencen les etiquetes i els valors de cada columna (canvia una mica d'una fitxa a l'altra)"""
    import collections
    amb = next((x for x in L if x[3].startswith('Àmbit territorial')), None)
    labL = amb[1] if amb else 80
    valL = next((x[1] for x in L if amb and abs(x[0] - amb[0]) < 3 and x[1] > labL + 40), labL + 110)
    dre = [x for x in L if x[1] >= 600]
    llargs = collections.Counter(round(x[1]) for x in dre if x[2] - x[1] > 200)
    valR = llargs.most_common(1)[0][0] if llargs else 768
    curts = collections.Counter(round(x[1]) for x in dre if valR - 160 < x[1] < valR - 15 and not re.match(r'^\d\.\s', x[3]))
    labR = curts.most_common(1)[0][0] if curts else valR - 110
    return labL, valL, labR, valR

def fitxa_de(pages, doc, origen):
    L = []
    for i, pg in enumerate(pages):
        for y, a, b, t in linies(doc[pg])[0]:
            L.append((y + i * 2000, a, b, t))
    nomcap, cls = capcalera(linies(doc[pages[0]])[1])
    labL, valL, labR, valR = columnes([x for x in L if x[0] < 2000])
    esq = columna(L, 30, 600, labL, valL)
    dre = columna(L, 600, 2000, labR, valR)
    taules, params = taula([x for x in L if x[0] < 2000], 600, valL)
    sec = {**esq, **{k: v for k, v in dre.items() if k not in esq}}
    for k, v in dre.items():
        if k in esq: esq[k].update({kk: vv for kk, vv in v.items() if kk != '_text'}); esq[k]['_text'] += v['_text']
    amb = sec.get('ÀMBIT', {})
    return {'capcalera': nomcap, 'classe_text': cls, 'pagines': [p + 1 for p in pages], 'origen': origen,
            'ambit_territorial': amb.get('Àmbit territorial', ''), 'descripcio': amb.get('Descripció i delimitació', '') or ' '.join(amb.get('_text', [])),
            'superficie_m2': m2(amb.get('Superfície', '')) or params.get('total_ambit'),
            'objectius': [t for t in sec.get('OBJECTIUS', {}).get('_text', [])],
            'taula': taules, 'parametres': {k: v for k, v in params.items() if not k.startswith('total') and not k.startswith('pct')},
            'totals': {k: v for k, v in params.items() if k.startswith('total') or k.startswith('pct')},
            'seccions': {k: {kk: vv for kk, vv in v.items() if kk != '_text' and vv} | ({'_text': v['_text']} if v.get('_text') else {})
                         for k, v in sec.items() if k not in ('ÀMBIT', 'OBJECTIUS', "CONDICIONS D'ORDENACIÓ, EDIFICACIÓ I ÚS")}}

def llegeix(path, origen):
    doc = pymupdf.open(path)
    fitxes, hab, i = [], None, 0
    n = doc.page_count
    while i < n:
        p = doc[i]
        t = p.get_text()
        if re.search(r'UA HÀBITAT (URBÀ|RURAL)', t) and len(t) < 200:
            hab = 'urbà' if 'URBÀ' in t.split('SECTORS')[0] else 'rural'
            if 'PP APROVAT' in t: hab = None
        if "Plans d'execució" in t and len(t) > 400:
            pages = [i]
            j = i + 1
            # pàgines de continuació (text sense capçalera de fitxa) i, després, el plànol
            while j < n:
                tj = doc[j].get_text()
                if "Plans d'execució" in tj and capcalera(linies(doc[j])[1])[0]: break
                if len(tj) > 1500 and len(doc[j].get_drawings()) < 3000: pages.append(j); j += 1; continue
                break
            # el plànol de qualificació: la pàgina següent, si no és una altra fitxa (número de pàgina, d'1)
            planol = j + 1 if j < n and "Plans d'execució" not in doc[j].get_text() else None
            f = fitxa_de(pages, doc, origen)
            f['planol'] = planol; f['habitat'] = hab
            fitxes.append(f)
            i = (planol or j)
            continue
        i += 1
    return fitxes

def ident(f):
    cap, cls = f['capcalera'], f['classe_text'].lower()
    m = re.match(r'^(PAU|SUC|UA)\s*(?:UA\s*)?([0-9]+[A-Za-z]?|[A-Z])\b', cap.replace('|', ' ').strip())
    tipus, codi = (m.group(1), m.group(2)) if m else ('UA', cap)
    if tipus == 'PAU': c = 'PAU'
    elif tipus == 'SUC' or 'consolidat' in cls and 'no consolidat' not in cls: c = 'SUC'
    elif 'no consolidat' in cls: c = 'SUNC'
    else: c = 'SUBLE'
    if c in ('SUNC', 'SUBLE') and re.match(r'^\d[A-Za-z]?$', codi): codi = '0' + codi      # 5 → 05, 4 → 04 (com l'índex)
    nom = f'{c} {codi}' if c != 'SUC' else f'SUC UA {codi}'
    return c, codi, nom

if __name__ == '__main__':
    base = llegeix(sys.argv[1], 'POUP 2025 (aprovació definitiva, octubre 2025)')
    per = {}
    for f in base:
        c, codi, nom = ident(f); f.update(cls=c, codi=codi, nom=nom, id=re.sub(r'\W+', '_', nom)); per[f['id']] = f
    for m in sys.argv[2:]:
        for f in llegeix(m, '1a modificació (febrer 2026)'):
            c, codi, nom = ident(f); f.update(cls=c, codi=codi, nom=nom, id=re.sub(r'\W+', '_', nom))
            if f['id'] in per: f['substitueix'] = per[f['id']]['pagines']; f['habitat'] = f['habitat'] or per[f['id']]['habitat']
            per[f['id']] = f
    out = list(per.values())
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
    print(f'{len(out)} fitxes', file=sys.stderr)
