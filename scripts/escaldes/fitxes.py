# -*- coding: utf-8 -*-
"""Escaldes-Engordany: les fitxes urbanístiques de les unitats d'actuació del POUPEE 2018 (volums IIIa–IIId).

Cada fitxa és una pàgina de plànol (amb l'escala «E. 1/1000» i el codi) seguida d'una a quatre pàgines de text:
  - la primera de text té el quadre «DADES FÍSIQUES» (àmbit, sòl no computable, bruta, vialitat, neta, edificabilitat
    màxima, índex brut), el quadre «DADES PER AL DESENVOLUPAMENT» (privat, cessió, vialitat, fluvial i camins, total,
    amb m² i % sobre l'àmbit i sobre l'aprofitament) i, al peu, «CODI Nom · QUADRE DESCRIPTIU DE L'ÀMBIT»;
  - després, els apartats numerats («1.- ÀMBIT», «2.- OBJECTIUS», «3.- CONDICIONS D'ORDENACIÓ, EDIFICACIÓ I ÚS»,
    «4.- CONDICIONS DE GESTIÓ…», «5.- OBSERVACIONS»…), amb subapartats («- Sistema viari:») i punts («•»).
Totes les pàgines tenen text: no cal OCR.

    python3 scripts/escaldes/fitxes.py 03a.pdf 03b.pdf 03c.pdf 03d.pdf > norma/escaldes/fitxes-2018.json
"""
import json, re, sys
import pymupdf

VOL = {'03a': ('IIIa', 'SUC'), '03b': ('IIIb', 'PA'), '03c': ('IIIc', 'SUNC'), '03d': ('IIId', 'SUBLE')}
ESCALA = re.compile(r'E\.\s*1\s*/\s*\d')
CODI = re.compile(r'^\s*((?:UA\s*-\s*SU(?:C|NC|ble|BLE)|PA)\s*-\s*[\d.]+[a-z]?)\s*(.*)$', re.I)
num = lambda s: float(s.replace('.', '').replace(',', '.').replace('%', '').strip())
NUM = re.compile(r'^-?[\d.]+(,\d+)?%?$')


def codi_norm(c):
    c = re.sub(r'\s+', '', c).upper().replace('SUBLE', 'SUble')
    return c.rstrip('.')


def id_de(c):
    return c.replace('-', '_').replace('.', '_')


ETIQ_DADES = [('sup_ambit_m2', r'Sup\.?\s*[ÀA]MBIT'), ('no_computable_m2', r'NO\s*COMPUTABLE'), ('sup_bruta_m2', r'Sup\.?\s*BRUTA'),
              ('no_edificable_m2', r'Sup\.?\s*NO\s*EDIFICABLE'), ('vialitat_m2', r'Sup\.?\s*VIALITAT'), ('sup_neta_m2', r'Sup\.?\s*NETA'),
              ('edificabilitat_maxima_m2', r'EDIFICABILITAT\s*(PRIVADA\s*)?MÀXIMA|MÀXIMA\s*EDIFICABILITAT\s*MÀXIMA'),
              ('index_edificabilitat_brut', r'ÍNDEX')]


def sense_unitats(l):
    return re.sub(r'\s*(m[2²]s?t/m[2²]s\w*|m2|m²)\s*$', '', l.strip())


def dades(ls):
    """el quadre de dades físiques: les etiquetes que hi ha (5 a 8) i, després de «DADES», tants nombres com etiquetes.
    Si el quadre té subtotals («SUNC INICIAL», «SUC INCORPORAT», «TOTALS») es prenen els totals."""
    txt = [l.strip() for l in ls]
    i0 = next((k for k, l in enumerate(txt) if 'DADES FÍSIQUES' in l or (l == 'DADES' and k + 1 < len(txt) and txt[k + 1].startswith('FÍSIQUES'))), None)
    if i0 is None:
        return None
    i = next((k for k in range(i0 + 2, min(i0 + 45, len(txt))) if txt[k] in ('DADES', 'TOTALS')), None)
    tots = next((k for k in range(i0 + 2, min(i0 + 60, len(txt))) if txt[k] == 'TOTALS'), None)
    if i is None:
        return None
    cap = ' '.join(txt[i0:i])
    pos = {n: m.start() for n, pat in ETIQ_DADES if (m := re.search(pat, cap))}
    noms = sorted(pos, key=pos.get)
    v = []
    for l in txt[(tots or i) + 1:(tots or i) + 30]:
        t = sense_unitats(l)
        if NUM.match(t):
            v.append(t)
        elif t and v:
            break
    if not noms or not v:
        return None
    if len(v) == len(noms) - 1 and len(v) > 1 and v[0] == v[1] and 'no_computable_m2' in noms:
        v.insert(noms.index('no_computable_m2'), '0')      # cel·la buida: sense sòl no computable
    if len(v) < len(noms) and not tots:
        return None
    return dict(zip(noms, map(num, v)))


FILES = [('Sòl privat', r'(Sup\.\s*PRIVAT|SÒL\s*PRIVAT)'), ('Sòl edificat', r'SÒL\s*EDIFICAT'), ('Cessió', r'(^|\s)CESSIÓ'),
         ('Vialitat', r'^VIALITAT'), ('Fluvial i camins', r'^FLUVIAL'), ('Total àmbit', r'^TOTAL')]


def desenvolupament(ls):
    """el quadre de desenvolupament: per a cada fila (privat, cessió, vialitat, fluvial i camins, total) els m² i el %
    sobre l'àmbit i, si n'hi ha, sobre l'aprofitament. Hi ha dues maquetacions: fila a fila (etiqueta i nombres) o
    amb diverses etiquetes seguides i després els nombres per columnes (m², després %)."""
    try:
        i = next(k for k, l in enumerate(ls) if re.search(r'DADES PE(R AL|L)\b', l))
    except StopIteration:
        return None
    j = next((k for k in range(i, len(ls)) if 'PARÀMETRES PER AL DESENVOLUPAMENT' in ls[k] or re.match(r'^\s*1\.-', ls[k])), min(i + 70, len(ls)))
    bloc = [re.sub(r'\s*m[2²]\b', '', l.strip()) for l in ls[i:j] if l.strip()]
    etiq = lambda l: next((n for n, p in FILES if re.search(p, l, re.I)), None)
    out, grup, k = [], [], 0
    while k < len(bloc):
        n = etiq(bloc[k])
        if not n:
            k += 1; continue
        v = [x for x in bloc[k].split() if NUM.match(x)]
        m = k + 1
        while m < len(bloc) and not etiq(bloc[m]) and not bloc[m].startswith(('Sòl PÚBLIC', 'SÒL PÚBLIC')):
            v += [x for x in bloc[m].split() if NUM.match(x)]; m += 1
        v = [x for x in v if x != '15%' or n != 'Cessió' or v.count(x) > 1 or len(v) > 4] if False else v
        if not v:                      # etiquetes seguides: els nombres vindran després de l'última
            grup.append(n); k = m; continue
        if grup:
            noms = grup + [n]
            nums = [x for x in v if not x.endswith('%')]
            pcts = [x for x in v if x.endswith('%') and x != '15%']
            for q, nom in enumerate(noms):
                r = {'concepte': nom}
                if q < len(nums): r['m2'] = num(nums[q])
                if q < len(pcts): r['pct_ambit'] = pcts[q]
                out.append(r)
            grup = []; k = m; continue
        nums = [x for x in v if not x.endswith('%')]
        pcts = [x for x in v if x.endswith('%')]
        if n == 'Cessió' and pcts and pcts[0] == '15%' and len(pcts) > 2:
            pcts = pcts[1:]            # el «15%» de la capçalera «Sòl PÚBLIC»
        r = {'concepte': n}
        if nums: r['m2'] = num(nums[0])
        if pcts: r['pct_ambit'] = pcts[0]
        if len(nums) > 1: r['aprofitament_m2'] = num(nums[1])
        if len(pcts) > 1: r['pct_aprofitament'] = pcts[1]
        out.append(r); k = m
    return out


def apartats(ls):
    """els apartats numerats en markdown: subapartats en negreta, punts com a llista"""
    secs, act, par = {}, None, None
    for l in ls:
        s = l.strip()
        m = re.match(r'^(\d)\s*\.-\s*(.+)$', s)
        if m:
            act = re.sub(r'\s+', ' ', m.group(2).strip().rstrip(':')).capitalize()
            act = re.sub(r'edificació i us$', 'edificació i ús', act).replace('estat de tramitació', 'estat tramitació')
            secs[act] = []; par = None; continue
        if act is None or not s:
            continue
        if s in ('Riscos', 'Factors ambientals', 'Hidrografia', 'Patrimoni cultural', 'Urbanització', 'EDIFICACIONS EXISTENTS') \
                or re.fullmatch(r'SUC \d+\.\d+', s):
            secs[act].append(['**' + s[0] + s[1:].lower() + '**', '']); par = None; continue
        s = s.replace('\uf0b7', '•')      # vinyetes del tipus de lletra Symbol
        if s == '•':
            par = ['- ', '']; secs[act].append(par); continue
        m = re.match(r'^-\s*([A-ZÀ-Ú][^:]{2,80}):\s*(.*)$', s)
        if m:
            secs[act].append(['**' + m.group(1).strip() + '**', '']); par = None
            if m.group(2):
                par = ['', m.group(2)]; secs[act].append(par)
            continue
        if re.match(r'^\(\d+\)\s', s) and par is not None:     # notes del quadre d'usos: «(1) Quan…»
            par = ['', s]; secs[act].append(par); continue
        if s.startswith('•'):
            par = ['- ', s[1:].strip()]; secs[act].append(par); continue
        if par is None:
            par = ['', '']; secs[act].append(par)
        par[1] = (par[1] + ' ' + s).strip()
    out = {}
    for k, ps in secs.items():
        t = []
        for a, b in ps:
            b = re.sub(r'(\w)- (\w)', r'\1\2', re.sub(r'\s+', ' ', b)).strip()
            if a.startswith('**'):
                t.append('\n' + a)
            elif b:
                t.append(a + b)
        txt = '\n'.join(t).strip()
        txt = re.sub(r'\n(\*\*[^\n]+\*\*)\n(?=- )', r'\n\1\n\n', '\n' + txt).strip()
        if txt:
            out[k] = txt
    return out


VAL1 = re.compile(r'^(Comp\w*tible|Dominant\w*|Incomp\w*|Cond\w*\.?(\([\d\-–]+\))?)$')   # amb les errades del PDF («Incomptatible»)


def regim(t):
    t = re.sub(r'^Cond\w*\.?\s*', 'Condicionat ', t).strip()
    return re.sub(r'^Incomp\w*', 'Incompatible', re.sub(r'^Comp\w*tible', 'Compatible', t))


NORM_US = {'i Restauració': 'Restauració', 'Oficines serveis': 'Oficines i serveis', 'i Agrícola': 'Agrícola',
           'Estacionament aparcament': 'Estacionament i aparcament', 'Comerç gran mitjà': 'Comerç gran i mitjà',
           'i Comerç detall': 'Comerç detall', 'Estacion. i aparcament': 'Estacionament i aparcament'}


def linies(pag):
    """el text de la pàgina (línies) i, a part, el quadre d'usos: [{'us', 'regim'}].

    El quadre és una graella de 4 files × 6-7 columnes; cada cel·la té el nom de l'ús (1-2 línies) i, a sota, el
    règim (Dominant, Compatible, Incompatible, «Condic. (n)»). Es llegeix per paraules: cada paraula d'etiqueta (de
    les línies curtes de les dues files de sobre) va al valor de sota amb el centre més proper. Algunes pàgines són
    girades: es treballa amb les coordenades de la vista."""
    rm = pag.rotation_matrix
    d = pag.get_text('dict')
    curtes = []                      # rectangles de les línies curtes (les del quadre)
    for b in d['blocks']:
        for l in b.get('lines', []):
            tl = ''.join(sp['text'] for sp in l['spans']).strip()
            nomes_valors = all(VAL1.match(x) or re.fullmatch(r'\([\d\-–]+\)', x) for x in tl.split())
            if len(tl) < 36 or nomes_valors:
                curtes.append(pymupdf.Rect(l['bbox']) * rm)
    curta = lambda r: any(c.contains(pymupdf.Point((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2)) for c in curtes)
    ws = [[pymupdf.Rect(w[:4]) * rm, w[4]] for w in pag.get_text('words')]
    es_val = lambda t: VAL1.match(t) or re.fullmatch(r'\([\d\-–]+\)', t)
    vals = []
    for k, w in enumerate(ws):
        if VAL1.match(w[1]) and curta(w[0]):
            r, t = w[0], w[1]
            if t.startswith('Cond') and '(' not in t and k + 1 < len(ws) and re.fullmatch(r'\([\d\-–]+\)', ws[k + 1][1]):
                r, t = r | ws[k + 1][0], t + ' ' + ws[k + 1][1]
            vals.append((r, t))
    files = []
    for v in sorted(vals, key=lambda v: (v[0].y0, v[0].x0)):
        if files and abs(files[-1][0][0].y0 - v[0].y0) < 4:
            files[-1].append(v)
        else:
            files.append([v])
    files = [sorted(f, key=lambda v: v[0].x0) for f in files if len(f) >= 3]
    usos, fora = [], []
    if sum(map(len, files)) >= 12:
        x0, x1 = min(v[0].x0 for f in files for v in f) - 20, max(v[0].x1 for f in files for v in f) + 20
        for fila in files:
            fora += [v[0] for v in fila]
            y = fila[0][0].y0
            per = {k: [] for k in range(len(fila))}
            for w in ws:
                if es_val(w[1]) or not (y - 34 < w[0].y0 < y - 2 and x0 < w[0].x0 < x1) or not curta(w[0]):
                    continue
                cx = (w[0].x0 + w[0].x1) / 2
                k = min(range(len(fila)), key=lambda k: max(fila[k][0].x0 - cx, 0, cx - fila[k][0].x1))
                per[k].append(w); fora.append(w[0])
            for k, v in enumerate(fila):
                us = ' '.join(w[1] for w in sorted(per[k], key=lambda w: (round(w[0].y0 / 5), w[0].x0)))
                us = re.sub(r'\s+', ' ', us).strip()
                us = re.sub(r'^(-?\s*Condicions d’ús:|Proteccions:)\s*', '', us.replace('•', '').replace('\uf0b7', '')).strip()
                us = re.sub(r'\s+corresponents\.$', '', us)
                us = re.sub(r'\s+', ' ', us).strip()
                usos.append({'fila': len(files) and files.index(fila), 'us': NORM_US.get(us, us), 'regim': regim(v[1])})
    ls = []
    for b in d['blocks']:
        for l in b.get('lines', []):
            t = ''.join(sp['text'] for sp in l['spans'])
            r = pymupdf.Rect(l['bbox']) * rm
            if usos and len(t.strip()) < 36 and any(r.intersects(f) for f in fora):
                continue         # una línia del quadre
            ls.append(t)
    return ls, usos


def cls_de(codi):
    return 'PA' if codi.startswith('PA') else codi.split('-')[1].upper().replace('SUBLE', 'SUBLE')


def fitxes(pdf, clau=None, inici=2, pagines=None, codi_defecte=None):
    """les fitxes d'un volum (clau 03a…03d) o d'un annex d'una modificació (pagines: llista de pàgines de PyMuPDF,
    potser de més d'un PDF; si no hi ha pàgina de plànol, totes són de text d'una sola fitxa)"""
    vol, cls = VOL[clau] if clau else (None, None)
    d = pagines if pagines is not None else list(pymupdf.open(pdf))
    planols = [i for i in range(inici, len(d)) if ESCALA.search(d[i].get_text())]
    if not planols:
        planols = [-1]
    res = []
    for n, p in enumerate(planols):
        fi = planols[n + 1] if n + 1 < len(planols) else len(d)
        codi = codi_defecte
        if p >= 0:
            tp = d[p].get_text().split('\n')
            k = next(k for k, l in enumerate(tp) if ESCALA.search(l))
            codi = next((codi_norm(CODI.match(l).group(1)) for l in reversed(tp[:k]) if CODI.match(l) and l.strip()), codi)
        ls, titol, usos = [], '', []
        for i in range(p + 1, fi):
            pl, us = linies(d[i])
            for u in us:
                u['_p'] = i
            usos += us
            q = next((k for k, l in enumerate(pl) if 'QUADRE DESCRIPTIU' in l), None)
            if q is not None:      # el peu: «UA-SUNC-03 Prat de la Salita»
                peu = next((l for l in reversed(pl[:q]) if l.strip()), '')
                m = CODI.match(peu)
                if m:
                    codi, titol = codi_norm(m.group(1)), m.group(2).strip().rstrip('”.').strip()
                    m2 = re.match(r'^i\s+([a-z])\s+(.*)$', titol)          # «UA-SUble-16a i b Roc de Boïga Curta»
                    if m2 and re.search(r'\d[a-z]$', codi, re.I):
                        titol = f'{m2.group(2)} ({codi[-1].lower()} i {m2.group(1)})'; codi = codi[:-1]
                    elif re.fullmatch(r'[a-z] i [a-z]', titol):                # «UA-SUC-11 a i b»
                        titol = f'({titol})'
                    pl = pl[:pl.index(peu)] + pl[q + 1:]
                else:
                    pl = pl[:q] + pl[q + 1:]
            ls += pl
        if not codi:
            print(f'{clau} p{p + 1}: sense codi', file=sys.stderr); continue
        f = {'id': id_de(codi), 'nom': codi, 'titol': titol, 'cls': cls or cls_de(codi), 'vol': vol,
             'pagines': list(range(p + 1, fi + 1)), 'pagina_planol': p + 1 if p >= 0 else None}
        if not clau:
            del f['vol']
        dd = dades(ls)
        if dd:
            f['superficie_m2'] = dd['sup_ambit_m2']; f['dades'] = dd
        else:                    # «L'àmbit delimitat per la UA té una superfície de 442 m2.»
            m = re.search(r'superfície (?:conjunta )?(?:de l’àmbit )?(?:és )?de ([\d.]+(?:,\d+)?)\s*m', ' '.join(ls))
            if m:
                v = m.group(1)
                if re.fullmatch(r'\d{1,3}(\.\d{3})+\.\d{2}', v):     # «71.966.57» (errada: decimals amb punt)
                    v = v[:-3] + ',' + v[-2:]
                f['superficie_m2'] = num(v)
        dv = desenvolupament(ls)
        if dv:
            f['desenvolupament'] = dv
        i0 = next((k for k, l in enumerate(ls) if re.match(r'^\s*1\s*\.-', l)), len(ls))
        f['text'] = apartats(ls[i0:])
        if usos:
            f['usos'] = usos
        res.append(f)
    return res


def corregeix_usos(tot, ref=None):
    """etiquetes d'usos mal llegides; les files canòniques surten de `ref` (per defecte, les mateixes fitxes)"""
    ref = tot if ref is None else ref

    # Etiquetes d'usos mal llegides (dues línies que es barregen entre columnes): es reemplacen per la fila canònica
    # (la seqüència d'usos més habitual entre les fitxes per a una fila de la mateixa llargada i amb més noms en comú).
    from collections import Counter
    USOS = {'Habitatge unifamiliar', 'Habitatge plurifamiliar', 'Habitatge rural', 'Residencial especial', 'Residencial mòbil',
            'Hoteler', 'Comerç petit', 'Comerç mitjà', 'Comerç gran', 'Comerç gran i mitjà', 'Comerç detall', 'Oficines i serveis',
            'Restauració', 'Recreatiu', 'Magatzems', 'Industrial', 'Educatiu', 'Assistencial', 'Sanitari', 'Sociocultural',
            'Esportiu', 'Administratiu', 'Serveis tècnics', 'Estacionament i aparcament', 'Agrícola', 'Ramader', 'Forestal'}
    files = Counter()
    def per_files(f):
        fs = {}
        for u in f.get('usos', []):
            fs.setdefault((u['_p'], u['fila']), []).append(u)
        return list(fs.values())
    for f in ref:
        for fl in per_files(f):
            noms = [u['us'] for u in fl]
            if all(x in USOS for x in noms) and len(set(noms)) == len(noms):
                files[tuple(noms)] += 1
    bons = {t for t, n in files.items() if n >= 2}
    seguent = Counter()            # quina fila ve després de quina (per a una fila sense etiquetes: taula partida)
    for f in ref:
        fs = [tuple(u['us'] for u in fl) for fl in per_files(f)]
        for a, b in zip(fs, fs[1:]):
            if a in bons and b in bons:
                seguent[(a, b)] += 1
    arreglades = 0
    for f in tot:
        ant = None
        for fl in per_files(f):
            noms = tuple(u['us'] for u in fl)
            if not any(noms):
                totes = [tuple(u['us'] for u in x) for x in per_files(f)]
                c = [(n, b) for (a, b), n in seguent.items() if (a == ant or (ant is None and a in totes)) and len(b) == len(fl)
                     and b not in totes]
                if c:
                    b = max(c)[1]
                    for u, nom in zip(fl, b):
                        u['us'] = nom
                    ant = b; arreglades += 1; continue
            ant = noms
            if all(x in USOS for x in noms):
                continue
            paraules = Counter(' '.join(noms).split())
            cand = [t for t in bons if len(t) == len(fl)]
            comuns = lambda t: sum((Counter(' '.join(t).split()) & paraules).values())
            cand = [t for t in cand if all(a == b for a, b in zip(noms, t) if a in USOS)]
            cand = [t for t in cand if comuns(t) >= 0.75 * max(len(' '.join(t).split()), sum(paraules.values()))]
            if not cand:
                f.setdefault('_revisar', []).append('quadre d\'usos: ' + ' | '.join(noms))
                continue
            millor = max(cand, key=lambda t: (comuns(t), files[t]))
            for u, nom in zip(fl, millor):
                if u['us'] != nom:
                    u['us_llegit'] = u['us']; u['us'] = nom
            arreglades += 1
    for f in tot:
        q = 0
        for k, u in enumerate(f.get('usos', [])):
            if k and u['us'] == 'Habitatge unifamiliar':
                q += 1
            u.pop('fila', None); u.pop('_p', None)
            if q:
                u['quadre'] = q + 1
        if any(u.get('quadre') for u in f.get('usos', [])):
            for u in f['usos']:
                u.setdefault('quadre', 1)
    print(f'files d\'usos corregides: {arreglades}', file=sys.stderr)


if __name__ == '__main__':
    tot = []
    for pdf in sys.argv[1:]:
        clau = re.search(r'(03[abcd])', pdf).group(1)
        fx = fitxes(pdf, clau)
        print(f'{clau}: {len(fx)} fitxes', file=sys.stderr)
        tot += fx
    corregeix_usos(tot)
    json.dump(tot, sys.stdout, ensure_ascii=False, indent=1)
