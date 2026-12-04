# -*- coding: utf-8 -*-
"""Canillo: plans parcials, actes de gestió, convenis i equivalents econòmics de la cessió → norma/canillo/taules/.

Mateix format que les taules d'Encamp ({"columnes": [...], "files": [...]}, una fila per línia, sense camps buits).
  - plans_parcials.json  plans parcials aprovats o en informació pública (BOPA 2026)
  - gestio.json          reparcel·lacions i convenis urbanístics (sense noms de propietaris ni de signants)
  - equivalents.json     equivalent econòmic de la cessió per m² de sostre (decret del 8-2-2024, BOPA núm. 19),
                         llegit de l'annex 1 del PDF; la clau és la de la revisió del 2023 (numeració d'aleshores)

    python3 scripts/canillo/gestio.py equiv.pdf
"""
import json, os, re, sys

ARREL = os.path.join(os.path.dirname(__file__), '..', '..')
D = os.path.join(ARREL, 'norma', 'canillo', 'taules')
os.makedirs(D, exist_ok=True)
drive = lambda i: f'https://drive.google.com/file/d/{i}/view'
fitxes = json.load(open(os.path.join(ARREL, 'norma', 'canillo', 'fitxes.json'), encoding='utf-8'))
ID = {f['nom']: f['id'] for f in fitxes}


def desa(nom, columnes, files):
    for f in files:
        for k in f:
            if k not in columnes: columnes.append(k)
    files = [{k: v for k, v in f.items() if v not in ('', None)} for f in files]
    cos = '{\n "columnes": ' + json.dumps(columnes, ensure_ascii=False, separators=(',', ':')) + ',\n "files": [\n' + \
          ',\n'.join('  ' + json.dumps(f, ensure_ascii=False, separators=(',', ':')) for f in files) + '\n ]\n}\n'
    open(os.path.join(D, nom + '.json'), 'w', encoding='utf-8').write(cos)
    print(nom, len(files))


# ------------------------------------------------------------------ plans parcials
PP = [
    dict(id_pp='PP-F8.4', ua='SUNC F8.4', ambit='Carretera de la Vall d’Incles', tipus='aprovació', estat='aprovat',
         decret='30-4-2026', bopa_num='45', bopa_data='6 de maig del 2026', url=drive('1D_jKlBQddDcEko9mue1Nq3xLs-OpmgbL'),
         nota='Informació pública acordada el 11-3-2026; sense al·legacions.'),
    dict(id_pp='PP-39.5', ua='SUBLE 39.5', ambit='Carretera del Forn, al Forn', tipus='aprovació', estat='aprovat',
         decret='16-9-2026', bopa_num='107', bopa_data='23 de setembre del 2026', url=drive('1CBzgklUW3XRCfgFO1D9IqsheeEULDOK5'),
         nota='Informació pública: edicte del 9-7-2026 (BOPA núm. 78); sense al·legacions. Propietari únic: no cal associació de promoció urbanística.'),
    dict(id_pp='PP-49.2', ua='SUBLE 49.2', ambit='Prat de Furest, a Canillo', tipus='informació pública', estat='en tràmit',
         decret='6-11-2026', bopa_num='128', bopa_data='11 de novembre del 2026', url=drive('1ZZlURW5cUwy-QD0dp2-p_GJOWAKsQGlm'),
         nota='Edicte de sotmetiment a informació pública durant 20 dies hàbils; encara no és aprovat.'),
    dict(id_pp='PP-136', ua='SUBLE 136', ambit='Incles', tipus='informació pública', estat='en tràmit',
         decret='11-11-2026', bopa_num='130', bopa_data='12 de novembre del 2026', url=drive('1f_UrEgrmcxPnjccKJgd97ScOehR3_ihj'),
         nota='Edicte de sotmetiment a informació pública durant 20 dies hàbils; encara no és aprovat.'),
]
for p in PP:
    p['id_ua'] = ID.get(p['ua'], ''); p['classificacio'] = p['ua'].split()[0]
    assert p['id_ua'], p['ua']
desa('plans_parcials', ['id_pp', 'id_ua', 'ua', 'ambit', 'classificacio', 'tipus', 'estat', 'decret', 'bopa_num', 'bopa_data', 'url', 'nota'], PP)

# ------------------------------------------------------------------ reparcel·lacions i convenis
G = [
    dict(id='REP-F2', tipus='reparcel·lació econòmica', ua='PA-F2.1', id_ua=ID['PA-F2.1'], estat='aprovat',
         decret='23-7-2026', bopa_num='86', bopa_data='29 de juliol del 2026', url=drive('1VpFpata-H17yebYCy4nF91CaZgdWL_Ss'),
         que="Reparcel·lació simplement econòmica dels polígons PA-F2.1 i PA-F2.2 (carretera del Forn): reparteix entre els propietaris el cost de les obres d'urbanització pendents, sense canviar la forma de les finques.",
         obligacions="Els propietaris s'han de constituir en associació de promoció urbanística (APU) per fer les obres. Per edificar alhora que s'urbanitza cal un aval bancari del 15 % del cost de les obres. La cessió es paga amb l'equivalent econòmic quan es tramita la llicència d'edificació (a més de la cessió de sòl per a vialitat que pertoqui)."),
    dict(id='REP-F2', tipus='reparcel·lació econòmica', ua='PA-F2.2', id_ua=ID['PA-F2.2'], estat='aprovat',
         decret='23-7-2026', bopa_num='86', bopa_data='29 de juliol del 2026', url=drive('1VpFpata-H17yebYCy4nF91CaZgdWL_Ss'),
         que="Reparcel·lació simplement econòmica dels polígons PA-F2.1 i PA-F2.2 (carretera del Forn): reparteix entre els propietaris el cost de les obres d'urbanització pendents, sense canviar la forma de les finques.",
         obligacions="Els propietaris s'han de constituir en associació de promoció urbanística (APU) per fer les obres. Per edificar alhora que s'urbanitza cal un aval bancari del 15 % del cost de les obres. La cessió es paga amb l'equivalent econòmic quan es tramita la llicència d'edificació (a més de la cessió de sòl per a vialitat que pertoqui)."),
    dict(id='CV-1P00041', tipus='conveni urbanístic', parcela='1P00041', estat='informació pública',
         decret='27-5-2026', bopa_num='56', bopa_data='3 de juny del 2026', url=drive('1v8EWN0lyi2zao9zhBZ2kezBrHCqOd3tD'),
         que="Conveni de cessió anticipada de terreny per a vialitat entre un particular i el Comú, per eixamplar el marge dret de la carretera secundària de Prats (CS-250), en sentit de pujada.",
         obligacions="El conveni es pot consultar al Comú (Departament d'Obres) durant 15 dies hàbils des de la publicació."),
]
desa('gestio', ['id', 'tipus', 'ua', 'id_ua', 'parcela', 'estat', 'decret', 'bopa_num', 'bopa_data', 'url', 'que', 'obligacions'], G)

# ------------------------------------------------------------------ equivalents econòmics de la cessió (2024)
import pymupdf
t = pymupdf.open(sys.argv[1])[1].get_text()
toks = [x.strip() for x in t.split('\n') if x.strip()]
toks = toks[toks.index('SUC 137'):]
# noms del 2024 → fitxa vigent (M05). Els que no tenen fitxa amb aquest nom queden sense id_ua.
ALIES = {'SUC 137': 'SUC 137-PP', 'SUC A': 'SUC A-ALDOSA', 'SUC C': 'SUC C1.1-CANILLO', 'SUC P': 'SUC P-PRATS',
         'SUC R': 'SUC R-RANSOL', 'SUC S': 'SUC S-SOLDEU', 'SUC T': 'SUC T-TARTER', 'SUC M': 'SUC M-MERITXELL',
         'SUC F1': 'SUC F1.1-Ribagrossa', 'SUC F3': 'SUC F3.1 a F3.7', 'SUC F11': 'SUC F11.1 a F11.7',
         'SUC T12': 'SUC T12-PP', 'SUC R7a': 'SUC R7', 'SUC R7bcd': 'SUC R7'}
E = []
i = 0
while i + 2 < len(toks) + 1 and i < len(toks):
    nom, clau, val = toks[i:i + 3]
    assert re.match(r'^(SUC|PA-)', nom) and re.match(r'^\d(\.\d)?$', clau) and re.match(r'^[\d.]+,\d\d$', val), (nom, clau, val)
    fit = ALIES.get(nom, nom)
    E.append(dict(nom_2024=nom, ua=fit if fit in ID else '', id_ua=ID.get(fit, ''), clau_2024=clau,
                  eur_m2_sostre=val, decret='8-2-2024', bopa_num='19', bopa_data='14 de febrer del 2024'))
    i += 3
desa('equivalents', ['nom_2024', 'ua', 'id_ua', 'clau_2024', 'eur_m2_sostre', 'decret', 'bopa_num', 'bopa_data'], E)
print('equivalents sense fitxa vigent:', sorted({e['nom_2024'] for e in E if not e['id_ua']}))
