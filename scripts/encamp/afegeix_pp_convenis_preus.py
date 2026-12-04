# -*- coding: utf-8 -*-
"""Encamp: afegeix a les taules el planejament derivat i les dades complementàries publicades al BOPA (idempotent).

  - taules/plans_parcials.json: els plans parcials aprovats (9 decrets, 2023-2026). Sense noms de promotors.
  - taules/preus_repercussio.json: els preus de repercussió del sòl sobre el sostre edificat de les UA en SUC i SUCc
    (decret del 23-9-2022, BOPA núm. 115), per calcular l'equivalent econòmic de la cessió (art. 14.12 de les normes).
    Es llegeixen del PDF del decret (argument opcional); sense PDF, es manté la taula que hi ha.
  - web/convenis.json: els convenis sotmesos a informació pública del 2023 al 2026 (CV10-CV14). Les parts privades
    no s'hi escriuen: només «el Comú i la propietat».

    python3 scripts/encamp/afegeix_pp_convenis_preus.py [PDF_PREUS]
"""
import os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(__file__))
from taules import llegeix, desa

DR = lambda i: f'https://drive.google.com/file/d/{i}/view'
PP = [  # id, ua, àmbit, classificació, tipus, superfície, decret, BOPA, data del BOPA, Drive
    ('PP01', 'CASA_ARENY_1', 'Casa Areny - Sector S1 - àmbits 1 i 6', 'SUNC', 'modificació', '18.969', '26-5-2023', '71', '31 de maig del 2023', '1HiTFS3iTvKwg8K53RjdWqZYzQVqeYqBf'),
    ('PP02', 'MIRADOR_DEL_MIG_1', 'Mirador del Mig 1', 'SUNC', 'aprovació', '1.746', '6-2-2024', '19', '14 de febrer del 2024', '1uJ9yfcd6u2FL0g5DwG8JGIY_BQRLhHxm'),
    ('PP03', 'CALCINERA_3', 'Calcinera 3', 'SUBLE', 'aprovació', '33.116', '19-7-2024', '83', '24 de juliol del 2024', '1-BgejFVj-3TNE6kHYq0rF8rvDuqruVmJ'),
    ('PP04', 'AVIAR_4', 'Aviar 4', 'SUNC', 'aprovació', '19.637,78', '9-12-2024', '137', '18 de desembre del 2024', '1elLCl-t-iMod_flKg-dK9gngQMGkt2RY'),
    ('PP05', 'AJUSTANTS_DEL_MIG', 'Ajustants del Mig', 'SUNC', 'aprovació', '10.032', '3-2-2025', '18', '12 de febrer del 2025', '176Np_H0crlWRQod-iA3Yox_7_V9y59r-'),
    ('PP06', 'AVIAR_2', 'Aviar 2', 'SUNC', 'aprovació', '24.944,14', '30-5-2025', '68', '4 de juny del 2025', '1URG1NfmIqOmo6YPkxa6LV2koRMBC4vaD'),
    ('PP07', 'CLOS_1', 'Clos 1', 'SUNC', 'aprovació', '5.923,65', '27-6-2025', '80', '2 de juliol del 2025', '1xiHXfdcWaLQmiLKx_OcDhbnyjrdyjG8O'),
    ('PP08', 'NANTA_ALTA', 'Nanta Alta', 'SUBLE', 'aprovació', '12.554,44', '10-2-2026', '16', '18 de febrer del 2026', '1AvTwquNaefvUnl6b6pGQeI1Y0_mOJK4m'),
    ('PP09', 'HORTAL_DE_VILA', 'Hortal de Vila', 'SUNC', 'aprovació', '7.009,52', '25-9-2026', '111', '30 de setembre del 2026', '1Nyc29YrwiFQ-cthuAVoWkc5DXQU2ASd6'),
]
t = {'columnes': ['id_pp', 'id_ua', 'ambit', 'classificacio', 'tipus', 'estat', 'superficie_m2', 'decret', 'bopa_num', 'bopa_data', 'url', 'visible'],
     'files': [{'id_pp': i, 'id_ua': u, 'ambit': a, 'classificacio': c, 'tipus': tp, 'estat': 'aprovat', 'superficie_m2': s, 'decret': dc,
                'bopa_num': n, 'bopa_data': bd, 'url': DR(g), 'visible': 'SÍ'} for i, u, a, c, tp, s, dc, n, bd, g in PP]}
desa('plans_parcials', t)

# ---- preus de repercussió (del PDF del decret)
if len(sys.argv) > 1:
    import pymupdf
    d = pymupdf.open(sys.argv[1])
    ll = [l.strip() for i in range(1, len(d)) for l in d[i].get_text().split('\n') if l.strip()]
    U = llegeix('unitats')['files']
    norm = lambda s: re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode())
    idx = {norm(u.get('nom_oficial', '')): u['id_ua'] for u in U}
    cls, files, k = 'SUC', [], 0
    while k < len(ll) - 1:
        if re.search(r'\(SUCc\)', ll[k]):
            cls = 'SUCc'
        if re.match(r'^[\d.]+,\d{2}$', ll[k + 1]) and not re.match(r'^[\d.]+,\d{2}$', ll[k]) and not re.match(r'^(Núm|www|Comú|\d+/\d+$|\d+ de setembre)', ll[k]):
            files.append({'id_ua': idx.get(norm(ll[k]), ''), 'nom': ll[k], 'classificacio': cls, 'preu_eur_m2': ll[k + 1],
                          'decret': '23-9-2022', 'bopa_num': '115', 'bopa_data': '28 de setembre del 2022'})
            k += 2
        else:
            k += 1
    desa('preus_repercussio', {'columnes': ['id_ua', 'nom', 'classificacio', 'preu_eur_m2', 'decret', 'bopa_num', 'bopa_data'], 'files': files})
    print(f"preus: {len(files)} ({sum(1 for f in files if f['classificacio'] == 'SUCc')} SUCc); sense unitat: {[f['nom'] for f in files if not f['id_ua']]}")

# ---- convenis 2023-2026
CV = [
    ('CV10', 'Eixamplament d’un vial', '27 de març del 2023 (edicte del 3-4-2023, BOPA núm. 49 del 12-4-2023)',
     'Cessió de terrenys destinats a l’eixamplament d’un vial, entre el Comú i la propietat.', '', '1XTtegMkSnO4XWX6d9k-8kMe-yX9teeer'),
    ('CV11', 'Horta · cessió en béns immobles', '19 de febrer del 2025 (edicte del 21-3-2025, BOPA núm. 33 del 26-3-2025)',
     'Cessió obligatòria en forma de béns immobles en la unitat d’actuació SUNC Horta, entre el Comú i la propietat.', 'HORTA', '17JUQDMl-sZ7MNCq6XeMmO84n3E3qYKJ7'),
    ('CV12', 'Rigoder 7 i Rigoder 3 · concentració de la cessió', '19 d’agost del 2025 (edicte del 3-9-2025, BOPA núm. 103 del 10-9-2025)',
     'Cessió obligatòria i gratuïta del sòl de la unitat SUBLE Rigoder 7, que es concentra a la unitat SUBLE Rigoder 3 (els Cortals d’Encamp), entre el Comú i la propietat.',
     'RIGODER_7;RIGODER_3', '1AqFF7qynfLj4_zw8I7kvvnGUWdOCQupE'),
    ('CV13', 'Mirador del Mig 1 · cessió en béns immobles', 'Aprovat el 16 d’abril del 2025 (edicte del 26-2-2026, BOPA núm. 22 del 4-3-2026)',
     'Cessió obligatòria en forma de béns immobles en la unitat d’actuació SUNC Mirador del Mig 1, entre el Comú i la propietat.', 'MIRADOR_DEL_MIG_1', '1vZejwHt7S28RxT2-ip8uBVk24rTcQxvH'),
    ('CV14', 'Rigoder 3 · cessió anticipada', 'Aprovat l’11 de juny del 2026 (edicte del 15-7-2026, BOPA núm. 82 del 22-7-2026)',
     'Cessió anticipada de terrenys en la unitat d’actuació SUBLE Rigoder 3, entre el Comú i la propietat.', 'RIGODER_3', '1Cwb58grwTLgzE3oplrgoiTSXFDPRUYib'),
]
cv = llegeix('convenis')
for i, ti, da, ob, ua, g in CV:
    fila = {'id_conveni': i, 'titol': ti, 'data': da, 'objecte': ob, 'unitats': ua, 'document': DR(g), 'pagina_inici': '1', 'pagina_fi': '1', 'visible': 'SÍ'}
    cv['files'] = [f for f in cv['files'] if f['id_conveni'] != i] + [fila]
desa('convenis', cv)
print(f'{len(PP)} plans parcials; {len(CV)} convenis nous')
