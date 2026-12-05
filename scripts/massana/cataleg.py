# -*- coding: utf-8 -*-
"""La Massana: el catàleg comunal de béns protegits de la 2a revisió (document 10) a norma/massana/cataleg.json.

El PDF (1.300 pàgines) és text de veritat:
  - pàgines 14–18: el llistat (codi, nom, categoria —BIC, BI, BPU, Altres— i nivell de protecció);
  - pàgines 19–1.300: una fitxa per bé, que comença amb el nom, el codi i el quart.
Els tipus de bé, pel final del codi: CA conjunts arquitectònics (UIP), EA elements arquitectònics, BARP béns arqueològics
i paleontològics, BSE socioculturals i etnològics, BN naturals, BAMP ambientals i paisatgístics.

Les coordenades de les fitxes («x = 533342 ; y = 26394») són en Lambert III Sud francès (EPSG:27563). Amb la posició, s'hi posa la unitat d'actuació que el conté
(data/massana/recintes.geojson, només les unitats dibuixades).

No es copien noms de persones: els noms dels béns són els de les cases i els elements («Casa Martí», «Era de Bringué»).

    python3 scripts/massana/cataleg.py 10_CATALEG.pdf
"""
import json, os, re, subprocess, sys, tempfile
import numpy as np, cv2, pymupdf

PDF = sys.argv[1]
ARREL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SORTIDA = os.path.join(ARREL, 'norma', 'massana', 'cataleg.json')
TIPUS = {'CA': 'Conjunt arquitectònic (unitat d\'interès patrimonial)', 'EA': 'Element arquitectònic',
         'BARP': 'Bé arqueològic o paleontològic', 'BSE': 'Bé sociocultural o etnològic', 'BN': 'Bé natural',
         'BAMP': 'Bé ambiental o paisatgístic'}
CODI = re.compile(r'^(?:00\.)?[A-Z]{3}\.[0-9A-Z.]*?(EA|CA|BARP|BSE|BN|BAMP)\.*$')
net = lambda c: c.rstrip('.')

doc = pymupdf.open(PDF)
# ------------------------------------------------------------------ el llistat
bens = {}
ultim = None
for i in range(13, 19):
    linies = {}
    for w in doc[i].get_text('words'): linies.setdefault(round(w[1] / 3), []).append(w)
    for y in sorted(linies):
        ls = sorted(linies[y], key=lambda w: w[0])
        if ls[0][0] < 100 and CODI.match(ls[0][4]):
            c = net(ls[0][4])
            bens[c] = {'codi': c, 'nom': '', 'tipus': TIPUS[CODI.match(ls[0][4]).group(1)], 'categoria': None, 'nivell': None}
            ultim = c; ls = ls[1:]
        if not ultim or not ls: continue
        b = bens[ultim]
        # la resta de la fila (de vegades a la línia següent): nom, categoria i nivell, per columnes
        nom = ' '.join(w[4] for w in ls if 100 <= w[0] < 340)
        cat = ' '.join(w[4] for w in ls if 340 <= w[0] < 440)
        niv = ' '.join(w[4] for w in ls if w[0] >= 440)
        if nom and not b['nom']: b['nom'] = nom
        if cat and not b['categoria']: b['categoria'] = cat
        if niv.startswith('Nivell') and not b['nivell']: b['nivell'] = niv
for b in bens.values():
    if b['nivell']: b['nivell'] = re.sub(r'(\d\.)\s*', r'\1 ', b['nivell']).strip()

# ------------------------------------------------------------------ les fitxes: pàgina i quart
for i in range(18, len(doc)):
    t = doc[i].get_text()
    m = re.search(r'\n([^\n]+)\n((?:00\.)?[A-Z]{3}\.[0-9A-Z.]*?(?:EA|CA|BARP|BSE|BN|BAMP)\.*)\s*\n', t)
    if not m: continue
    c = net(m.group(2))
    if c not in bens: bens[c] = {'codi': c, 'nom': m.group(1).strip(), 'tipus': TIPUS[CODI.match(m.group(2)).group(1)], 'categoria': None, 'nivell': None}
    b = bens[c]
    b.setdefault('pagina', i + 1)
    if not b['nom']: b['nom'] = m.group(1).strip()
    q = re.search(r'\nQuart\n([^\n]+)\n', t)
    if q and not b.get('quart'): b['quart'] = q.group(1).strip()

# ------------------------------------------------------------------ la posició i la unitat d'actuació
# Les coordenades de les fitxes («x = 533342 ; y = 26394») són en Lambert III Sud francès (NTF París, EPSG:27563).
from shapely.geometry import shape, Point
from pyproj import Transformer
LAMBERT = Transformer.from_crs('EPSG:27563', 'EPSG:4326', always_xy=True)
rec = json.load(open(os.path.join(ARREL, 'data', 'massana', 'recintes.geojson')))['features']
pols = [(f['properties']['fitxa'], shape(f['geometry'])) for f in rec if not f['properties'].get('dubtosa')]
for b in bens.values():
    if not b.get('pagina'): continue
    ws = doc[b['pagina'] - 1].get_text('words')
    def valor(eix):
        e = [w for w in ws if w[4] == eix and 150 < w[0] < 175]
        for w in e:
            n = [v for v in ws if abs(v[1] - w[1]) < 4 and 175 < v[0] < 230 and re.match(r'^\d{4,6}$', v[4])]
            if n: return n[0][4]
        return None
    x, y = valor('x'), valor('y')
    if not (x and y): continue
    lon, lat = LAMBERT.transform(int(x), int(y))
    if not (1.40 < lon < 1.60 and 42.50 < lat < 42.65): continue
    b['lon'], b['lat'] = round(lon, 6), round(lat, 6)
    pt = Point(lon, lat)
    b['ua'] = sorted({n for n, P in pols if P.buffer(0.00008).contains(pt)}) or None   # ~6 m de marge

json.dump({'_nota': "Catàleg comunal de béns protegits de la 2a revisió del POUP de la Massana (document 10, aprovació provisional). "
           "Generat per scripts/massana/cataleg.py. «lon/lat»: coordenades de la fitxa; «ua»: unitat d'actuació dibuixada que el conté.",
           'bens': sorted(bens.values(), key=lambda b: b['codi'])}, open(SORTIDA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
from collections import Counter
print(len(bens), 'béns ·', dict(Counter(b['tipus'].split(' ')[0] for b in bens.values())), '·',
      sum(1 for b in bens.values() if b.get('pagina')), 'amb fitxa ·', sum(1 for b in bens.values() if b.get('lon')), 'situats ·',
      sum(1 for b in bens.values() if b.get('ua')), 'dins una unitat')
