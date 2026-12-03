# -*- coding: utf-8 -*-
"""Andorra la Vella: les claus de zona del POUP a norma/andorra-la-vella/claus.json, a partir dels articles.

Al POUP d'Andorra la Vella cada zona és una secció («Secció 3. Zona d'edificació aïllada semi intensiva (clau Z-3)»)
i cada paràmetre és un article («Edificabilitat màxima», «Alçada reguladora», «Condicions d'ús»…). Les subzones amb
article propi («Zona d'edificació aïllada semi intensiva la Margineda (clau Z-3m)») són claus pròpies.
La clau s'escriu sense guionet (Z3, Z3m), com a les fitxes. La versió planera («pl») es fa a mà i es conserva.

    python3 scripts/andorra-la-vella/claus.py
"""
import json, os, re

A = json.load(open('norma/andorra-la-vella/articles.json', encoding='utf-8'))
SORT = 'norma/andorra-la-vella/claus.json'
vell = json.load(open(SORT, encoding='utf-8'))['claus'] if os.path.exists(SORT) else {}
VOCAB = [(r"tipus d.ordenaci", "Sistema d'ordenació"), (r'parcel', 'Parcel·la mínima'), (r'façana mínima', 'Front mínim de parcel·la'),
         (r'edificabilitat', "Índex d'edificabilitat"), (r'alçada', 'Alçada màxima'), (r'nombre (màxim )?d.habitatges|densitat', "Densitat d'habitatges"),
         (r'ocupaci', 'Ocupació màxima de la parcel·la'), (r'fondària', 'Profunditat edificable'), (r'separaci', 'Separacions a veïns'),
         (r'cobert|llosat', 'Cobertes'), (r'façanes', 'Composició i acabats de façanes'), (r'condicions d.ús', 'Usos'),
         (r'aparcament', 'Aparcament'), (r'espai lliure|sòl lliure|no edificat', 'Espais lliures'), (r'subsol|soterrani', 'Planta soterrani'),
         (r'volats|sortints', 'Cossos i elements volats')]
clau = lambda t: (m.group(1).replace('-', '').replace(' ', '') if (m := re.search(r'\((?:[Cc]lau\s*)?(Z\s*-?\s*[\w.]+)\)', t or '')) else None)
nom_zona = lambda t: re.sub(r'\s*\((?:[Cc]lau\s*)?Z[^)]*\)\s*$', '', re.sub(r'^Secció\s+\d+\.\s*', '', t)).strip()

claus, ordre = {}, []
for a in A:
    k = clau(a.get('seccio', ''))
    if not k or not a.get('capitol', '').startswith('CAPÍTOL 2') or 'Zona' not in a.get('seccio', ''):
        continue
    sub = clau(a['titol'])
    if sub and sub != k:                      # subzona amb article propi
        ks, nom, p = sub, nom_zona(a['titol']), 'Condicions especials'
    else:
        ks, nom, p = k, nom_zona(a['seccio']), None
    c = claus.setdefault(ks, {'n': nom, 't': 'zona', 'a': None, 'f': None, 'valors': []})
    if ks != k:
        c['dins'] = k
    if ks not in ordre:
        ordre.append(ks)
    t = a['titol'].lower()
    if p is None and t.startswith('definici'):
        c['a'] = f'Article {a["n"]}'; c['f'] = a['text'].split('\n')[0][:700]; continue
    if p is None:
        p = next((nom for pat, nom in VOCAB if re.search(pat, t)), a['titol'])
    c['valors'].append({'p': p, 'a': f'Article {a["n"]}', 'no': a['text'][:3000], 't_article': a['titol']})

for k, c in claus.items():
    pl = {(v['p'], v['a']): v.get('pl') for v in (vell.get(k) or {}).get('valors', []) if v.get('pl')}
    for v in c['valors']:
        if (v['p'], v['a']) in pl:
            v['pl'] = pl[(v['p'], v['a'])]
out = {'_nota': "Claus de zona del POUP d'Andorra la Vella, generades per scripts/andorra-la-vella/claus.py a partir dels articles de "
                "la regulació de les zones. «no» és el text literal de l'article; «pl», la versió planera (feta a mà).",
       'claus': {k: claus[k] for k in ordre}}
json.dump(out, open(SORT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k in ordre:
    print(f'{k:8} {len(claus[k]["valors"]):2} paràmetres · {claus[k]["n"][:70]}')
