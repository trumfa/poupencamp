# -*- coding: utf-8 -*-
"""Encamp: aplica a les taules dues modificacions que hi faltaven (idempotent: es pot tornar a executar).

  - M06 (decret del 27-11-2026, BOPA núm. 141 del 2-12-2026): text nou de l'article 42 (aparcaments en obres de reforma
    o rehabilitació: s'hi afegeix la condició «d'una antiguitat superior a 15 anys»). La redacció de la M04 queda com a
    no vigent.
  - M05 (decret del 25-9-2026, BOPA núm. 111 del 30-9-2026): les làmines Illa E i Illa F de l'annex 04 (subzona 1-1, conjunt
    de les Bons). Abans no hi eren transcrites: s'hi posa la redacció de la M04 (no vigent) i la de la M05 (vigent).
    Canvis: a la Illa E, l'edifici 14 passa de casa a cobert (i el límit de la illa); a la Illa F, l'edifici 21 pot
    augmentar 3,00 m.

    python3 scripts/encamp/aplica_m05_m06.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from taules import llegeix, desa

F06, B06 = '2 de desembre del 2026', 'BOPA núm. 141, 2/12/2026'
F05 = '30 de setembre del 2026'

# ---- documents
doc = llegeix('documents')
if not any(d.get('modificacio') == 'M06' for d in doc['files']):
    doc['files'].append({'id_document': 'DOC0544', 'bopa_num': '141', 'bopa_data': F06, 'bopa_pagina': '2-4/4', 'volum': 'II',
                         'modificacio': 'M06', 'fase_aprovacio': 'Modificació 06 — Aprovació definitiva', 'n_fitxes': '1',
                         'extraccio_estat': 'única', 'notes': 'Article 42 (aparcaments en obres de reforma o rehabilitació)'})
    desa('documents', doc)

# ---- article 42 (M06)
NOU42 = ("Si un edifici existent, d’una antiguitat superior a 15 anys, requereix un increment del nombre de les places d’aparcament "
         "a resultes d’una reforma, rehabilitació, ampliació o canvi d’ús, i que per les seves característiques l’edifici no pugui "
         "encabir totes les places d’aparcament, s’admet que aquestes places que no puguin ser encabides en el mateix immoble se "
         "situïn en edificis de l’entorn, a una distància de l’edifici que no pot superar 500 m per als casos d’edificis ubicats a la "
         "Vall d’Encamp, i a l’interior de la urbanització de Sant Pere del Pas de la Casa per als casos d’edificis ubicats a la "
         "població del Pas de la Casa. En aquests casos, abans de sol·licitar la llicència d’ús de l’edificació, el propietari de "
         "l’edifici que requereixi les places d’aparcament complementàries ha d’adquirir aquestes places complementàries en règim "
         "de propietat o justificar un lloguer de les mateixes.")
art = llegeix('articles')
if not any(a['article'] == 'Article 42' and a.get('modificacio') == 'M06' for a in art['files']):
    i, vell = next((i, a) for i, a in enumerate(art['files']) if a['article'] == 'Article 42' and a.get('vigent') != 'NO')
    vell.update(vigent='NO', vigent_fins_a=F06)
    art['files'].insert(i + 1, {**{k: v for k, v in vell.items() if k not in ('vigent_fins_a',)}, 'font': 'POUPE Vol II — Normes urbanístiques (M06)',
                                'bopa': B06, 'modificacio': 'M06', 'vigent': 'SÍ'})
    desa('articles', art)
ap = llegeix('apartats')
if not any(x['article'] == 'Article 42' and x.get('modificacio') == 'M06' for x in ap['files']):
    i, vell = next((i, x) for i, x in enumerate(ap['files']) if x['article'] == 'Article 42' and x.get('vigent') != 'NO')
    vell.update(vigent='NO', vigent_fins_a=F06)
    ap['files'].insert(i + 1, {**{k: v for k, v in vell.items() if k != 'vigent_fins_a'}, 'text': NOU42, 'modificacio': 'M06', 'vigent': 'SÍ'})

# ---- annex 04: illes E i F (M04 → M05)
P = 'Pot augmentar {} respectant la geometria de la coberta actual.'
NO_ = 'No pot augmentar la seva volumetria.'
FIX = 'Pot augmentar fins arribar al ràfec de l’edificació núm. 16, respectant la geometria exacta de la coberta actual.'
ILLES = {
    'E': {'M04': [(14, 'Casa', NO_), (15, 'Casa', FIX), (16, 'Casa', NO_), (17, 'Casa', NO_), (18, 'Cort/Era', P.format('1,00 m')),
                  (19, 'Cort/Era', P.format('1,00 m')), (20, 'Cobert', NO_)],
          'M05': [(14, 'Cobert', NO_), (15, 'Casa', FIX), (16, 'Casa', NO_), (17, 'Casa', NO_), (18, 'Cort/Era', P.format('1,00 m')),
                  (19, 'Cort/Era', P.format('1,00 m')), (20, 'Cobert', NO_)]},
    'F': {'M04': [(21, 'Casa', NO_), (22, 'Casa', NO_), (23, 'Cort/Era', P.format('1,40 m')), (24, 'Cort/Era', P.format('1,90 m')),
                  (25, 'Casa', P.format('3,00 m')), (26, 'Casa', P.format('5,40 m')), (27, 'Casa', P.format('3,00 m')), (28, 'Casa', NO_)],
          'M05': [(21, 'Casa', P.format('3,00 m')), (22, 'Casa', NO_), (23, 'Cort/Era', P.format('1,40 m')), (24, 'Cort/Era', P.format('1,90 m')),
                  (25, 'Casa', P.format('3,00 m')), (26, 'Casa', P.format('5,40 m')), (27, 'Casa', P.format('3,00 m')), (28, 'Casa', NO_)]},
}
if not any(x.get('id_apartat') == 'AN04.IE' for x in ap['files']):
    darrer = max(i for i, x in enumerate(ap['files']) if x['article'] == 'Annex 04')
    nous = []
    for illa, v in ILLES.items():
        for mod in ('M04', 'M05'):
            text = f"Conjunt de les Bons, Illa {illa} (làmina gràfica de l’annex): " + ' '.join(f"{n}. {t}: {r}" for n, t, r in v[mod])
            nous.append({'id_apartat': f'AN04.I{illa}', 'article': 'Annex 04', 'apartat': f'Illa {illa}', 'text': text, 'tema': 'edificació',
                         'abast': 'general', 'claus_aplicables': '1-1', 'modificacio': mod,
                         **({'vigent': 'NO', 'vigent_fins_a': F05} if mod == 'M04' else {'vigent': 'SÍ'})})
    ap['files'][darrer + 1:darrer + 1] = nous
desa('apartats', ap)
print('fet')
