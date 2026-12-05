# -*- coding: utf-8 -*-
"""Ordino: les normes urbanístiques del POUP (volum I, text de la 1a modificació, febrer del 2026) a JSON.

Un registre per article: número, títol, títol i capítol on és, pàgina del PDF i els apartats
(«1.», «2.», «a)»…) amb el seu text.

    python scripts/ordino/normes.py VOLI.pdf norma/ordino/articles.json

Després: scripts/ordino/apartats.py (correccions d'apartats) i scripts/ordino/modificacions.py (modificacions posteriors).
"""
import json, re, sys
import pymupdf

PDF, SORTIDA = sys.argv[1], sys.argv[2]
doc = pymupdf.open(PDF)
CAP = re.compile(r"^\s*Revisió excepcional POUP d[’']Ordino\s*\n\s*\d+\s*\n")
# el cos comença on hi ha «NORMES URBANÍSTIQUES» sense punts d'índex
inici = next(i for i in range(doc.page_count) if re.search(r'^\s*NORMES URBANÍSTIQUES\s*$', doc[i].get_text(), re.M)
             and 'Article 1.' in doc[i].get_text() and '.....' not in doc[i].get_text())
linies = []
for pg in range(inici, doc.page_count):
    t = CAP.sub('', doc[pg].get_text())
    for l in t.split('\n'):
        if l.strip(): linies.append((l.rstrip(), pg + 1))

arts, cur, titol, capitol, espera_titol = [], None, '', '', False
for l, pg in linies:
    s = l.strip()
    m = re.match(r'^(TÍTOL\s+[IVX]+)\s*:?\s*(.*)$', s)
    if m: titol = (m.group(1) + ': ' + m.group(2)).strip(); continue
    m = re.match(r'^(CAPÍTOL\s+\d+)\s*:?\s*(.*)$', s)
    if m: capitol = (m.group(1) + ': ' + m.group(2)).strip(); continue
    m = re.match(r'^Article\s+(\d+)\.\s*(.*)$', s)
    if m and len(m.group(2)) < 160:
        cur = {'n': int(m.group(1)), 'titol': m.group(2).strip(), 'titol_doc': titol, 'capitol': capitol, 'pagina': pg, 'linies': []}
        arts.append(cur); espera_titol = not m.group(2).strip(); continue
    if cur is None: continue
    if espera_titol:                       # «Article 1.» i el títol a la línia següent (pot ocupar-ne dues)
        cur['titol'] = (cur['titol'] + ' ' + s).strip()
        espera_titol = s[-1:].isalpha() and len(s) > 55 and not s.endswith('.')
        continue
    cur['linies'].append(s)

for a in arts:
    text = '\n'.join(a.pop('linies'))
    text = re.sub(r'([a-zà-ú,’])\n(?=[a-zà-ú(])', r'\1 ', text)
    aps, act = [], None
    for l in text.split('\n'):
        m = re.match(r'^(\d{1,2}\.(?!\d)|[a-z]\))\s*(.*)$', l)   # «2.000m²» no és l'apartat 2.
        if m: act = {'n': m.group(1), 't': m.group(2)}; aps.append(act)
        elif act is None: act = {'n': '', 't': l}; aps.append(act)
        else: act['t'] = (act['t'] + ' ' + l).strip()
    a['apartats'] = [{'n': x['n'], 't': re.sub(r'\s+', ' ', x['t']).strip()} for x in aps if x['t'].strip() or x['n']]
    a['text'] = re.sub(r'[ \t]+', ' ', text).strip()

json.dump(arts, open(SORTIDA, 'w'), ensure_ascii=False, indent=1)
print(len(arts), 'articles ·', arts[0]['n'], '…', arts[-1]['n'], file=sys.stderr)
print('números que no surten:', sorted(set(range(1, arts[-1]['n'] + 1)) - {a['n'] for a in arts}), file=sys.stderr)
