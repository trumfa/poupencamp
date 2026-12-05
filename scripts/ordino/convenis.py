# -*- coding: utf-8 -*-
"""Ordino: els convenis urbanístics de l'annex 2 de la memòria (BOPA núm. 130 del 3-11-2025) a norma/ordino/convenis.json.

L'annex és una taula girada (pàgines 120–122 del PDF del BOPA): número, carpeta (el tram o l'any), data, signants,
objecte, coordenades X i Y i referència cadastral. La majoria són cessions de terreny al Govern per eixamplar la CG-3.

Dades personals (CLAUDE.md): els signants i l'objecte porten noms de persones i de societats; no es copien. Del text només
se'n treu, amb expressions regulars, el tipus de conveni, a favor de qui és i la finalitat. Les referències cadastrals
(«3P01271») i les coordenades sí que es guarden: identifiquen el terreny, no el propietari.

Les coordenades són en Lambert III Sud francès (EPSG:27563), com al catàleg. Amb la posició s'hi posa la unitat
d'actuació que conté el punt (data/ordino/recintes.geojson).

    python3 scripts/ordino/convenis.py BOPA130.pdf
"""
import json, os, re, sys
import pymupdf

PDF = sys.argv[1]
ARREL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SORTIDA = os.path.join(ARREL, 'norma', 'ordino', 'convenis.json')
MESOS = {m: i + 1 for i, m in enumerate(['gener', 'febrer', 'març', 'abril', 'maig', 'juny', 'juliol', 'agost', 'setembre',
                                        'octubre', 'novembre', 'desembre'])}
MESOS['bril'] = 4

doc = pymupdf.open(PDF)
inici = next(i for i in range(doc.page_count - 1) if 'LLISTAT CONVENIS' in doc[i + 1].get_text())     # la portada de l'annex
linies = []          # (pàgina, x, columna, text): la taula és girada, cada fila és una x i cada columna una y
for pg in range(inici + 1, inici + 4):
    for b in doc[pg].get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ''.join(s['text'] for s in l['spans']).strip()
            if not t or l['dir'][1] > -0.9: continue
            y1 = l['bbox'][3]
            col = 'id' if y1 > 700 else 'data' if y1 > 645 else 'signants' if y1 > 500 else 'objecte' if y1 > 230 \
                else 'x' if y1 > 200 else 'y' if y1 > 172 else 'ref'
            linies.append((pg, (l['bbox'][0] + l['bbox'][2]) / 2, col, t))     # x: el centre de la línia
linies.sort()
# cada conveni comença a la línia de la columna «id» que comença per un número
files, inicis = [], set()
for k, (pg, x, col, t) in enumerate(linies):
    if col == 'id' and re.match(r'^\d+(\s+i\s+\d+)?\s', t):
        files.append({'pg': pg, 'x': x, 'c': {'id': [t]}}); inicis.add(k)
for k, (pg, x, col, t) in enumerate(linies):
    if k in inicis: continue
    cands = [f for f in files if f['pg'] == pg]
    if not cands: continue
    f = min(cands, key=lambda f: abs(f['x'] - x))      # cada cel·la és centrada a la seva fila
    if abs(f['x'] - x) > 25: continue
    f['c'].setdefault(col, []).append(t)

from shapely.geometry import shape, Point
from pyproj import Transformer
LAMBERT = Transformer.from_crs('EPSG:27563', 'EPSG:4326', always_xy=True)
rec = json.load(open(os.path.join(ARREL, 'data', 'ordino', 'recintes.geojson')))['features']
pols = [(f['properties']['fitxa'], shape(f['geometry'])) for f in rec if f['properties'].get('fitxa')]
# els convenis 1–12 i 90 (2019–2023) tenen l'objecte llarg i les línies es barregen entre files: classificats a mà
MANUAL = {
    1: {'tipus': "cessió d'ús", 'a_favor_de': 'Comú', 'finalitat': "una àrea de repòs i de divulgació de la història de l'electricitat (antic transformador d'Ansalonga)"},
    2: {'tipus': "cessió d'ús", 'a_favor_de': 'Comú', 'nota': 'Per 5 anys, prorrogables de 2 en 2 anys.'},
    3: {'tipus': 'cessió de la propietat', 'a_favor_de': 'Comú', 'nota': 'Cessió anticipada i perpètua.'},
    4: {'tipus': "cessió d'ús", 'a_favor_de': 'Comú', 'finalitat': 'aparcament públic', 'nota': 'A precari i gratuïta.'},
    5: {'tipus': "cessió d'ús", 'a_favor_de': 'Comú', 'finalitat': 'aparcament públic', 'nota': 'Per 5 anys, prorrogables de 2 en 2 anys.'},
    6: {'tipus': 'cessió de la propietat', 'a_favor_de': 'Comú', 'nota': "Cessió perpètua i gratuïta d'una franja de terreny."},
    7: {'tipus': 'reserva de sòl', 'a_favor_de': 'Comú', 'finalitat': 'la desviació de Llorts', 'nota': 'Eventual cessió: el propietari reserva el sòl per a la desviació.'},
    8: {'tipus': 'cessió de la propietat', 'a_favor_de': 'Comú', 'nota': 'Cessió anticipada i perpètua.'},
    9: {'tipus': 'reparcel·lació', 'a_favor_de': 'Comú', 'nota': "Fixa els paràmetres urbanístics de la parcel·la que resultarà d'una futura reparcel·lació."},
    10: {'tipus': 'cessió temporal', 'a_favor_de': 'Govern', 'finalitat': "l'eixample de la CG-3 a Llorts", 'nota': 'El Comú i el Quart de Llorts cedeixen temporalment dues parcel·les.'},
    11: {'tipus': 'cessió de la propietat', 'a_favor_de': 'Govern i Comú', 'finalitat': "la desviació d'Ordino (PSNIV i PSIVA)",
         'nota': "Cessions anticipades; els propietaris conserven els drets urbanístics del terreny cedit, que compten en el repartiment d'edificabilitat de la unitat d'actuació."},
    12: {'tipus': 'servitud de pas', 'a_favor_de': 'Comú', 'finalitat': "el pas de vehicles i persones i subministrament elèctric de la urbanització (UA 21)"},
    90: {'tipus': 'cessió de la propietat', 'a_favor_de': 'Comú', 'nota': 'Cessió anticipada i perpètua.'},
}
num = lambda s: float(s.replace('.', '').replace(',', '.')) if s and re.match(r'^\d{5,6}([.,]\d+)?$', s.strip()) else None

convenis = []
for f in files:
    c = {k: ' '.join(v) for k, v in f['c'].items()}
    m = re.match(r'^(\d+)(?:\s+i\s+(\d+))?\s+(.*)$', c['id'])
    ids = [int(x) for x in m.groups()[:2] if x]
    carpeta = re.sub(r'\s*Num ID\s*|\s*carpeta\s*', ' ', m.group(3)).strip()
    dm = re.search(r"(\d{1,2}) (?:de |d')?(\w+) (?:de |del )?(\d{4})", c.get('data', '') + ' ' + carpeta)
    data = f'{dm.group(3)}-{MESOS.get(dm.group(2).lower(), 0):02d}-{int(dm.group(1)):02d}' if dm and MESOS.get(dm.group(2).lower()) else None
    carpeta = re.sub(r"\s*\d{1,2} (?:de |d')?\w+ (?:de |del )?\d{4}.*$", '', carpeta).strip()
    carpeta = re.sub(r'-\s*Terre$', '', carpeta).strip()                  # «…El Serrat-Terre» (tallat a l'original)
    carpeta = carpeta.replace('La cortinada', 'La Cortinada').replace(' terreny ', ' - Terreny ')
    tram = re.sub(r'^\d+\.\s*', '', carpeta) if not re.fullmatch(r'\d{4}', carpeta) else None
    obj, sig = c.get('objecte', ''), c.get('signants', '')
    # el tipus, el beneficiari i la finalitat (sense copiar-ne el text)
    benef = 'Govern' if re.search(r'favor del? Gove?rn|en benefici del Govern|favor del govern', obj, re.I) or \
        (sig.startswith('Govern') and not re.search(r'Comú d.Ordino (?:cedeix|la propietat)', obj)) else 'Comú' if re.search(r'Comú', obj + sig) else None
    tipus = ('reparcel·lació' if re.search(r'REPARCEL', obj) else 'servitud de pas' if re.search(r'servitud', obj, re.I)
             else 'reserva de sòl' if re.search(r'reservar el s[oò]l', obj) else "cessió d'ús" if re.search(r"l.ús|a precari", obj)
             else 'cessió de la propietat' if re.search(r'cede|traspass|propietat', obj, re.I) else None)
    final = ('aparcament públic' if re.search(r'aparcament', obj) else 'la desviació de Llorts' if re.search(r'desviació dels Llorts', obj)
             else "la desviació d'Ordino" if re.search(r"desviació d.Ordino", obj) else 'una àrea de repòs i divulgació' if re.search(r'repòs', obj)
             else "l'eixample de la CG-3" if tram or re.search(r'CG3|eixample', obj + carpeta) else None)
    if not tipus and tram and obj.strip() != '?': tipus = 'cessió de la propietat'
    if cv_man := MANUAL.get(ids[0]): tipus, benef, final = cv_man['tipus'], cv_man['a_favor_de'], cv_man.get('finalitat')
    refs = sorted(set(re.findall(r'\b\d[A-Z]\d{4,5}\b', c.get('ref', ''))))
    x, y = num(c.get('x')), num(c.get('y'))
    cv = {'id': ids[0], 'ids': ids if len(ids) > 1 else None, 'data': data, 'tram': tram, 'tipus': tipus, 'a_favor_de': benef,
          'finalitat': final, 'parcel·les': refs or None, 'nota': (MANUAL.get(ids[0]) or {}).get('nota')}
    if x and y and 500000 < x < 560000 and 20000 < y < 40000:
        lon, lat = LAMBERT.transform(x, y)
        cv['lon'], cv['lat'] = round(lon, 6), round(lat, 6)
        pt = Point(lon, lat)
        cv['ua'] = sorted({n for n, P in pols if P.buffer(0.0001).contains(pt)}) or None
    convenis.append({k: v for k, v in cv.items() if v is not None})

json.dump({'_nota': "Convenis urbanístics de l'annex 2 de la memòria de la revisió excepcional del POUP d'Ordino (BOPA núm. 130 "
           "del 3-11-2025). Generat per scripts/ordino/convenis.py. Sense els signants ni el text de l'objecte (hi ha noms de "
           "persones): només el tipus, a favor de qui és i la finalitat. «ua»: unitat d'actuació dibuixada que conté el punt.",
           'convenis': sorted(convenis, key=lambda c: c['id'])}, open(SORTIDA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
from collections import Counter
print(len(convenis), 'convenis ·', dict(Counter(c.get('tipus') for c in convenis)), '·', dict(Counter(c.get('a_favor_de') for c in convenis)),
      '·', sum(1 for c in convenis if c.get('lon')), 'situats ·', sum(1 for c in convenis if c.get('ua')), 'dins una unitat')
