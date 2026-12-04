# -*- coding: utf-8 -*-
"""Canillo: les normes urbanístiques del POUPC (volum II de la modificació 5, pàgines 14-129) a JSON.

Un registre per article: número, títol, títol, capítol i secció on és, pàgina del BOPA i els
apartats («1.», «2.», «a)»…) amb el seu text.

    python scripts/canillo/normes.py M05.pdf norma/canillo/articles.json
"""
import json, re, sys
import pymupdf

PDF, SORTIDA = sys.argv[1], sys.argv[2]
doc = pymupdf.open(PDF)
CAP = re.compile(r'^\s*COMÚ DE CANILLO\s*\n\s*\d+/\d+\s*\n\s*www\.bopa\.ad\s*\n.*?\n\s*Núm\.\s*\d+\s*\n.*?Dipòsit legal: AND\.2-2015\s*\n', re.S)
PEU = re.compile(r'\n?\s*Normes Urbanístiques · Modificació 5 del POUPC\s*\n\s*Gener 2026\s*\n?\s*\d+\s*(\n|$)')
linies = []          # (text, pàgina)
for pg in range(14, 130):
    t = PEU.sub('\n', CAP.sub('', doc[pg - 1].get_text()))
    for l in t.split('\n'):
        if l.strip(): linies.append((l.rstrip(), pg))

arts, cur, titol, capitol, seccio = [], None, '', '', ''
for l, pg in linies:
    s = l.strip()
    m = re.match(r'^(TÍTOL\s+[IVX]+)\s*(.*)$', s)
    if m: titol = (m.group(1) + ' ' + m.group(2)).strip(); continue
    m = re.match(r'^(CAPÍTOL\s+[IVX]+)\s*(.*)$', s)
    if m: capitol = (m.group(1) + ' ' + m.group(2)).strip(); continue
    m = re.match(r'^(SECCIÓ\s+\d+)\s*(.*)$', s, re.I)
    if m: seccio = (m.group(1) + ' ' + m.group(2)).strip(); continue
    m = re.match(r'^Article\s+(\d+)\s{1,}(.+)$', s)
    if m and len(m.group(2)) < 160:
        cur = {'n': int(m.group(1)), 'titol': m.group(2).strip(), 'titol_doc': titol, 'capitol': capitol,
               'seccio': seccio, 'pagina': pg, 'linies': []}
        arts.append(cur); continue
    if cur is not None: cur['linies'].append(s)

def taula_alcades(ls):
    """Art. 113: el quadre d'alçades surt (en l'ordre del PDF) al final de l'apartat 5, columna per columna.
    Es treu d'aquí i es posa, en una línia per fila, a l'apartat 2 («…atendran al següent quadre:»)."""
    if 'Nombre de plantes' not in ls: return ls
    i = ls.index('Nombre de plantes')
    cel = ls[i + 3:i + 15]
    if len(cel) < 12 or not all(re.match(r'^PB', c) for c in cel[:4]): return ls
    files = [f'{cel[k]}, alçada reguladora de {cel[4 + k]} i alçada màxima del carener de {cel[8 + k]}' for k in range(4)]
    ls = ls[:i] + ls[i + 15:]
    j = next((k for k, l in enumerate(ls) if l.rstrip().endswith('següent quadre:')), None)
    if j is None: return ls
    return ls[:j + 1] + [f + ('.' if k == 3 else ';') for k, f in enumerate(files)] + ls[j + 1:]


def uneix_guions(text):
    """«bar-\nrestaurant» → «bar-restaurant»; però un incís entre guions («-amb mitgera\ncomuna- de») queda amb espai"""
    def f(m):
        abans = text[max(0, m.start() - 120):m.start() + 1].split('\n')[-1]
        obert = abans.count(' -') > abans.count('- ')
        return m.group(1) + '-' + (' ' if obert else '') + m.group(2)
    return re.sub(r'([a-zà-ú])-\n([a-zà-ú])', f, text)


for a in arts:
    text = uneix_guions('\n'.join(taula_alcades(a.pop('linies'))))
    text = re.sub(r'([a-zà-ú,])\n(?=[a-zà-ú])', r'\1 ', text)       # línies partides a mitja frase
    aps, act = [], None
    for l in text.split('\n'):
        m = re.match(r'^(\d{1,2}\.|[a-z]\)|-\s)\s*(.*)$', l)
        if m and (not m.group(1).startswith('-')):
            act = {'n': m.group(1), 't': m.group(2)}; aps.append(act)
        elif act is None:
            act = {'n': '', 't': l}; aps.append(act)
        else:
            act['t'] = (act['t'] + ' ' + l).strip()
    a['apartats'] = [{'n': x['n'], 't': re.sub(r'\s+', ' ', x['t']).strip()} for x in aps if x['t'].strip() or x['n']]
    a['text'] = re.sub(r'[ \t]+', ' ', text).strip()
    a['bopa'] = {'num': '33', 'data': "1 d'abril del 2026", 'mod': 'M05'}

json.dump(arts, open(SORTIDA, 'w'), ensure_ascii=False, indent=1)
print(len(arts), 'articles ·', arts[0]['n'], '…', arts[-1]['n'])
falten = sorted(set(range(1, arts[-1]['n'] + 1)) - {a['n'] for a in arts})
print('números que no surten:', falten)
