# -*- coding: utf-8 -*-
"""Encamp: el títol, el capítol, la secció i la pàgina de cada article de les normes (taules/articles.json), llegits del
Volum II publicat amb la modificació 4 (decret del 31-10-2025, BOPA núm. 135; és el text sencer vigent de les normes).
També hi afegeix l'annex 03 (carta de colors), que és gràfic i no hi era. Idempotent.

    python3 scripts/encamp/estructura.py PDF_MODIFICACIO_4
"""
import os, re, sys
import pymupdf
sys.path.insert(0, os.path.dirname(__file__))
from taules import llegeix, desa

ROMA = lambda s: re.sub(r'^(Títol)\s+([ivxl]+)', lambda m: f'{m.group(1)} {m.group(2).upper()}', s, flags=re.I)
d = pymupdf.open(sys.argv[1])
ctx, out = {'t': '', 'c': '', 's': ''}, {}
for i in range(6, 106):          # des de la pàgina 7 (abans hi ha el sumari)
    for s in (l.strip() for l in d[i].get_text().split('\n')):
        if not s or '....' in s:
            continue
        m = re.match(r'^(T[íi]tol\s+[IVXL]+)\.?\s*(.*)$', s, re.I)
        if m:
            ctx.update(t=ROMA(f'Títol {m.group(1).split()[1]}. {m.group(2)}'.strip(' .')), c='', s=''); continue
        if re.match(r'^Cap[íi]tol\s+\w+\.', s):
            ctx.update(c=s.rstrip('. '), s=''); continue
        if re.match(r'^Secci[óo]\s+\w+\.', s):
            ctx['s'] = s.rstrip('. '); continue
        m = re.match(r'^Article\s+(\d+)\.\s', s)
        if m and f'Article {m.group(1)}' not in out:
            out[f'Article {m.group(1)}'] = {'titol_doc': ctx['t'], 'capitol': ctx['c'], 'seccio': ctx['s'], 'pagina': str(i + 1)}
        m = re.match(r'^ANNEX\s+0(\d)', s)
        if m and f'Annex 0{m.group(1)}' not in out:
            out[f'Annex 0{m.group(1)}'] = {'titol_doc': 'Annexos', 'capitol': '', 'seccio': '', 'pagina': str(i + 1)}

COLORS = '01 NCS-S 0505-Y70R; 02 NCS-S 1005-Y60R; 03 NCS-S 0907-Y30R; 04 NCS-S 1111-Y35R; 05 NCS-S 1010-Y30R; 06 NCS-S 1005-Y30R; 07 NCS-S 0603-Y40R; 08 NCS-S 0804-Y30R; 09 NCS-S 0502-R50B; 10 NCS-S 0300-N; 11 NCS-S 1510-Y50R; 12 NCS-S 2010-Y50R; 13 NCS-S 1515-Y50R; 14 NCS-S 2020-Y40R; 15 NCS-S 1020-Y30R; 16 NCS-S 1515-Y30R; 17 NCS-S 1015-Y30R; 18 NCS-S 1015-Y20R; 19 NCS-S 1010-Y20R; 20 NCS-S 1015-Y10R; 21 NCS-S 1502-Y; 22 NCS-S 1505-Y40R; 23 NCS-S 2005-Y40R; 24 RAL 070 80 10; 25 NCS-S 1505-Y10R; 26 NCS-S 2005-Y20R; 27 NCS-S 1502-Y50R; 28 NCS-S 2005-Y30R; 29 NCS-S 2010-Y20R; 30 NCS-S 2005-Y; 31 NCS-S 3502-Y; 32 NCS-S 4005-Y50R; 33 NCS-S 3010-Y50R; 34 NCS-S 3005-Y50R; 35 NCS-S 3010-Y30R; 36 NCS-S 4010-Y30R; 37 RAL 070 70 10; 38 RAL 70 060 20; 39 NCS-S 3010-Y20R; 40 NCS-S 3010-Y10R; 41 NCS-S 2020-G90Y; 42 NCS-S 2020-G40Y; 43 NCS-S 3010-G10Y; 44 NCS-S 1010-R70B; 45 NCS-S 4020-R70B'
ar = llegeix('articles')
# un títol d'article partit en dues línies no es detecta: hereta el lloc de l'anterior
ant = None
for n in range(1, 89):
    k = f'Article {n}'
    if k not in out and ant:
        out[k] = dict(out[ant])
    ant = k if k in out else ant
for a in ar['files']:
    e = out.get(a['article'])
    if e and a.get('modificacio') in ('M04', 'M05') or (e and a['article'] == 'Article 42'):
        a.update({k: v for k, v in e.items() if v})
if not any(a['article'] == 'Annex 03' for a in ar['files']):
    k = next(i for i, a in enumerate(ar['files']) if a['article'] == 'Annex 04')
    ar['files'].insert(k, {'article': 'Annex 03', 'titol': 'Carta de colors', 'document': 'POUPE Vol II — Normes urbanístiques',
                           'etiqueta_curta': 'Annex 03 — Carta de colors', 'font': 'POUPE Vol II — Normes urbanístiques (M04)',
                           'bopa': 'BOPA núm. 135, 12/11/2025', 'url': 'https://www.bopa.ad', 'verificat': 'NO', 'modificacio': 'M04',
                           'vigent': 'SÍ', **out.get('Annex 03', {})})
    ap = llegeix('apartats')
    k = next(i for i, x in enumerate(ap['files']) if x['article'] == 'Annex 04')
    ap['files'].insert(k, {'id_apartat': 'AN03.1', 'article': 'Annex 03', 'apartat': '', 'modificacio': 'M04', 'vigent': 'SÍ', 'tema': 'edificació',
                           'abast': 'general', 'text': "Carta de colors (làmina gràfica del BOPA núm. 135, 12-11-2025, pàgina "
                                                       f"{out.get('Annex 03', {}).get('pagina', '97')}). Colors admesos, amb el codi NCS o RAL: " + COLORS + '.'})
    desa('apartats', ap)
# la pàgina és la del BOPA d'on surt el text de cada fila: la M05 i la M06 tenen el seu propi BOPA
PROPIA = {('Article 72', 'M05'): '5', ('Annex 04', 'M05'): '8', ('Article 42', 'M06'): '4'}
for a in ar['files']:
    if (a['article'], a.get('modificacio')) in PROPIA:
        a['pagina'] = PROPIA[(a['article'], a.get('modificacio'))]
# l'enllaç de cada article, al PDF del decret que el publica (abans, tots apuntaven a www.bopa.ad)
URL = {'M04': '1B3Fdz0DBFFCCv1R7qNtL7IoHmZjfzCIg', 'M05': '16n8RPZ18Nim_FGLvAOaqGUT7WGsWmnlb', 'M06': '1svqFxACsdSzTjlJztIi-rgN-gcLJINvM'}
for a in ar['files']:
    if a.get('modificacio') in URL:
        a['url'] = f"https://drive.google.com/file/d/{URL[a['modificacio']]}/view#page={a.get('pagina', '1')}"
desa('articles', ar)
sense = [a['article'] for a in ar['files'] if a.get('vigent') != 'NO' and not a.get('pagina')]
print(f'{len(out)} articles i annexos situats; sense pàgina: {sense}')
