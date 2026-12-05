# -*- coding: utf-8 -*-
"""Ordino: el catàleg comunal de béns protegits (BOPA núm. 130 del 3-11-2025) a norma/ordino/cataleg.json.

El llistat és a l'article 6 de les ordinacions del catàleg (pàgines 1.312–1.316 del PDF del BOPA): una taula girada, amb
dues columnes de béns per pàgina. Per a cada bé: nom, nivell de protecció, número (el del plànol de proteccions) i
coordenades X i Y. Els títols de la taula en donen la categoria (BIC, BI, espais de presumpció arqueològica, inventari
comunal) i el tipus (monument, conjunt arquitectònic, construcció, arbre singular, itinerari…).

Les coordenades són en Lambert III Sud francès (EPSG:27563), com a la Massana. N'hi ha d'escrites de maneres diferents
(«533.881», «533880651», «534017,368», «533466.52 / …»): es normalitzen i es descarten les que cauen fora d'Ordino. Amb
la posició, s'hi posa la unitat d'actuació que conté el bé (data/ordino/recintes.geojson).

Els noms són els de les cases, esglésies, camins i elements; no hi ha noms de persones propietàries.

    python3 scripts/ordino/cataleg.py BOPA130.pdf
"""
import json, os, re, sys
import pymupdf

PDF = sys.argv[1]
ARREL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SORTIDA = os.path.join(ARREL, 'norma', 'ordino', 'cataleg.json')
CAT = [(r"^BIC\.", 'BIC', "Bé d'interès cultural"), (r'^BI\. ', 'BI', 'Bé inventariat'),
       (r'^Espais de presumpció', 'EPA', "Espai de presumpció arqueològica o paleontològica"),
       (r'^Inventari comunal', 'IC', 'Inventari comunal')]
TIPUS = [(r'^Fitxes Monuments', 'Monument'), (r'^Fitxes Conjunts', 'Conjunt arquitectònic'), (r'^Fitxes Zones', 'Zona arqueològica'),
         (r'^Construccions$', 'Construcció'), (r'^Àrees arqueològiques', 'Àrea arqueològica'), (r'^Espais naturals', 'Espai natural'),
         (r"^Catàleg d'arbres singulars", 'Arbre singular'), (r"^Catàleg de zones d'especial interès fluvial", "Zona d'especial interès fluvial"),
         (r'^Catàleg de molleres', 'Mollera'), (r"^Itineraris d'interès", "Itinerari d'interès"), (r'^Conjunts arquitectònics$', 'Conjunt arquitectònic')]
# columnes per la y d'inici de la línia (taula girada); dues meitats per pàgina (0: la de la y alta, que es llegeix primer)
COLS = (('nom', 640, 780, 0), ('niv', 595, 640, 0), ('id', 560, 595, 0), ('x', 505, 560, 0), ('y', 445, 505, 0),
        ('nom', 300, 445, 1), ('niv', 270, 300, 1), ('id', 235, 270, 1), ('x', 190, 235, 1), ('y', 135, 190, 1))

doc = pymupdf.open(PDF)
# el catàleg és cap al final del BOPA (pàgina 1.312 de 1.981): es busca des d'allà, que llegir 1.300 pàgines és lent
ordre = list(range(1250, doc.page_count)) + list(range(0, 1250))
inici = next(i for i in ordre if i < doc.page_count and 'Article 6. Llistat d’elements del catàleg' in doc[i].get_text())
pagines = range(inici, next(i for i in range(inici, inici + 10) if 'Article 7. Béns immobles' in doc[i].get_text()) + 1)

bens, cat, tip = [], None, None
for pg in pagines:
    L = []
    for b in doc[pg].get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ''.join(s['text'] for s in l['spans']).strip()
            if not t or l['dir'][1] > -0.9 or l['bbox'][0] < 105: continue
            c = next(((n, h) for n, a, z, h in COLS if a < l['bbox'][3] <= z), None)
            if c: L.append((c[1], (l['bbox'][0] + l['bbox'][2]) / 2, c[0], t))
    for h in (0, 1):
        files = [{'x': x, 'id': int(t), 'nom': [], 'c': {}} for hh, x, c, t in L if hh == h and c == 'id' and re.fullmatch(r'\d+', t)]
        # els noms de més d'una línia: línies del nom a menys de 8 punts formen un bloc, que va a la fila més propera
        noms = sorted((x, t) for hh, x, c, t in L if hh == h and c == 'nom')
        blocs = []
        titol = lambda t: any(re.match(rx, t) for rx, *_ in CAT + TIPUS) or t in ('arqueològiques', 'arquitectònics')
        for x, t in noms:
            if blocs and x - blocs[-1][-1][0] < 8.2 and not titol(t) and not titol(blocs[-1][-1][1]): blocs[-1].append((x, t))
            else: blocs.append([(x, t)])
        # un bloc que abasta més d'una fila (dos noms de dues línies tocant-se) es parteix per la fila més propera
        nous = []
        for bl in blocs:
            dins = [f for f in files if bl[0][0] - 4 <= f['x'] <= bl[-1][0] + 4]
            if len(dins) < 2 or titol(bl[0][1]): nous.append(bl); continue
            for f in dins: nous.append([(x, t) for x, t in bl if min(dins, key=lambda g: abs(g['x'] - x)) is f])
        blocs = [b for b in nous if b]
        for bl in blocs:
            if titol(bl[0][1]): pass
            else:
                xc = sum(x for x, _ in bl) / len(bl)
                f = min(files, key=lambda f: abs(f['x'] - xc), default=None)
                if f and abs(f['x'] - xc) <= 6 + (bl[-1][0] - bl[0][0]) / 2 and not f['nom']:
                    f['nom'], f['cat'], f['tip'] = bl, cat, tip
                    continue
                if f and abs(f['x'] - xc) <= 6 + (bl[-1][0] - bl[0][0]) / 2: print('  nom sobrant:', f['id'], bl, file=sys.stderr)
            for _, t in bl:
                for rx, k, nom in CAT:
                    if re.match(rx, t): cat, tip = (k, nom), None
                for rx, nom in TIPUS:
                    if re.match(rx, t): tip = nom
        for hh, x, c, t in L:
            if hh != h or c in ('id', 'nom'): continue
            f = min(files, key=lambda f: abs(f['x'] - x), default=None)
            if f and abs(f['x'] - x) <= 4: f['c'].setdefault(c, []).append((x, t))
        bens += [(pg, h, f) for f in files]

from shapely.geometry import shape, Point
from pyproj import Transformer
LAMBERT = Transformer.from_crs('EPSG:27563', 'EPSG:4326', always_xy=True)
rec = json.load(open(os.path.join(ARREL, 'data', 'ordino', 'recintes.geojson')))['features']
pols = [(f['properties']['fitxa'], shape(f['geometry'])) for f in rec if f['properties'].get('fitxa')]


def coord(s, eix):
    s = (s or '').split('/')[0].split(' - ')[0].strip().rstrip('-').strip()
    if re.fullmatch(r'\d{2,3}\.\d{3}', s): s = s.replace('.', '')            # «533.881» → 533881
    s = s.replace(',', '.')
    try: v = float(s)
    except ValueError: return None
    if v > 1e7: v /= 1000                                                      # «533880651» → 533880,651
    return v if (500000 < v < 560000 if eix == 'x' else 20000 < v < 45000) else None


out, vistos = [], set()
for pg, h, f in bens:
    c = f['c']
    nom = re.sub(r'\s+', ' ', ' '.join(t for _, t in f['nom'])).strip()
    if not nom:
        print('  sense nom:', f['id'], file=sys.stderr); continue
    if (f['id'], nom) in vistos: continue
    vistos.add((f['id'], nom))
    niv = next((t for _, t in c.get('niv', []) if re.fullmatch(r'\d', t)), None)
    cat = f.get('cat') or (None, None)
    b = {'codi': str(f['id']), 'nom': nom, 'tipus': f.get('tip') or cat[1], 'categoria': cat[0],
         'nivell': f'Nivell {niv}' if niv else None}
    x = coord(next((t for _, t in c.get('x', [])), None), 'x')
    y = coord(next((t for _, t in c.get('y', [])), None), 'y')
    if x and y:
        lon, lat = LAMBERT.transform(x, y)
        if 1.44 < lon < 1.62 and 42.53 < lat < 42.67:
            b['lon'], b['lat'] = round(lon, 6), round(lat, 6)
            pt = Point(lon, lat)
            b['ua'] = sorted({n for n, P in pols if P.buffer(0.00008).contains(pt)}) or None
    out.append({k: v for k, v in b.items() if v is not None})

json.dump({'_nota': "Catàleg comunal d'edificis, espais i elements d'interès del POUP d'Ordino (revisió excepcional, BOPA núm. 130 "
           "del 3-11-2025; article 6 de les seves ordinacions). Generat per scripts/ordino/cataleg.py. «codi»: número del bé als "
           "plànols de proteccions; «lon/lat»: coordenades del llistat; «ua»: unitat d'actuació dibuixada que el conté.",
           'bens': sorted(out, key=lambda b: int(b['codi']))}, open(SORTIDA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
from collections import Counter
print(len(out), 'béns ·', dict(Counter(b.get('categoria') for b in out)), '·', dict(Counter(b.get('tipus') for b in out)), '·',
      sum(1 for b in out if b.get('lon')), 'situats ·', sum(1 for b in out if b.get('ua')), 'dins una unitat')
