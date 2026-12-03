# -*- coding: utf-8 -*-
"""Escaldes-Engordany: les normes urbanístiques del POUPEE (primera revisió, 2018) a norma/escaldes/articles-2018.json.

És el text de partida: les modificacions (I–VIII) s'hi apliquen després amb scripts/escaldes/modificacions.py, que
escriu articles.json consolidat amb l'historial de cada article.

Estructura del PDF: capçalera «4. NORMES URBANÍSTIQUES» i «Pàg. N de 141»; «TÍTOL II PARÀMETRES…», «CAPÍTOL  I …»,
«SECCIÓ 2 ZONA …» i «Article N  Títol». Les notes del text («(BOPA núm. 32 – any 24 – 11.7.2012 / art.6)») es
conserven tal com són. L'índex (línies amb punts de guia) es descarta.

    python3 scripts/escaldes/normes.py NORMES.pdf norma/escaldes/articles-2018.json
"""
import json, re, sys
import pymupdf

PDF, SORTIDA = sys.argv[1], sys.argv[2]
doc = pymupdf.open(PDF)
linies = []
for i, p in enumerate(doc):
    for l in p.get_text().replace('­', '').split('\n'):
        s = l.strip()
        if not s or s.startswith('4. NORMES URBANÍSTIQUES') or re.match(r'^P[àa]g\.?\s*\d+\s*de\s*\d+', s) or re.search(r'\.{5,}', s) \
                or re.fullmatch(r'\d{1,3}', s):
            continue
        linies.append((s, i + 1))

arts, cur, ctx = [], None, {'titol_doc': '', 'capitol': '', 'seccio': ''}
for s, pg in linies:
    m = re.match(r'^Article\s+(\d+(?:\s?bis)?)\s+(.*)$', s) or re.match(r'^Article\s+(\d+)\s*$', s)
    if m:
        n = m.group(1).replace(' ', ' ')
        cur = {'n': int(n) if n.isdigit() else n, 'titol': (m.group(2) if m.lastindex and m.lastindex >= 2 else '').strip(), **ctx, 'pagina': pg, 'linies': []}
        arts.append(cur); continue
    m = re.match(r'^(TÍTOL\s+[IVXL]+)\.?\s*(.*)$', s)
    if m and s.upper() == s:
        ctx.update(titol_doc=f'{m.group(1)} {m.group(2)}'.strip(), capitol='', seccio=''); cur = None; continue
    m = re.match(r'^(CAPÍTOL\s+[IVXL]+)\.?\s*(.*)$', s)
    if m:
        ctx.update(capitol=re.sub(r'\s+', ' ', f'{m.group(1)} {m.group(2)}').strip(), seccio=''); cur = None; continue
    m = re.match(r'^(SECCIÓ\s+\d+)\.?\s*(.*)$', s)
    if m and s.upper() == s:
        ctx['seccio'] = f'{m.group(1)} {m.group(2)}'.strip(); cur = None; continue
    if cur is not None:
        if not cur['titol']:
            cur['titol'] = s; continue
        cur['linies'].append(s)

APARTAT = re.compile(r'^(\d{1,2}\.(?:\d{1,2}\.?)?|[a-z]\)|[–\-•])\s*(.*)$')
for a in arts:
    aps, act = [], None
    for l in a.pop('linies'):
        if re.fullmatch(r'(\d{1,2}\.|[a-z]\)|[–\-•])', l):
            act = {'n': l, 't': ''}; aps.append(act); continue
        m = APARTAT.match(l)
        if m and not (m.group(1) in '-–' and act and act['t'] and not re.search(r'[.:;]$', act['t'])):
            act = {'n': m.group(1), 't': m.group(2)}; aps.append(act)
        elif act is None:
            act = {'n': '', 't': l}; aps.append(act)
        elif re.search(r'[.:]$', act['t']) and re.match(r'^[A-ZÀ-Ú]', l) and len(l) < 60 and not act['n']:
            act = {'n': '', 't': l}; aps.append(act)
        else:
            act['t'] = (act['t'] + ' ' + l).strip()
    for ap in aps:
        ap['t'] = re.sub(r'(\w)- (\w)', r'\1\2', re.sub(r'\s+', ' ', ap['t'])).strip()
    a['apartats'] = [ap for ap in aps if ap['t'] or ap['n']]
    a['text'] = '\n'.join(((ap['n'] + ' ') if ap['n'] else '') + ap['t'] for ap in a['apartats'])
    a['titol'] = re.sub(r'\s+', ' ', a['titol']).strip()
    for k in ('capitol', 'seccio'):
        if not a[k]:
            del a[k]

millor = {}
for a in arts:
    if a['text'] or a['n'] not in millor:
        millor[a['n']] = a
ordre = [a for a in arts if millor[a['n']] is a and a['text']]
json.dump(ordre, open(SORTIDA, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
ns = [a['n'] for a in ordre if isinstance(a['n'], int)]
print(f'{len(ordre)} articles ({ns[0]}–{ns[-1]}); salts: {[f"{x}→{y}" for x, y in zip(ns, ns[1:]) if y != x + 1][:20]}')
