# -*- coding: utf-8 -*-
"""Escaldes-Engordany: aplica a les fitxes del 2018 les modificacions definitives del POUPEE i escriu fitxes.json.

Entrada: norma/escaldes/fitxes-2018.json (scripts/escaldes/fitxes.py) i els annexos de cada modificació (PDF de la
carpeta del Drive, descarregats en un directori, amb els noms de sota). Cada annex és la fitxa sencera tornada a
publicar (plànol i/o text): es llegeix amb el mateix lector que els volums i substitueix la fitxa del 2018. El que hi
havia abans queda a `historial` (només els camps que canvien). Les fitxes afectades per modificacions que només
tenen acord provisional (V) es marquen a `en_tramit`.

No es copien noms de particulars dels acords (la II modificació són resolucions de recursos de particulars).

    python3 scripts/escaldes/fitxes_mod.py DIRECTORI_ANNEXOS
"""
import copy, json, os, sys
import pymupdf

sys.path.insert(0, os.path.dirname(__file__))
from fitxes import fitxes as llegeix, corregeix_usos  # noqa: E402

D = sys.argv[1]
F = json.load(open('norma/escaldes/fitxes-2018.json', encoding='utf-8'))
per_id = {f['id']: f for f in F}

# (modificació, data, codi de la fitxa, annexos, què diu el decret)
MODS = [
    ('M01', '2019-02-26', 'UA-SUble-11', ['m1a1.pdf', 'm1a2.pdf'],
     'Dades físiques, dades per al desenvolupament i paràmetres per al desenvolupament de l\'àmbit (annexos 1 i 2).'),
    ('M02', '2019-02-04', 'UA-SUble-45', ['m2s45.pdf'],
     'Se suprimeix el perímetre de protecció al voltant d\'una surgència d\'aigua (resolució de la CTU sobre un recurs). '
     'Només canvia el plànol de la fitxa.'),
    ('M02', '2019-02-04', 'UA-SUC-01', ['m2c01.pdf'],
     'Una parcel·la del carrer del Pui es classifica com a sòl urbà consolidat (resolució de la CTU sobre un recurs).'),
    ('M02', '2019-02-04', 'UA-SUble-10', ['m2s10.pdf'],
     'S\'adapta a la modificació de la UA-SUC-01 (resolució de la CTU sobre un recurs).'),
    ('M02', '2019-02-04', 'UA-SUble-04.2', ['m2s02.pdf'],
     'S\'afegeix a les determinacions fonamentals de l\'ordenació que els terrenys que havien format part de la '
     'urbanització només participaran en els costos proporcionals del vial urbanitzador (resolució de la CTU).'),
    ('M03', '2019-08-19', 'UA-SUble-21', ['m3a1.pdf'], 'Fitxa redactada de nou (annex 1 de la III modificació).'),
    ('M03', '2019-08-19', 'PA-14', ['m3a6.pdf'], 'Fitxa redactada de nou (annex 6 de la III modificació).'),
    ('M03', '2019-08-19', 'UA-SUNC-08', ['m3a11.pdf'], 'Fitxa redactada de nou (annex 11 de la III modificació).'),
    ('M03', '2019-08-19', 'UA-SUNC-09', ['m3a12.pdf'], 'Fitxa redactada de nou (annex 12 de la III modificació).'),
    ('M03', '2019-08-19', 'UA-SUble-25', ['m3a13.pdf'], 'Fitxa redactada de nou (annex 13 de la III modificació).'),
    ('M03', '2019-08-19', 'UA-SUble-30', ['m3a17.pdf'], 'Fitxa redactada de nou (annex 17 de la III modificació).'),
    ('M03', '2019-08-19', 'UA-SUble-13', ['m3a18.pdf'], 'Fitxa redactada de nou (annex 18 de la III modificació).'),
    ('M03', '2019-08-19', 'UA-SUble-08', ['m3a19.pdf'], 'Fitxa redactada de nou (annex 19 de la III modificació).'),
]
# camps que es comparen i se substitueixen; la resta (id, nom, cls, vol, pàgines del 2018) es manté
CAMPS = ['titol', 'superficie_m2', 'dades', 'desenvolupament', 'text', 'usos']

TRAMIT = {'PA-06': 'V modificació (acord provisional del 19-8-2019): s\'exclou una parcel·la, que passa a la UA-SUC-1.5.',
          'UA-SUC-01': 'V modificació (acord provisional del 19-8-2019): canvis de límits (UA-SUC-1.3, 1.5 i 1.11).',
          'PA-14': 'V modificació (acord provisional del 19-8-2019): s\'elimina el polígon d\'actuació, que passa a la UA-SUC-1.3.'}

noves = []
for mod, data, codi, annexos, nota in MODS:
    pags = [p for a in annexos for p in pymupdf.open(os.path.join(D, a))]
    fx = llegeix(None, inici=0, pagines=pags, codi_defecte=codi)
    if len(fx) != 1 or fx[0]['nom'] != codi:
        raise SystemExit(f'{mod} {codi}: he llegit {[f["nom"] for f in fx]}')
    noves.append((mod, data, codi, annexos, nota, fx[0]))
corregeix_usos([n[-1] for n in noves])

for mod, data, codi, annexos, nota, nova in noves:
    f = per_id[codi.replace('-', '_').replace('.', '_')]
    abans = {}
    for k in CAMPS:
        v = nova.get(k)
        if k == 'text':
            v = {s: t for s, t in (v or {}).items() if t}
        if not v and k in ('titol', 'dades', 'desenvolupament', 'usos', 'superficie_m2'):
            continue                     # l'annex no ho porta (p. ex. només el plànol): queda el del 2018
        if k == 'text' and not v:
            continue
        if f.get(k) != v:
            abans[k] = copy.deepcopy(f.get(k))
            f[k] = v
    f.setdefault('historial', []).append({'per': mod, 'data': data, 'tipus': 'modificada', 'nota': nota,
                                          'annexos': annexos, 'canvia': sorted(abans) or ['plànol'], 'abans': abans})
    if nova.get('pagina_planol'):
        f['planol_font'] = f'{mod}, {annexos[0]}'
    print(f'{mod} {codi}: canvia {sorted(abans) or "només el plànol"}')

for codi, nota in TRAMIT.items():
    per_id[codi.replace('-', '_').replace('.', '_')].setdefault('en_tramit', []).append(
        {'per': 'M05', 'nota': nota + ' No aplicada: falta l\'aprovació definitiva.'})

json.dump(F, open('norma/escaldes/fitxes.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'{len(F)} fitxes; modificades: {sum(1 for f in F if f.get("historial"))}; en tràmit: {len(TRAMIT)}')
