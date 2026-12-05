# -*- coding: utf-8 -*-
"""Ordino: els croquis de l'annex 1 de les normes (pàgines 119–130 del volum I) a l'article que els regula, amb títol.

`genera.py --figures ordino` retalla les figures i les assigna a l'últim article començat a la pàgina: els croquis de
l'annex, al final del volum, quedaven tots a l'article 275. Aquí es reassignen. Cada pàgina té un o dos croquis (a
l'esquerra i a la dreta); les pàgines 120 i 123 continuen els croquis 1 i 3. L'article és el que en regula el contingut
(el que el cita; si el citen diversos, l'article general: alçades màximes, modificació del terreny…).

    python3 scripts/ordino/figures.py
"""
import json, os

D = os.path.join(os.path.dirname(__file__), '..', '..', 'norma', 'ordino')
ALCADES, TERRENY, SOL_LLIURE = 142, 148, 149
CROQUIS = {    # fitxer → (croquis, títol, article)
    'p119-1.webp': ('A i B', 'Determinació dels punts de regulació A i B', ALCADES),
    'p119-2.webp': ('1', 'Alçada màxima en parcel·la per sota vial. Pendent del terreny de 0-40%', ALCADES),
    'p119-3.webp': ('1', 'Alçada màxima en parcel·la per sota vial. Pendent del terreny de 0-40%', ALCADES),
    'p120-1.webp': ('1', 'Alçada màxima en parcel·la per sota vial. Pendent del terreny de 0-40% (continuació)', ALCADES),
    'p120-2.webp': ('1', 'Alçada màxima en parcel·la per sota vial. Pendent del terreny de 0-40% (continuació)', ALCADES),
    'p121-1.webp': ('2', 'Alçada màxima en parcel·la per sota vial. Pendent del terreny de més del 40%', ALCADES),
    'p121-2.webp': ('2', 'Alçada màxima en parcel·la per sota vial. Pendent del terreny de més del 40%', ALCADES),
    'p121-3.webp': ('2', 'Alçada màxima en parcel·la per sota vial. Pendent del terreny de més del 40%', ALCADES),
    'p122-1.webp': ('3', 'Alçada màxima en parcel·la per sobre vial o entre vials', ALCADES),
    'p122-2.webp': ('3', 'Alçada màxima en parcel·la per sobre vial o entre vials', ALCADES),
    'p122-3.webp': ('3', 'Alçada màxima en parcel·la per sobre vial o entre vials', ALCADES),
    'p123-1.webp': ('3', 'Alçada màxima en parcel·la per sobre vial o entre vials (continuació)', ALCADES),
    'p123-2.webp': ('3', 'Alçada màxima en parcel·la per sobre vial o entre vials (continuació)', ALCADES),
    'p124-1.webp': ('4', "Esglaonament de l'edifici en carrers en pendent o interior de parcel·la", ALCADES),
    'p124-2.webp': ('5', "Regulació de l'AM per a habitatge unifamiliar per sobre d'un vial (zones ZU1, ZU2, ZR, ZA, ZP1b, ZP2 i ZP3, des de la 2a modificació)", ALCADES),
    'p125-1.webp': ('6', "Modificació del nivell natural del terreny per edificació per sota d'un vial en totes les zones", TERRENY),
    'p125-2.webp': ('7', "Sòl lliure d'edificació en parcel·les per sota d'un vial", SOL_LLIURE),
    'p126-1.webp': ('8', "Sòl lliure d'edificació en parcel·les per sobre d'un vial", SOL_LLIURE),
    'p126-2.webp': ('9', 'Modificació del terreny natural', TERRENY),
    'p127-1.webp': ('10', "Model d'exemple de caseta de camp", 163),
    'p127-2.webp': ('11', 'Esquema en planta orientatiu de la reculada volumètrica', 110),
    'p128-1.webp': ('12', 'Secció de la Carretera General 3. Tram de la Cortinada a el Serrat', 110),
    'p128-2.webp': ('12', 'Secció de la Carretera General 3. Tram de la Cortinada a el Serrat', 110),
    'p128-3.webp': ('13', "Secció de la Carretera General 3. Tram d'Ordino a la Cortinada", 110),
    'p128-4.webp': ('13', "Secció de la Carretera General 3. Tram d'Ordino a la Cortinada", 110),
    'p129-1.webp': ('14', 'Secció de la Carretera General 3. Aplicació a les claus ZR, ZA i ZAE', 113),
    'p129-2.webp': ('15', 'Secció de la Carretera General 3. Aplicació a les claus ZP', ALCADES),
    'p130-1.webp': ('16', 'Alçades màximes segons clau', ALCADES),
}
figs = json.load(open(os.path.join(D, 'figures.json'), encoding='utf-8'))
n = 0
for f in figs:
    if f['fitxer'] in CROQUIS:
        c, t, a = CROQUIS[f['fitxer']]
        f['article'], f['titol'], f['croquis'] = a, f'Croquis {c}. {t}', c
        n += 1
json.dump(figs, open(os.path.join(D, 'figures.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
from collections import Counter
print(n, 'croquis reassignats ·', dict(Counter(f['article'] for f in figs)))
