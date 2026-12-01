# -*- coding: utf-8 -*-
"""Canillo: el parcel·lari del plànol O.7 del POUPC («Cadastre en la data de suspensió de llicències
del 13/09/2020», M05 pàgina 714), com a capa de parcel·les amb el seu codi.

El Comú de Canillo no publica el cadastre en un visor obert. El plànol O.7 el porta sencer en
vectorial, amb el codi de cada parcel·la escrit a dins: amb la georeferència de
data/canillo/georef.json, les línies es tallen entre elles, se'n fan polígons i cada polígon pren
el codi que hi ha escrit.

    python scripts/canillo/cadastre.py M05.pdf data/canillo/cadastre/

Escriu parcelles.geojson i codis.geojson (un punt per parcel·la, per a les etiquetes).
Cal  pip install pymupdf numpy pyproj shapely
"""
import json, os, re, sys
import numpy as np, pymupdf
from pyproj import Transformer
from shapely.geometry import LineString, Point, mapping

PDF, DIR = sys.argv[1], sys.argv[2]
os.makedirs(DIR, exist_ok=True)
G = json.load(open('data/canillo/georef.json'))
M, t = np.array(G['o7']['M']), np.array(G['o7']['t'])
A = lambda P: np.asarray(P) @ M.T + t
p = pymupdf.open(PDF)[713]
linies = []
for x in p.get_drawings():
    if x['type'] != 's' or tuple(round(v, 2) for v in (x.get('color') or ())) != (0.5, 0.5, 0.5): continue
    for it in x['items']:
        if it[0] == 'l': pts = [it[1], it[2]]
        elif it[0] == 'c': pts = [it[1], it[2], it[3], it[4]]
        else: continue
        W = A([(q.x, q.y) for q in pts])
        if np.linalg.norm(W[-1] - W[0]) > 0.01: linies.append(LineString(W))
print('línies', len(linies))
# Les línies del plànol no sempre es toquen als vèrtexs: en lloc de tallar-les, cada parcel·la s'omple
# en una imatge local (0,25 m per píxel) des del seu codi, com els recintes de les unitats.
import cv2
S = np.vstack([np.c_[np.asarray(l.coords)[:-1], np.asarray(l.coords)[1:]] for l in linies]); mig = (S[:, :2] + S[:, 2:]) / 2
PX = 0.25
def regio(c):
    for m in (60, 160, 450, 1200):
        x0, y0 = c[0] - m, c[1] - m; n = int(2 * m / PX)
        k = (mig[:, 0] > x0 - 30) & (mig[:, 0] < x0 + 2 * m + 30) & (mig[:, 1] > y0 - 30) & (mig[:, 1] < y0 + 2 * m + 30)
        im = np.zeros((n + 2, n + 2), np.uint8)
        P = ((S[k] - [x0, y0, x0, y0]) / PX).astype(np.int32)
        for a, b, c2, e in P: cv2.line(im, (a, n - b), (c2, n - e), 255, 2)
        im = cv2.morphologyEx(im, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        sx, sy = int((c[0] - x0) / PX), n - int((c[1] - y0) / PX)
        if im[sy, sx]:
            ys, xs = np.nonzero(im[sy - 8:sy + 9, sx - 8:sx + 9] == 0)
            if not len(ys): return None
            sy, sx = sy - 8 + ys[0], sx - 8 + xs[0]
        msk = np.zeros((n + 4, n + 4), np.uint8)
        cv2.floodFill(im.copy(), msk, (sx, sy), 128, flags=4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY)
        reg = msk[1:-1, 1:-1]
        if reg[0, :].any() or reg[-1, :].any() or reg[:, 0].any() or reg[:, -1].any(): continue
        reg = cv2.dilate(reg, np.ones((3, 3), np.uint8))
        cs, _ = cv2.findContours(reg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cn = max(cs, key=cv2.contourArea)
        cn = cv2.approxPolyDP(cn, 1.0, True).reshape(-1, 2)
        if len(cn) < 3: return None
        return Polygon(np.c_[cn[:, 0] * PX + x0, (n - cn[:, 1]) * PX + y0])
    return None
from shapely.geometry import Polygon
codis = []
for w in p.get_text('words'):
    if re.match(r'^1[PVHQL]\d{5}$', w[4]):
        codis.append((w[4], A([((w[0] + w[2]) / 2, (w[1] + w[3]) / 2)])[0]))
print('codis', len(codis))
fets = {}
for c, pt in codis:
    if c in fets: continue
    g = regio(pt)
    if g is not None and g.is_valid and g.area > 2: fets[c] = g
print('parcel·les', len(fets))
to4326 = Transformer.from_crs('EPSG:3857', 'EPSG:4326', always_xy=True)
def a_graus(g):
    m = mapping(g)
    def conv(c): return [list(map(lambda v: round(v, 7), to4326.transform(x, y))) for x, y in c]
    return {'type': 'Polygon', 'coordinates': [conv(r) for r in m['coordinates']]}
TIPUS = {'P': 'parcel·la', 'V': 'vial', 'H': 'hidrografia', 'Q': 'comunal', 'L': 'altres'}
FONT = "POUPC, plànol O.7: cadastre a la data de suspensió de llicències (13/09/2020)"
feats, pts = [], []
for c, g in fets.items():
    lat = to4326.transform(*g.centroid.coords[0])[1]
    sup = g.area * np.cos(np.radians(lat)) ** 2
    pr = {'nom': c, 'codi': c, 'superfície': f"{sup:,.0f} m² (mesurada al plànol)".replace(',', '.'), 'tipus': TIPUS.get(c[1], c[1])}
    feats.append({'type': 'Feature', 'properties': pr, 'geometry': a_graus(g)})
    q = g.representative_point(); pts.append({'type': 'Feature', 'properties': {'nom': c},
        'geometry': {'type': 'Point', 'coordinates': [round(v, 7) for v in to4326.transform(q.x, q.y)]}})
json.dump({'type': 'FeatureCollection', 'name': 'parcelles', 'font': FONT, 'features': feats}, open(os.path.join(DIR, 'parcelles.geojson'), 'w'), ensure_ascii=False)
json.dump({'type': 'FeatureCollection', 'name': 'codis', 'font': FONT, 'features': pts}, open(os.path.join(DIR, 'codis.geojson'), 'w'), ensure_ascii=False)
print(f'{len(feats)} parcel·les amb codi (de {len(codis)} codis escrits)')
