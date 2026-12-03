# -*- coding: utf-8 -*-
"""Andorra la Vella: les normes urbanístiques del POUP (volum 3a) a norma/andorra-la-vella/articles.json.

Estructura del PDF: «TÍTOL N.» amb el títol a la línia següent, «CAPÍTOL N. Títol», «Secció N. Títol» i
«Art.N.» amb el títol a la línia següent. Cada pàgina comença amb la capçalera («VOLUM 3A. NORMES
URBANÍSTIQUES», «PLA D'ORDENACIÓ I URBANISME PARROQUIAL D'ANDORRA LA VELLA» i el número), que es treu. L'índex
(línies amb punts de guia) es descarta: quan un article surt dues vegades, es queda el que té text.
Les pàgines de crèdits (noms de persones) no es copien.

    python3 scripts/andorra-la-vella/normes.py VOL3A.pdf norma/andorra-la-vella/articles.json
"""
import json, re, sys
import pymupdf

PDF, SORTIDA = sys.argv[1], sys.argv[2]
doc = pymupdf.open(PDF)
linies = []
for i, p in enumerate(doc):
    t = p.get_text().replace('­', '').replace('', '•')
    for l in t.split('\n'):
        s = l.strip()
        if not s or s.startswith('VOLUM 3A') or s.startswith('PLA D’ORDENACIÓ') or s.startswith("PLA D'ORDENACIÓ") \
                or re.fullmatch(r'\d{1,3}', s) or re.search(r'\.{5,}', s) or s in ('II.', 'I.', 'ÍNDEX', 'NORMES URBANÍSTIQUES'):
            continue
        linies.append((s, i + 1))

arts, cur, ctx = [], None, {'titol_doc': '', 'capitol': '', 'seccio': ''}
espera = None          # 'titol', 'capitol' o 'article': el títol és a la línia següent
for s, pg in linies:
    if re.match(r'^Secció\s+\d+\.\s*Art\.\d+\.\s*$', s):     # «…figura 1 de l'article Secció 3.Art.129.»: remissió mal composta
        if cur is not None: cur['linies'].append(s)
        continue
    m = re.match(r'^Art\.\s?(\d+)\.?\s*(.*)$', s)
    if m:
        cur = {'n': int(m.group(1)), 'titol': m.group(2).strip(), **ctx, 'pagina': pg, 'linies': []}
        arts.append(cur); espera = None if cur['titol'] else 'article'; continue
    m = re.match(r'^TÍTOL\s+(\d+)\.\s*(.*)$', s)
    if m:
        ctx.update(titol_doc=f'TÍTOL {m.group(1)}. {m.group(2)}'.strip(' .'), capitol='', seccio=''); cur = None
        espera = None if m.group(2).strip() else 'titol'; continue
    m = re.match(r'^CAPÍTOL\s+(\d+)\.\s*(.*)$', s)
    if m:
        ctx.update(capitol=f'CAPÍTOL {m.group(1)}. {m.group(2)}'.strip(' .'), seccio=''); cur = None
        espera = None if m.group(2).strip() else 'capitol'; continue
    m = re.match(r'^Secció\s+(\d+)\.\s*(.+)$', s)
    if m and len(s) < 140:
        ctx['seccio'] = f'Secció {m.group(1)}. {m.group(2)}'.strip(' .'); cur = None; espera = None; continue
    if espera == 'titol':
        ctx['titol_doc'] += ' ' + s; espera = None; continue
    if espera == 'capitol':
        ctx['capitol'] += ' ' + s; espera = None; continue
    if espera == 'article' and cur is not None:
        cur['titol'] = s.rstrip(' .'); espera = None; continue
    if cur is not None:
        cur['linies'].append(s)

APARTAT = re.compile(r'^(\d{1,2}\.|[a-z]\)|[a-z]\.\d+\)|[–\-•])\s*(.*)$')
for a in arts:
    aps, act = [], None
    for l in a.pop('linies'):
        sol = re.fullmatch(r'(\d{1,2}\.|[a-z]\)|[–\-•])', l)
        if sol:
            act = {'n': sol.group(1), 't': ''}; aps.append(act); continue
        m = APARTAT.match(l)
        if m and not (m.group(1) in '-–' and act and act['t'] and not re.search(r'[.:;]$', act['t'])):
            act = {'n': m.group(1), 't': m.group(2)}; aps.append(act)
        elif act is None:
            act = {'n': '', 't': l}; aps.append(act)
        else:
            act['t'] = (act['t'] + ' ' + l).strip()
    for ap in aps:
        ap['t'] = re.sub(r'(\w)- (\w)', r'\1\2', re.sub(r'\s+', ' ', ap['t'])).strip()
    a['apartats'] = [ap for ap in aps if ap['t']]
    a['text'] = '\n'.join(((ap['n'] + ' ') if ap['n'] else '') + ap['t'] for ap in a['apartats'])
    for k in ('capitol', 'seccio'):
        if not a[k]:
            del a[k]

# l'índex hi deixa còpies sense text: es queda la que en té
millor = {}
for a in arts:
    if a['text'] or a['n'] not in millor:
        millor[a['n']] = a
ordre = []
for a in arts:
    if millor[a['n']] is a and a not in ordre and a['text']:
        ordre.append(a)
json.dump(ordre, open(SORTIDA, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
ns = [a['n'] for a in ordre]
print(f'{len(ordre)} articles ({ns[0]}–{ns[-1]}); salts: {[f"{x}→{y}" for x, y in zip(ns, ns[1:]) if y != x + 1][:20]}')
