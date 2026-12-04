# -*- coding: utf-8 -*-
"""Encamp: les regles per edifici de les làmines de l'annex 04 (subzona 1-1, conjunt de les Bons) que no són a les illes E i F
(aquestes les posa aplica_m05_m06.py, perquè la M05 les canvia). Transcrites del volum II de la M04 (BOPA núm. 135,
pàgines 107-119). Idempotent.

    python3 scripts/encamp/illes_bons.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from taules import llegeix, desa

NO_ = 'No pot augmentar la seva volumetria.'
P = 'Pot augmentar {} respectant la geometria de la coberta actual.'
EV = "El present estudi volumètric defineix una envolupant màxima. Els paràmetres d'ordenació de l'edificació són els definits a la Subzona 1-1 (Clau 1-1) completats amb els següents paràmetres d'ordenació específics."
ILLES = [
    ('A', 'Illa A. Estudi volumètric 01', [(1, 'Casa', 'Edifici a enderrocar.'), (2, 'Casa', 'Edifici a enderrocar.')],
     ('EV01', [EV, "L'edificació ha d'estar formada per 3 volums.",
               "Cada volum ha de tenir una coberta a dues aigües seguint la direcció de les pendents definides al volum màxim.",
               "Els volums han de tenir un retranqueig mínim entre ells segons es defineix a l'esquema adjunt.",
               "La façana frontal de cada volum ha de fer un mínim de 6,00 metres de longitud i un màxim de 10,00 metres.",
               "La planta en contacte amb el vial únicament pot ocupar la part grafiada amb gris a l'esquema inferior i l'acabat de la façana ha de ser 100% amb pedra natural. Únicament pot tenir l'obertura de la porta del garatge i la d'accés a l'habitatge, totes dues cegues i sense vidre. No es poden fer finestres en aquesta planta.",
               "L'aplicació de l'alçada màxima es mesura des del punt més baix del perímetre d'intersecció de l'edificació sobre el vial.",
               "Cada dimensió de l'envolupant en planta d'aquesta ordenació volumètrica es pot ajustar fins a un 10% sense augmentar la superfície de l'envolupant definit.",
               "Aquest edifici té la consideració d'edifici."])),
    ('B', 'Illa B', [(3, 'Casa', NO_), (4, 'Cort/Era', "Pot augmentar fins arribar al ràfec de l'edificació núm. 5, respectant la geometria de la coberta actual."),
                     (5, 'Cort/Era', NO_), (6, 'Casa', NO_), (7, 'Casa', P.format('1,00 m')), (8, 'Casa', P.format('1,00 m')), (9, 'Casa', NO_),
                     (10, 'Casa', 'Pot augmentar 3,00 m respectant la geometria de la coberta actual, amb dues vessants de la coberta, direcció Est-Oest.'),
                     (11, 'Casa', NO_)], None),
    ('B2', 'Illa B. Estudi volumètric 02', [],
     ('EV02', [EV, "L'edificació només tindrà 1 volum, format per dos àmbits amb tractament diferents. Aquest volum està format per l'Àmbit A i per l'Àmbit B.",
               "L'Àmbit A ha de tenir una coberta a dues aigües seguint la direcció de les pendents definides al volum màxim; l'Àmbit B ha de tenir coberta plana.",
               "L'Àmbit A tindrà 4 façanes, i cadascuna d'elles es compon per un únic pla de façana.",
               "L'aplicació de l'alçada màxima es mesura des del punt més baix del perímetre d'intersecció de l'edificació sobre el Passeig de Mojàcar.",
               "En l'Àmbit B, únicament es poden obrir obertures a partir de 1,70 m de la cota del paviment acabat de la planta on estigui l'obertura, màxim poden fer 0,60x0,60 m i entre elles s'ha de deixar un mínim de separació de 1,20 m. Es permetrà una porta d'accés a l'habitatge tocant al passeig Mojàcar amb dimensions més grans.",
               "Cada dimensió de l'envolupant en planta d'aquesta ordenació volumètrica es pot ajustar fins a un 10% sense augmentar la superfície de l'envolupant definit.",
               "Aquest edifici té la consideració de casa."])),
    ('C', 'Illa C. Estudi volumètric 03', [(44, 'Corteta de Casa Pallàs', 'Aquest volum no es pot enderrocar.')],
     ('EV03', [EV, "La nova edificació ha d'estar formada per 4 volums.",
               "Cada volum ha de tenir una coberta a dues aigües seguint la direcció de les pendents definides al volum màxim en el cap de casa. En la planta baixa es permet coberta plana.",
               "Els volums han de tenir un retranqueig mínim entre ells segons es defineix a l'esquema adjunt.",
               "L'aplicació de l'alçada màxima es mesura des del punt més baix del perímetre d'intersecció de cada volum amb la callissa. El volum 01 es pren sobre el Passeig de Mojàcar.",
               "La planta baixa de cada volum pot ocupar el 100% de la part de la parcel·la que li pertoca.",
               "L'envolupant en planta d'aquesta ordenació volumètrica es pot ajustar fins a un 10% sense augmentar la superfície de l'envolupant definit.",
               "Aquest edifici té la consideració de borda."])),
    ('D', 'Illa D', [(12, 'Casa', 'No pot augmentar la seva volumetria. Les obres de rehabilitació i consolidació han de conservar les obertures i els cossos volats, no es poden obrir noves obertures.'),
                     (13, 'Casa', NO_), (35, 'Cobert', NO_)], None),
    ('G', 'Illa G', [(29, 'Casa', NO_), (30, 'Casa', NO_), (31, 'Casa', NO_),
                     (32, 'Casa', 'Pot augmentar 3,00 m, només en la façana del carrer del Cobert, i fer coberta a dues aigües.'), (33, 'Casa', NO_), (34, 'Casa', NO_)], None),
    ('G2', 'Illa G. Estudi volumètric 04', [],
     ('EV04', [EV, "L'edificació ha d'estar formada per 2 volums.",
               "Cada volum ha de tenir una coberta a dues aigües seguint la direcció de les pendents definides al volum màxim.",
               "El volum A no ha de seguir els retranqueigs obligatòriament, però sempre ha de quedar inscrit dintre de l'envolupant màxima.",
               "L'aplicació de l'alçada màxima es mesura des del punt més baix del perímetre d'intersecció de cada volum sobre el vial.",
               "Aquest edifici té la consideració de casa."])),
    ('H', 'Illa H', [(36, 'Cort/Era', P.format('0,60 m')), (37, 'Cort/Era', P.format('0,60 m')), (38, 'Cort/Era', P.format('0,60 m')),
                     (39, 'Cort/Era', 'Pot augmentar 3,00 m el cos principal respectant la geometria de la coberta actual.'), (40, 'Cort/Era', NO_)], None),
    ('I', 'Illa I', [(41, 'Cobert', NO_), (42, 'Bé inventariat', NO_), (43, 'Cobert', NO_)], None),
    ('J', 'Illa J. Estudi volumètric 05', [(44, 'Cort/Era', NO_), (45, 'Casa', NO_), (47, 'Colomer', NO_)],
     ('EV05', [EV, "L'edificació ha d'estar formada per 3 volums.",
               "Cada volum ha de tenir una coberta a dues aigües seguint la direcció de les pendents definides al volum màxim.",
               "Els volums han de tenir un retranqueig mínim entre ells segons es defineix a l'esquema adjunt.",
               "La façana frontal i la posterior de cada volum han de fer un mínim de 6,00 metres de longitud i un màxim de 10,00 metres.",
               "L'aplicació de l'alçada màxima es mesura des del punt més baix del perímetre d'intersecció de l'edificació sobre el vial.",
               "Cada dimensió de l'envolupant en planta d'aquesta ordenació volumètrica es pot ajustar fins a un 10% sense augmentar la superfície de l'envolupant definit.",
               "Aquest edifici té la consideració de cort/era."])),
]
ap = llegeix('apartats')
ja = {x['id_apartat'] for x in ap['files']}
nous = []
for codi, titol, edificis, ev in ILLES:
    idx = f'AN04.I{codi}'
    if idx in ja:
        continue
    parts = [f"{n}. {t}: {r}" for n, t, r in edificis]
    if ev:
        parts.append(f"Estudi volumètric {ev[0]}: " + ' · '.join(ev[1]))
    nous.append({'id_apartat': idx, 'article': 'Annex 04', 'apartat': titol.split('.')[0], 'tema': 'edificació', 'abast': 'general',
                 'claus_aplicables': '1-1', 'modificacio': 'M04', 'vigent': 'SÍ',
                 'text': f"Conjunt de les Bons, {titol} (làmina gràfica de l’annex): " + ' '.join(parts)})
if nous:
    # abans de les illes E i F, per seguir l'ordre de les làmines
    k = next(i for i, x in enumerate(ap['files']) if x['id_apartat'] == 'AN04.IE')
    ap['files'][k:k] = nous
# l'ordre de les làmines: A, B, C, D, E, F, G, H, I, J
ORD = ['A', 'B', 'B2', 'C', 'D', 'E', 'F', 'G', 'G2', 'H', 'I', 'J']
pos = [i for i, x in enumerate(ap['files']) if x['id_apartat'].startswith('AN04.I')]
files = sorted((ap['files'][i] for i in pos), key=lambda x: (ORD.index(x['id_apartat'][6:]), x.get('modificacio', '')))
for i, r in zip(pos, files):
    ap['files'][i] = r
desa('apartats', ap)
print(f'{len(nous)} apartats nous')
