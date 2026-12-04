# -*- coding: utf-8 -*-
"""D'un paquet de modificació del BOPA a un informe de canvis i les files per al full.

Quan surt una modificació del POUPE, deixes els PDF en una carpeta (com al Drive:
`Modificacions/M06 – BOPA núm. …/`) i aquest guió:

  1. llegeix cada PDF de fitxa (`Nom_Vol_VI_M06_POUPE 2019.pdf`), en treu les dades i les
     compara amb la fitxa vigent del full: què canvia, camp per camp;
  2. llegeix el volum II si hi és (`Vol_II_M06_…pdf`), en treu els articles i els compara
     amb els apartats i els paràmetres vigents del full;
  3. retalla el plànol de cada fitxa (amb scripts/planol-de-pdf.py);
  4. ho escriu tot a la carpeta de sortida: un informe.md per llegir i uns CSV amb les files
     a enganxar al full, ja amb `vigent`, `vigent_fins_a`, `substituida_per`…

No escriu res al full ni al repositori: tu revises l'informe i enganxes les files.

    python scripts/nova-modificacio.py "<carpeta amb els PDF>" --mod M06 \\
        --bopa 123 --data "12 de març del 2027" --sortida sortida/M06

Per defecte llegeix les taules de norma/encamp/taules/ (abans, el full de càlcul). Amb --csv <carpeta> llegeix
CSV exportats (els mateixos noms de pestanya), per treballar sense connexió o per provar-lo
contra una còpia antiga del full.

Cal poppler (pdftotext, pdftoppm) i, per als plànols,  pip install pillow numpy.
"""
import argparse, csv, difflib, io, json, os, re, subprocess, sys, unicodedata, urllib.request

ARREL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
VOL_FITXES = {'III', 'IV', 'V', 'VI', 'VII'}

ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
ap.add_argument('carpeta', help='carpeta amb els PDF del paquet')
ap.add_argument('--mod', required=True, help='codi de la modificació: M06, M07…')
ap.add_argument('--bopa', required=True, help='número del BOPA')
ap.add_argument('--data', required=True, help='data del BOPA en lletres: «12 de març del 2027»')
ap.add_argument('--sortida', default=None, help='carpeta de sortida (per defecte sortida/<mod>)')
ap.add_argument('--csv', default=None, help='llegeix CSV locals en lloc de les taules de norma/encamp/taules/')
ap.add_argument('--sense-planols', action='store_true', help='no retallis els plànols')
a = ap.parse_args()
a.mod = a.mod.upper()
SORTIDA = a.sortida or os.path.join('sortida', a.mod)
os.makedirs(SORTIDA, exist_ok=True)

# ------------------------------------------------------------------ les taules (abans, el full de càlcul)
def taula_encamp(t):
    """una taula d'Encamp (norma/encamp/taules/<t>.json) com a llista de files amb totes les columnes, igual que el CSV
    que abans es baixava del full de càlcul"""
    j = json.load(open(os.path.join(ARREL, 'norma', 'encamp', 'taules', t + '.json'), encoding='utf-8'))
    return [{c: f.get(c, '') for c in j['columnes']} for f in j['files']]


def full():
    if a.csv:
        llegeix = lambda t: list(csv.DictReader(io.StringIO(open(os.path.join(a.csv, t + '.csv'), encoding='utf-8-sig').read())))
    else:
        llegeix = taula_encamp
    return {t: llegeix(t) for t in ['documents', 'fitxes', 'unitats', 'articles', 'apartats', 'claus_parametres']}

T = full()
vigent = lambda r: str(r.get('vigent', '')).strip().upper() != 'NO'

# ------------------------------------------------------------------ text
SOROLL = re.compile(r'^(Núm\. \d+|\d+/\d+|\d+ d[e’\'] ?\w+ del \d{4}|Comú d[’\'].*|www\.bopa\.ad|'
                    r'Dipòsit legal.*|ORNS/.*|NORMES URBANÍSTIQUES|\d{1,3}|Contingut.*)$')

def text_pdf(pdf, pagines=None):
    args = ['pdftotext']
    if pagines: args += ['-f', str(pagines[0]), '-l', str(pagines[1])]
    t = subprocess.run(args + [pdf, '-'], capture_output=True, text=True, check=True).stdout
    return t

def net(t):
    """Treu capçaleres i peus de pàgina del BOPA."""
    return '\n'.join(l for l in t.split('\n') if not SOROLL.match(l.strip()))

def pla(t):
    """Per comparar: un sol espai, apòstrofs iguals, sense guions de partició."""
    t = t.replace('’', "'").replace('‘', "'").replace('m.²', 'm²').replace('­', '')
    t = re.sub(r'-\n(\w)', r'\1', t)
    return re.sub(r'\s+', ' ', t).strip()

def igual(x, y):
    """Iguals llevat d'espais, apòstrofs i el punt final, que l'extracció no sempre respecta."""
    return pla(x).rstrip('. ') == pla(y).rstrip('. ')

def lletres_de(txt, lletres_full):
    """Els paràmetres per lletra d'un apartat («a) Parcel·la mínima: …»).

    Cada lletra del full va des de la seva marca fins a la marca de la lletra següent que
    també és al full: les que el full no té per separat (la «s)» de la subzona 6, per
    exemple) queden enganxades a l'anterior, que és com estan entrades."""
    pos, ultima = {}, 0
    for l in 'abcdefghijklmnopqrstuvwxyz':
        m = re.compile(r'(?:^|\s)' + l + r'\) ').search(txt, ultima)
        if not m: break
        pos[l] = m.end(); ultima = m.end()
    ordre = [l for l in sorted(pos) if l in lletres_full]
    out = {}
    for i, l in enumerate(ordre):
        fi = len(txt)
        if i + 1 < len(ordre):
            fi = txt.rfind(ordre[i + 1] + ') ', 0, pos[ordre[i + 1]])
        tros = txt[pos[l]:fi].strip()
        out[l] = re.sub(r'^[^:]{2,80}?: ', '', tros, count=1)   # fora l'etiqueta «Parcel·la mínima: »
    return out

def clau_nom(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return re.sub(r'[^A-Z0-9]+', '_', s.upper()).strip('_')

def diff(vell, nou):
    """Diferències paraula per paraula, en Markdown: [-tret-] {+afegit+}."""
    v, n = pla(vell).split(' '), pla(nou).split(' ')
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, v, n, autojunk=False).get_opcodes():
        if op == 'equal':
            tros = v[i1:i2]
            out.append(' '.join(tros) if len(tros) < 14 else ' '.join(tros[:6]) + ' … ' + ' '.join(tros[-6:]))
        if op in ('delete', 'replace'): out.append('[-' + ' '.join(v[i1:i2]) + '-]')
        if op in ('insert', 'replace'): out.append('{+' + ' '.join(n[j1:j2]) + '+}')
    return ' '.join(out)

informe, avisos = [], []
def escriu(nom, files, cols):
    if not files: return
    with open(os.path.join(SORTIDA, nom), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader(); w.writerows(files)

# ------------------------------------------------------------------ els PDF del paquet
PATRO = re.compile(r'^(?:(?P<nom>.+?)_)?Vol_(?P<vol>[IVX]+)_M(?P<m>\d+)_POUPE', re.I)
pdfs = sorted(f for f in os.listdir(a.carpeta) if f.lower().endswith('.pdf'))
fitxes_pdf, volum2, altres = [], None, []
for f in pdfs:
    m = PATRO.match(f)
    if m and m['vol'].upper() in VOL_FITXES: fitxes_pdf.append((f, m['nom'], m['vol'].upper()))
    elif m and m['vol'].upper() == 'II': volum2 = f
    else: altres.append(f)

# ------------------------------------------------------------------ fitxes
def parseja_fitxa(t):
    t = net(t)
    sec = {}
    parts = re.split(r'^\s*(\d)\. (Descripció|Condicions d.ordenació i edificació|Condicions d.ús|'
                     r'Condicions de gestió i execució|Marc legal)\s*$', t, flags=re.M)
    for i in range(1, len(parts) - 2, 3): sec[parts[i]] = parts[i + 2]
    d = {}
    desc = sec.get('1', '')
    # la descripció: les frases fins al «Limita amb … en SUBLE.», i el paràgraf del «Veure plànols…».
    # Entremig hi ha les etiquetes del plànol, que no en formen part.
    cap = re.search(r'Unitat d.actuació.*?(?:Limita amb.*?\.|\.)(?=\s*\n\s*\n)', desc, re.S)
    veure = re.search(r'Veure plànols.*?específica\.', desc, re.S)
    d['descripcio'] = pla((cap[0] if cap else '') + ' ' + (veure[0] if veure else ''))
    s = re.search(r'superfície de la unitat d.actuació és de\s*([\d.]+)\s*m', desc)
    d['superficie_m2'] = s[1] if s else ''
    c = re.search(r'classificació de sòl[^(]*\((\w+)\)', desc)
    d['classificacio'] = c[1] if c else ''
    o = pla(sec.get('2', ''))
    d['ordenacio'] = o
    z = re.search(r'Zona (.+?\(Clau \w+\))', o); d['zones'] = z[1] if z else ''
    sz = re.findall(r'Subzona ([\w-]+ \(Clau [\w-]+\))', o); d['subzones'] = '; '.join(sz)
    d['usos'] = pla(sec.get('3', ''))
    d['gestio'] = pla(sec.get('4', ''))
    return d

def unitat_de(nom):
    k = clau_nom(nom)
    for u in T['unitats']:
        noms = [u['id_ua'], u.get('nom_oficial', ''), u.get('nom_public', '')] + \
               [x for x in u.get('alies', '').split(';') if x.strip()]
        if any(clau_nom(x) == k for x in noms if x): return u
    return None

def pagina_bopa(t):
    m = re.search(r'^(\d+)/(\d+)$', t, re.M)
    return m[0] if m else ''

COLS_FITXA = list(T['fitxes'][0].keys())
COLS_DOC = list(T['documents'][0].keys())
seguent_doc = max(int(re.sub(r'\D', '', d['id_document']) or 0) for d in T['documents']) + 1
docs_nous, fitxes_noves, fitxes_velles, unitats_noves = [], [], [], []
COMPARA = ['classificacio', 'superficie_m2', 'zones', 'subzones', 'ordenacio', 'usos', 'gestio', 'descripcio']

def nou_doc(volum, pagina, n_fitxes='1', notes=''):
    global seguent_doc
    idd = f'DOC{seguent_doc:04d}'; seguent_doc += 1
    docs_nous.append(dict(id_document=idd, bopa_num=a.bopa, bopa_data=a.data, bopa_pagina=pagina,
                          volum=volum, modificacio=a.mod,
                          fase_aprovacio=f'Modificació {a.mod[1:]} — Aprovació definitiva',
                          n_fitxes=n_fitxes, extraccio_estat='única', notes=notes))
    return idd

if fitxes_pdf: informe.append('## Fitxes d\'unitats d\'actuació\n')
for f, nom, vol in fitxes_pdf:
    t = text_pdf(os.path.join(a.carpeta, f))
    d = parseja_fitxa(t)
    u = unitat_de(nom)
    id_ua = u['id_ua'] if u else clau_nom(nom)
    idf = f'{id_ua}__{vol}__{a.mod}'
    ara = [x for x in T['fitxes'] if x['id_ua'] == id_ua and x['volum'] == vol and x['vigent'] == 'SÍ']
    if ara and ara[0]['modificacio'] == a.mod:
        informe.append(f'### {nom} — ja entrada ({ara[0]["id_fitxa"]})\n')
        canvis = [k for k in COMPARA if pla(ara[0].get(k, '')) != pla(d[k])]
        informe.append('Coincideix amb el PDF.\n' if not canvis else
                       'Però no coincideix amb el PDF en: ' + ', '.join(canvis) + '.\n')
        continue
    doc = nou_doc(vol, pagina_bopa(t))
    if u is None:
        informe.append(f'### {nom} — **unitat nova** ({id_ua}, volum {vol})\n')
        informe.append('No hi és a la pestanya `unitats`: cal afegir-la (fila a `unitats_noves.csv`).\n')
        unitats_noves.append(dict(id_ua=id_ua, nom_oficial=nom, estat='vigent', visible='SÍ'))
        base = {c: '' for c in COLS_FITXA}
    elif not ara:
        informe.append(f'### {u["nom_oficial"]} — **fitxa nova al volum {vol}** (la unitat ja existeix)\n')
        base = {c: '' for c in COLS_FITXA}
    else:
        base = dict(ara[0])
        canvis = [k for k in COMPARA if pla(base.get(k, '')) != pla(d[k])]
        informe.append(f'### {u["nom_oficial"]} — substitueix {base["id_fitxa"]}\n')
        if not canvis: informe.append('Cap camp no canvia respecte de la fitxa vigent. Potser només canvia el plànol.\n')
        for k in canvis:
            if k in ('superficie_m2', 'classificacio', 'zones', 'subzones'):
                informe.append(f'- **{k}**: {base.get(k) or "—"} → **{d[k] or "—"}**')
            else:
                informe.append(f'- **{k}**: {diff(base.get(k, ""), d[k])}')
        informe.append('')
        fitxes_velles.append(dict(id_fitxa=base['id_fitxa'], vigent='NO', substituida_per=idf,
                                  vigent_fins_a=a.data))
    nova = dict(base)
    nova.update({k: d[k] for k in COMPARA if d[k]})
    nova.update(id_fitxa=idf, id_ua=id_ua, id_document=doc, volum=vol, modificacio=a.mod, vigent='SÍ',
                substituida_per='', vigent_des_de=a.data, vigent_fins_a='', pdf_fitxer=f,
                pdf_drive_id='', planol_drive_id='')
    if 'alçada' in d['ordenacio'] and not nova.get('alcades'):
        h = re.search(r"(alçada .*?) és de ([\d,]+)", d['ordenacio'])
        if h: nova['alcades'] = f'{h[1]}: {h[2]}'
    fitxes_noves.append(nova)
    if not a.sense_planols:
        desti = os.path.join(SORTIDA, 'planols', idf + '.webp')
        os.makedirs(os.path.dirname(desti), exist_ok=True)
        r = subprocess.run([sys.executable, os.path.join(ARREL, 'scripts', 'planol-de-pdf.py'),
                            os.path.join(a.carpeta, f), desti], capture_output=True, text=True)
        if r.returncode: avisos.append(f'No s\'ha pogut retallar el plànol de {f}: {r.stderr.strip() or r.stdout.strip()}')

# ------------------------------------------------------------------ volum II
apartats_canvis, params_canvis, articles_canvis = [], [], []
if volum2:
    t = net(text_pdf(os.path.join(a.carpeta, volum2)))
    t = '\n'.join(l for l in t.split('\n') if '.....' not in l)      # fora el sumari
    arts = {}
    trossos = re.split(r'^Article (\d+)\. (.+)$', t, flags=re.M)
    for i in range(1, len(trossos) - 2, 3):
        cos = re.split(r'^(?:ANNEX|Títol|Capítol|TÍTOL)\b', trossos[i + 2], flags=re.M)[0]
        arts[trossos[i]] = (trossos[i + 1].strip(), cos)
    informe.append('## Normes (volum II)\n')
    informe.append(f'Articles que porta el PDF: {", ".join("Article " + n for n in arts) or "cap"}.\n')
    sense_text = re.findall(r'^ANNEX \d+.*$', t, re.M)
    if sense_text:
        informe.append('També hi ha ' + ', '.join(sorted(set(x.strip() for x in sense_text))) +
                       ': si són dibuixos, mira si substitueixen pàgines de `public/annex04/` o de les figures.\n')
    COLS_AP = list(T['apartats'][0].keys()); COLS_CP = list(T['claus_parametres'][0].keys())
    for n, (titol, cos) in arts.items():
        nom = f'Article {n}'
        aps = {}
        for m in re.finditer(r'^(\d+)\. (.*?)(?=^\d+\. |\Z)', cos, re.M | re.S): aps[m[1]] = pla(m[2])
        del_full = [r for r in T['apartats'] if r['article'] == nom and vigent(r)]
        if pla(' '.join(r['text'] for r in del_full)) == pla(' '.join(aps.values())):
            informe.append(f'### {nom}. {titol}\n\nEl text és igual que el del full.\n'); continue
        informe.append(f'### {nom}. {titol}\n')
        usats = set()
        # Un apartat que al full està partit en dues files (l'extracció ho fa sovint) no és cap canvi
        for num, txt in aps.items():
            for r1 in del_full:
                for r2 in del_full:
                    if r1 is not r2 and igual(r1['text'] + ' ' + r2['text'], txt):
                        usats.update([r1['id_apartat'], r2['id_apartat']])
        for num, txt in aps.items():
            if any(igual(r['text'] + ' ' + r2['text'], txt) for r in del_full for r2 in del_full
                   if r is not r2 and r['id_apartat'] in usats and r2['id_apartat'] in usats): continue
            cands = [(difflib.SequenceMatcher(None, pla(r['text']), txt, autojunk=False).ratio(), r)
                     for r in del_full if r['id_apartat'] not in usats]
            ratio, r = max(cands, key=lambda x: x[0]) if cands else (0, None)
            if r and igual(r['text'], txt): usats.add(r['id_apartat']); continue
            if r and ratio > .6:
                usats.add(r['id_apartat'])
                informe.append(f'- **Apartat {num}** (`{r["id_apartat"]}`): {diff(r["text"], txt)}')
                vell = dict(r); vell.update(vigent='NO', vigent_fins_a=a.data, accio='afegir al final')
                nou = dict(r); nou.update(text=txt, modificacio=a.mod, vigent='SÍ', vigent_fins_a='',
                                          accio=f'substituir la fila {r["id_apartat"]}')
                apartats_canvis += [vell, nou]
            else:
                informe.append(f'- **Apartat {num}**: nou, o massa diferent per aparellar-lo amb cap del full.')
                apartats_canvis.append(dict(id_apartat=f'A{n}.{num}', article=nom, apartat=num, text=txt,
                                            modificacio=a.mod, vigent='SÍ', accio='afegir al final'))
            # els paràmetres per lletra d'aquest apartat
            sz = re.search(r'per a la subzona ([\w-]+)', txt)
            files_cp = [x for x in T['claus_parametres'] if x['article'] == nom and vigent(x)]
            claus = sorted({x['clau'] for x in files_cp})
            clau = sz[1] if sz and sz[1] in claus else (claus[0] if len(claus) == 1 else None)
            if sz and not clau and claus:
                clau = next((c for c in claus if sz[1].startswith(c)), None)
            if not clau: continue
            lletres = lletres_de(txt, {x['lletra'] for x in files_cp if x['clau'] == clau})
            for x in files_cp:
                if x['clau'] != clau or x['lletra'] not in lletres: continue
                nou_v = pla(lletres[x['lletra']])
                if igual(x['valor_original'], nou_v): continue
                informe.append(f'  - paràmetre `{x["id_valor"]}`: {diff(x["valor_original"], nou_v)}')
                vell = dict(x); vell.update(vigent='NO', vigent_fins_a=a.data, accio='afegir al final')
                nou = dict(x); nou.update(valor_original=nou_v, modificacio=a.mod, vigent='SÍ', vigent_fins_a='',
                                          revisat='NO', accio=f'substituir la fila {x["id_valor"]} (i reescriure text_planer)')
                params_canvis += [vell, nou]
        informe.append('')
        art = next((r for r in T['articles'] if r['article'] == nom and vigent(r)), None)
        if art:
            vell = dict(art); vell.update(vigent='NO', vigent_fins_a=a.data, accio='afegir al final')
            nou = dict(art); nou.update(font=re.sub(r'\(M\d+\)', f'({a.mod})', art.get('font', '')),
                                        bopa=f'BOPA núm. {a.bopa}, {a.data}', modificacio=a.mod,
                                        vigent='SÍ', accio=f'substituir la fila {nom}')
            articles_canvis += [vell, nou]
    if apartats_canvis or params_canvis:
        nou_doc('II', '', notes='articles ' + ', '.join(arts))
    escriu('apartats.csv', apartats_canvis, COLS_AP + ['accio'])
    escriu('claus_parametres.csv', params_canvis, COLS_CP + ['accio'])
    escriu('articles.csv', articles_canvis, list(T['articles'][0].keys()) + ['accio'])

# ------------------------------------------------------------------ sortida
escriu('documents.csv', docs_nous, COLS_DOC)
escriu('fitxes_noves.csv', fitxes_noves, COLS_FITXA)
escriu('fitxes_antigues.csv', fitxes_velles, ['id_fitxa', 'vigent', 'substituida_per', 'vigent_fins_a'])
escriu('unitats_noves.csv', unitats_noves, list(T['unitats'][0].keys()))

cap = [f'# {a.mod} — BOPA núm. {a.bopa}, {a.data}\n',
       f'PDF llegits: {len(fitxes_pdf)} fitxes' + (', volum II' if volum2 else '') +
       (f'; sense processar: {", ".join(altres)}' if altres else '') + '.\n']
cua = ['## Què has de fer ara\n',
       '1. Llegeix aquest informe i comprova cada canvi amb el PDF.',
       '2. A les taules de norma/encamp/taules/: afegeix-hi les files de `documents.csv` i `fitxes_noves.csv`; a les files '
       'de `fitxes_antigues.csv`, posa-hi `vigent`, `substituida_per` i `vigent_fins_a`.',
       '3. A les fitxes noves, omple `pdf_drive_id` amb l\'identificador del PDF al Drive.',
       '4. Norma: als CSV, la columna `accio` diu què fer amb cada fila (afegir-la al final o substituir-ne '
       'una). Reescriu el `text_planer` dels paràmetres canviats; queden amb `revisat = NO`.',
       '5. Puja `planols/*.webp` a `public/planols/` (mira\'ls abans).',
       '6. Segueix NOVA-MODIFICACIO.md des del pas 6 (comprovar i publicar).']
if avisos: cua = ['## Avisos\n'] + [f'- {x}' for x in avisos] + [''] + cua
open(os.path.join(SORTIDA, 'informe.md'), 'w', encoding='utf-8').write('\n'.join(cap + informe + cua) + '\n')
print(f'Fet: {SORTIDA}/informe.md · {len(fitxes_noves)} fitxes · {len(apartats_canvis) // 2} apartats '
      f'· {len(params_canvis) // 2} paràmetres canviats')
