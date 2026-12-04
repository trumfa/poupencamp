# -*- coding: utf-8 -*-
"""Sant Julià de Lòria: les claus de zona i de sistema del POUPSJL a norma/sant-julia/claus.json, a partir dels articles
consolidats. A Sant Julià cada zona té una secció de les normes amb un article per paràmetre (definició, subzones, sistema
d'ordenació, edificabilitat, parcel·la mínima, alçades, separacions, usos…): cada article és un paràmetre de la clau, amb el
text literal («no»). Les subzones (CE1, UC2, UA1, EA3…) es regulen dins de l'article de la seva zona.

    python3 scripts/sant-julia/claus.py
"""
import json, re

A = json.load(open('norma/sant-julia/articles.json', encoding='utf-8'))
CLAUS = [  # clau, nom, tipus, articles
    ('CE', "Zona de conservació de l'estructura urbana", 'zona', range(102, 114)),
    ('UC', 'Zona urbana contínua', 'zona', range(114, 125)),
    ('UA', 'Zona urbana aïllada', 'zona', range(125, 141)),
    ('OA', "Zona d'ordenació anterior", 'zona', range(141, 145)),
    ('EA', 'Edificació aïllada segons parcel·lació (sòl urbanitzable)', 'zona', range(51, 67)),
    ('C', 'Sistema de comunicació i zones de protecció', 'sistema', range(79, 84)),
    ('E', "Sistema d'equipaments comunitaris", 'sistema', range(84, 89)),
    ('P', 'Sistema de parcs i zones verdes', 'sistema', range(89, 92)),
    ('S', 'Sistema de serveis tècnics', 'sistema', range(92, 95)),
    ('H', 'Sistema hidrològic', 'sistema', range(95, 97)),
    ('TA', 'Traçat aeri', 'sistema', range(97, 98)),
]
per_n = {a['n']: a for a in A}
out = {}
for c, nom, t, rng in CLAUS:
    arts = [per_n[n] for n in rng if n in per_n]
    defi = next((a for a in arts if re.match(r'^Definici', a['titol'])), None)
    out[c] = {'n': nom, 't': t, 'a': f'Article {arts[0]["n"]}', 'f': re.sub(r'\s+', ' ', defi['text'])[:900] if defi else '',
              'valors': [{'p': a['titol'], 'a': f'Article {a["n"]}', 'no': a['text'][:3500], 't_article': a['titol']} for a in arts]}
PL = json.load(open('norma/sant-julia/claus-planer.json', encoding='utf-8'))
for c, k in out.items():
    if PL['f'].get(c):
        k['f_planer'] = PL['f'][c]
    for v in k['valors']:
        if PL['pl'].get(f"{c}|{v['p']}"):
            v['pl'] = PL['pl'][f"{c}|{v['p']}"]
json.dump({'_nota': "Claus de zona i de sistema del POUPSJL, generades per scripts/sant-julia/claus.py a partir dels articles consolidats. "
                    "«no» és el text literal de l'article; la versió planera («pl») encara no s'ha fet.", 'claus': out},
          open('norma/sant-julia/claus.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print({c: len(v['valors']) for c, v in out.items()})
