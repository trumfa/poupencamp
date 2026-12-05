# -*- coding: utf-8 -*-
"""Ordino: les ordinacions del catàleg comunal (articles 1–23, BOPA núm. 130 del 3-11-2025) a
norma/ordino/cataleg-ordinacions/articles.json.

El catàleg comunal del POUP és un document a part (pàgines 1.304–1.545 del PDF del BOPA): una portada, l'índex, els
títols I–III amb els articles i el títol IV amb les fitxes de cada bé. Aquí es guarden els articles: són norma (diuen
què es pot fer en cada nivell de protecció, a la vora dels rius, en el paisatge…).

El llistat de béns de l'article 6 (pàgines girades 1.312–1.316) no es copia com a text: és a norma/ordino/cataleg.json
(scripts/ordino/cataleg.py). L'apartat 1 de l'article 6 hi remet.

    python3 scripts/ordino/cataleg_ordinacions.py BOPA130.pdf
"""
import json, os, re, sys
import pymupdf

PDF = sys.argv[1]
ARREL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
DIR = os.path.join(ARREL, 'norma', 'ordino', 'cataleg-ordinacions')
os.makedirs(DIR, exist_ok=True)

doc = pymupdf.open(PDF)
# el cos comença a la pàgina «TÍTOL I: DISPOSICIONS DE CARÀCTER GENERAL» del catàleg (sense punts d'índex) i acaba al títol IV
ordre = list(range(1250, doc.page_count)) + list(range(0, 1250))
inici = next(i for i in ordre if i < doc.page_count and 'CATÀLEG COMUNAL D’EDIFICIS, ESPAIS I ELEMENTS' in doc[i].get_text()
             and 'Article 1. El POUP i el Catàleg comunal' in doc[i].get_text() and '.....' not in doc[i].get_text())
fi = next(i for i in range(inici, inici + 40) if 'TÍTOL IV: DOCUMENTACIÓ GRÀFICA' in doc[i].get_text())

CAP_BOPA = re.compile(r'^.*?Dipòsit legal: AND\.2-2015\s*', re.S)
CAP_PAG = re.compile(r'^\s*Revisió excepcional POUP d’Ordino\s*\n\s*\d+\s*\n')
linies = []
for pg in range(inici, fi):
    t = CAP_PAG.sub('', CAP_BOPA.sub('', doc[pg].get_text()))
    for l in t.split('\n'):
        if l.strip(): linies.append((l.strip(), pg + 1))
# el llistat de l'article 6 (taula girada): de «Categoria de protecció» fins a «2. Els elements que integren…»
i0 = next(k for k, (l, _) in enumerate(linies) if l.startswith('Categoria de protecció'))
i1 = next(k for k, (l, _) in enumerate(linies) if l.startswith('2. Els elements que integren aquest catàleg'))
linies = linies[:i0] + linies[i1:]

arts, cur, titol, capitol = [], None, '', ''
for l, pg in linies:
    m = re.match(r'^(TÍTOL\s+[IVX]+)\s*[:.]?\s*(.*)$', l)
    if m: titol, capitol = f'{m.group(1)}: {m.group(2)}'.strip(), ''; continue
    m = re.match(r'^(CAPÍTOL\s+\d+)\s*[:.]?\s*(.*)$', l)
    if m: capitol = f'{m.group(1)}: {m.group(2)}'.strip(); continue
    if cur and not cur['linies'] and cur['titol'] and l.isupper(): continue
    m = re.match(r'^Article\s+(\d+)\.\s*(.*)$', l)
    if m:
        cur = {'n': int(m.group(1)), 'titol': m.group(2).strip(), 'titol_doc': titol, 'capitol': capitol, 'pagina': pg, 'linies': []}
        arts.append(cur); continue
    if cur is None: continue
    if not cur['titol']: cur['titol'] = l; continue
    # títol de dues línies (16, 20, 23): la continuació comença en minúscula i no acaba en punt
    if not cur['linies'] and l[:1].islower() and len(l) < 60 and not l.endswith('.'): cur['titol'] += ' ' + l; continue
    cur['linies'].append(l)

for a in arts:
    text = '\n'.join(a.pop('linies'))
    text = re.sub(r'([a-zà-ú,’;\-])\n(?=[a-zà-ú(·])(?![a-z]\)\s)', r'\1 ', text)          # línies partides
    text = re.sub(r'([a-zà-ú,’])\n(?=[A-ZÀ-Ú]{2,}\b)', r'\1 ', text)
    aps, act = [], None
    for l in text.split('\n'):
        m = re.match(r'^(\d{1,2}\.(?!\d)|[a-z]\))\s*(.*)$', l)
        if m: act = {'n': m.group(1), 't': m.group(2)}; aps.append(act)
        elif act is None: act = {'n': '', 't': l}; aps.append(act)
        else: act['t'] = (act['t'] + ' ' + l).strip()
    a['apartats'] = [{'n': x['n'], 't': re.sub(r'\s+', ' ', x['t']).strip()} for x in aps if x['t'].strip() or x['n']]
    a['titol'] = re.sub(r'\s+', ' ', a['titol']).strip()
    if a['n'] == 6:
        a['nota'] = "El llistat de béns de l'apartat 1 (taula) és a norma/ordino/cataleg.json, amb el número, el nom, la categoria i el nivell de cada bé."
    a['text'] = '\n'.join(((x['n'] + ' ') if x['n'] else '') + x['t'] for x in a['apartats'])

json.dump(arts, open(os.path.join(DIR, 'articles.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(arts), 'articles ·', [a['n'] for a in arts], '· pàgines', inici + 1, '–', fi)
