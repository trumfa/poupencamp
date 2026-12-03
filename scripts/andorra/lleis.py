# -*- coding: utf-8 -*-
"""Normes generals d'Andorra (LGOTU i reglaments) a norma/andorra/<id>/articles.json.

Els PDF són els textos consolidats del Portal jurídic del Principat d'Andorra («text refós sense caràcter oficial»),
amb text real. Estructura: exposició de motius, índex i cos; «Títol …», «Capítol …», «Secció …» i
«Article N. Títol» (o «Article N» i el títol a la línia següent, com al Reglament urbanístic), més disposicions
(addicionals, transitòries, derogatòries, finals) i annexos.

Es descarten la capçalera de cada pàgina («Portal jurídic…», la data i el número) i els índexs: quan un article surt
més d'una vegada (a l'índex i al cos), es queda el que té text.

    python3 scripts/andorra/lleis.py <id> FITXER.pdf          (id: lgotu, reglament-urbanistic, …)
"""
import json, os, re, sys
import pymupdf

ID, PDF = sys.argv[1], sys.argv[2]
# per defecte, norma/andorra/<id>; un tercer argument la posa en una altra carpeta (ordinacions d'un POUP, per exemple)
SORT = sys.argv[3] if len(sys.argv) > 3 else os.path.join('norma', 'andorra', ID)
doc = pymupdf.open(PDF)

linies = []
for i, p in enumerate(doc):
    t = p.get_text().replace('ﬁ', 'fi').replace('ﬂ', 'fl').replace('­', '')
    ls = t.split('\n')
    # la capçalera: «Portal jurídic del Principat d’Andorra», la data i el número de pàgina
    while ls and (not ls[0].strip() or ls[0].startswith('Portal jurídic') or re.fullmatch(r'\s*\d{1,2}-\d{1,2}-\d{4}\s*', ls[0]) or re.fullmatch(r'\s*\d{1,3}\s*', ls[0])):
        ls.pop(0)
    for l in ls:
        st = l.strip()
        # capçaleres d'altres documents: «P L A   D ’ O R D E N A C I Ó …» (lletres espaiades), «ORDINACIONS REGULADORES - 10»
        if re.fullmatch(r'(\S ){8,}\S?.*', st) or re.fullmatch(r'ORDINACIONS [A-ZÀ-Ú ]+\s*-\s*\d+', st) or re.fullmatch(r'\d{1,3}', st):
            continue
        if st and st != '[Mostra/Amaga]':
            linies.append((l.rstrip(), i + 1))

ART = re.compile(r'^Article (\d+(?: (?:bis|ter|quater))?)(?:\.\s*(.*)|\s{2,}(.*)|\s+(?=[A-ZÀ-Ú])(.*))?$')
DISP = re.compile(r'^(Disposici(?:ó|ons) (?:addicional|transitòria|derogatòria|final)s?(?: [a-zà-ú]+)?)\.?\s*(.*)$')
ANNEX = re.compile(r'^(Annex(?: [IVX\d]+)?)\.?\s*(.*)$')
CAP = [(re.compile(r'^(Títol (?:[IVXL]+|preliminar))\.?\s*(.*)$'), 'titol_doc'),
       (re.compile(r'^(Capítol (?:[IVXL\d]+|preliminar|primer|segon|tercer|quart|cinquè|sisè|setè|vuitè|novè|desè|onzè|dotzè|tretzè|catorzè|quinzè|setzè|dissetè|divuitè|dinovè|vintè))\.?\s*(.*)$'), 'capitol'),
       (re.compile(r'^(Secció (?:[IVXL\d]+|primera|segona|tercera|quarta|cinquena|sisena|setena|vuitena|novena|desena))\.?\s*(.*)$'), 'seccio')]

arts, cur, ctx = [], None, {'titol_doc': '', 'capitol': '', 'seccio': ''}
esperant_titol = False
for l, pg in linies:
    s = l.strip()
    m = ART.match(s)
    if m:
        cur = {'n': m.group(1) if ' ' in m.group(1) else int(m.group(1)), 'titol': (m.group(2) or m.group(3) or m.group(4) or '').strip().rstrip('.'), **ctx, 'pagina': pg, 'linies': []}
        arts.append(cur); esperant_titol = not cur['titol']; continue
    m = DISP.match(s)
    if m and len(s) < 120:
        cur = {'n': m.group(1), 'titol': m.group(2).strip(), **ctx, 'pagina': pg, 'linies': [], 'tipus': 'disposició'}
        arts.append(cur); esperant_titol = False; continue
    m = ANNEX.match(s)
    if m and len(s) < 120:
        cur = {'n': m.group(1), 'titol': m.group(2).strip(), **ctx, 'pagina': pg, 'linies': [], 'tipus': 'annex'}
        arts.append(cur); esperant_titol = False; continue
    fet = False
    for rx, k in CAP:
        m = rx.match(s)
        if m and len(s) < 160:
            ctx[k] = f'{m.group(1)}. {m.group(2)}'.strip(' .')
            if k == 'titol_doc':
                ctx['capitol'] = ctx['seccio'] = ''
            elif k == 'capitol':
                ctx['seccio'] = ''
            cur = None; fet = True; break
    if fet:
        continue
    if cur is None:
        continue
    if esperant_titol:              # «Article 3» i, a la línia següent, el títol (Reglament urbanístic)
        cur['titol'] = s; esperant_titol = False; continue
    cur['linies'].append(s)

# apartats: «1.», «2.1.», «a)», «-»; les línies partides s'ajunten
APARTAT = re.compile(r'^((?:\d{1,2}\.){1,3}|[a-z]\)|[a-z]\.\d+\)|[–\-•])\s+(.*)$')
for a in arts:
    aps, act = [], None
    for l in a.pop('linies'):
        m = APARTAT.match(l)
        if m:
            act = {'n': m.group(1), 't': m.group(2)}; aps.append(act)
        elif act is None:
            act = {'n': '', 't': l}; aps.append(act)
        else:
            # paràgraf nou si la línia anterior acaba en punt i aquesta comença en majúscula
            if re.search(r'[.:;]$', act['t']) and re.match(r'^[A-ZÀ-Ú«"]', l) and not act['n']:
                act = {'n': '', 't': l}; aps.append(act)
            else:
                act['t'] = (act['t'] + ' ' + l).strip()
    for ap in aps:
        ap['t'] = re.sub(r'\s+', ' ', ap['t']).strip()
    a['apartats'] = [ap for ap in aps if ap['t']]
    a['text'] = '\n'.join(((ap['n'] + ' ') if ap['n'] else '') + ap['t'] for ap in a['apartats'])

# l'índex: cada article hi surt sense text; es queda l'última aparició amb text
millor = {}
for a in arts:
    k = str(a['n'])
    if a['text'] or k not in millor or (not millor[k]['text'] and a['titol']):
        millor[k] = a
ordre, vist = [], set()
for a in arts:
    k = str(a['n'])
    if k not in vist and millor[k] is a:
        ordre.append(a); vist.add(k)
for a in ordre:
    if not a['text'] and a['titol'].lower().startswith('sense contingut'):
        # article buidat per una modificació: es conserva, marcat
        a['titol'] = '(sense contingut)'; a['apartats'] = [{'n': '', 't': 'Sense contingut.'}]; a['text'] = 'Sense contingut.'
        a['derogat'] = {'per': 'text consolidat', 'nota': 'sense contingut al text consolidat'}
ordre = [a for a in ordre if a['text']]
for a in ordre:
    for k in ('titol_doc', 'capitol', 'seccio'):
        if not a.get(k):
            a.pop(k, None) if k != 'titol_doc' else a.__setitem__(k, a.get(k) or 'Text')
    if not a['titol']:
        a['titol'] = '(sense títol)'

os.makedirs(SORT, exist_ok=True)
json.dump(ordre, open(os.path.join(SORT, 'articles.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
nums = [a['n'] for a in ordre if isinstance(a['n'], int)]
salts = [f'{x}→{y}' for x, y in zip(nums, nums[1:]) if y != x + 1]
print(f'{ID}: {len(ordre)} articles i disposicions ({len(nums)} numerats, {nums[0] if nums else "-"}–{nums[-1] if nums else "-"}); salts: {salts[:15]}')
