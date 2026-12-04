# -*- coding: utf-8 -*-
"""Redibuixa al plànol les unitats que una modificació canvia, a partir del PDF del BOPA.

Quan una modificació mou el límit d'unitats però no arriba cap DWG ni GeoJSON nou, els
plànols d'ordenació del BOPA (volum VIII) porten el dibuix en vectorial. Aquest guió:

  1. agafa la pàgina del plànol i en dibuixa només els límits d'unitat (traç vermell);
  2. omple cada unitat a partir del seu nom escrit al plànol i en treu el contorn, partint
     la línia de límit pel mig entre les dues unitats que separa;
  3. el situa al mapa fent coincidir les unitats del voltant que NO canvien amb la
     geometria que ja hi ha (ajust afí per mínims quadrats, amb el residu de cada una);
  4. escriu els recintes nous a data/ i deixa els vells amb estat = retirat.

    python scripts/recintes-de-pdf.py BOPA.pdf --pagina 21 \\
        --unitats "Baronia 1,Rigoder 3,Rigoder 7" --mod M05 --bopa 111

Diu, per a cada unitat, la superfície que en surt contra la de la fitxa: si no quadra a un
1–2 %, no ho donis per bo. Fes-ho primer amb --prova (no escriu res) i mira la imatge
que deixa a sortida/recintes-de-pdf.png.

Cal  pip install pymupdf opencv-python-headless numpy pyproj
"""
import argparse, collections, csv, importlib.util, io, json, math, os, re, sys
import numpy as np, cv2, pymupdf
from pyproj import Transformer

ARREL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
D = lambda *p: os.path.join(ARREL, 'data', *p)
spec = importlib.util.spec_from_file_location('pn', os.path.join(ARREL, 'scripts', 'planol-nou.py'))
pn = importlib.util.module_from_spec(spec); spec.loader.exec_module(pn)

ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
ap.add_argument('pdf'); ap.add_argument('--pagina', type=int, required=True, help='pàgina del PDF (des d\'1)')
ap.add_argument('--unitats', required=True, help='noms tal com surten al plànol, separats per comes')
ap.add_argument('--mod', required=True); ap.add_argument('--bopa', default='')
ap.add_argument('--color', default='1,0,0', help='color del límit d\'unitat al PDF (r,g,b de 0 a 1)')
ap.add_argument('--resolucio', type=int, default=20, help='píxels per punt del PDF')
ap.add_argument('--prova', action='store_true', help='no escriguis res a data/')
a = ap.parse_args()
canvien = [x.strip() for x in a.unitats.split(',') if x.strip()]
COLOR = tuple(round(float(x), 2) for x in a.color.split(','))
K = a.resolucio

# ------------------------------------------------------------------ 1-2. dibuix i zones
pg = pymupdf.open(a.pdf)[a.pagina - 1]
W, H = int(pg.rect.width * K), int(pg.rect.height * K)
mask = np.zeros((H, W), np.uint8)
rr = lambda t: tuple(round(v, 2) for v in (t or ()))
marc = None
for x in pg.get_drawings():
    r = x['rect']
    if x['type'] == 's' and len(x['items']) == 1 and x['items'][0][0] == 're' and r.width * r.height > 100000:
        if marc is None or r.width * r.height < marc.width * marc.height: marc = r
    if rr(x.get('fill') if x['type'] != 's' else x.get('color')) != COLOR: continue
    its = x['items']
    if not its or not all(i[0] == 'l' for i in its): continue
    pts = np.round(np.array([(i[1].x, i[1].y) for i in its] + [(its[-1][2].x, its[-1][2].y)]) * K).astype(np.int32)
    if x['type'] == 's': cv2.polylines(mask, [pts], False, 255, max(1, int((x.get('width') or 0) * K)))
    else: cv2.fillPoly(mask, [pts], 255)
if marc:   # el marc del full tanca les unitats que hi arriben
    cv2.rectangle(mask, (int(marc.x0 * K), int(marc.y0 * K)), (int(marc.x1 * K), int(marc.y1 * K)), 255, 3)
mask = cv2.dilate(mask, np.ones((3, 3), np.uint8))
n, lab = cv2.connectedComponents((mask == 0).astype(np.uint8), connectivity=4)
mida = np.bincount(lab.ravel())
# la línia es reparteix entre les zones que separa: cada píxel, a la zona més propera
src = (lab == 0).astype(np.uint8)
_, idx = cv2.distanceTransformWithLabels(src, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
lut = np.zeros(idx.max() + 1, np.int32); zeros = np.where(src.ravel() == 0)[0]
lut[1:len(zeros) + 1] = lab.ravel()[zeros]
zona = lut[idx]

# els noms de les unitats escrits al plànol
def taula_encamp(t):
    """una taula d'Encamp (norma/encamp/taules/<t>.json) com a llista de files amb totes les columnes, igual que el CSV
    que abans es baixava del full de càlcul"""
    j = json.load(open(os.path.join(ARREL, 'norma', 'encamp', 'taules', t + '.json'), encoding='utf-8'))
    return [{c: f.get(c, '') for c in j['columnes']} for f in j['files']]


unitats = taula_encamp('unitats')      # abans es llegien del full de càlcul
fitxes = taula_encamp('fitxes')
per_nom = {pn.nrm(u['nom_oficial']): u['id_ua'] for u in unitats}
sup_fitxa = {}
for f in fitxes:
    if f['vigent'] == 'SÍ' and f['superficie_m2'] and f['volum'] != 'VII':
        sup_fitxa[f['id_ua']] = float(f['superficie_m2'].replace('.', '').replace(',', '.'))
linies = collections.defaultdict(list)
for w in pg.get_text('words'): linies[(w[5], w[6])].append(w)
zones = collections.defaultdict(set)      # id_ua -> zones (una unitat pot tenir peces)
for l in linies.values():
    t = ' '.join(w[4] for w in l)
    u = per_nom.get(pn.nrm(t))
    if not u: continue
    sx = int((min(w[0] for w in l) + max(w[2] for w in l)) / 2 * K)
    sy = int((min(w[1] for w in l) + max(w[3] for w in l)) / 2 * K)
    d = 4 * K
    fin = lab[max(0, sy - d):sy + d, max(0, sx - d):sx + d]; ys, xs = np.where(fin > 0)
    if not len(xs): continue
    c = fin[ys[np.argmin((xs - d) ** 2 + (ys - d) ** 2)], xs[np.argmin((xs - d) ** 2 + (ys - d) ** 2)]]
    if mida[c] < .3 * W * H: zones[u].add(c)

def contorn(c):
    reg = (zona == c).astype(np.uint8)
    cs, _ = cv2.findContours(reg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    return max(cs, key=cv2.contourArea)[:, 0, :].astype(float) / K

def area(p): return pn.area([tuple(q) for q in p])
def cent(p):
    x, y = p[:, 0], p[:, 1]; s = x * np.roll(y, -1) - np.roll(x, -1) * y; A = s.sum() / 2
    return np.array([((x + np.roll(x, -1)) * s).sum() / (6 * A), ((y + np.roll(y, -1)) * s).sum() / (6 * A)])

# ------------------------------------------------------------------ 3. al mapa
recs = list(csv.DictReader(open(D('recintes.csv'), encoding='utf-8-sig')))
viu = {r['id_recinte']: r for r in recs if r['estat'] not in ('retirat', 'duplicat')}
gj = json.load(open(D('recintes.geojson'), encoding='utf-8'))
a_lam = Transformer.from_crs(pn.WGS84, pn.CADASTRE, always_xy=True)
ref = collections.defaultdict(list)
for f in gj['features']:
    r = viu.get(f['properties']['id_recinte'])
    if not r or ';' in r['id_ua'] or not r['id_ua']: continue
    ref[r['id_ua']].append(np.array([a_lam.transform(*c[:2]) for c in f['geometry']['coordinates'][0]]))
ids_canvien = [per_nom.get(pn.nrm(x)) for x in canvien]
if None in ids_canvien: sys.exit(f'No trobo al full: {[x for x, i in zip(canvien, ids_canvien) if not i]}')
# Només les veïnes: el plànol general no és prou uniforme per encaixar tota la vall d'una peça.
# Es fan servir les zones a menys de 4 vegades la mida de les unitats que canvien.
def centre_zona(c):
    ys, xs = np.where(lab == c); return np.array([xs.mean(), ys.mean()]) / K
nostres = [c for u in ids_canvien for c in zones.get(u, ())]
if not nostres: sys.exit('No trobo al plànol cap de les unitats que canvien.')
cn = np.mean([centre_zona(c) for c in nostres], axis=0)
radi = 4 * math.sqrt(sum(mida[c] for c in nostres)) / K
cands = []
for u, cs in zones.items():
    if u in ids_canvien or u not in ref: continue
    for c in cs:
        if np.linalg.norm(centre_zona(c) - cn) > radi: continue
        p = contorn(c); best = max(ref[u], key=area)
        cands.append((u, p, best, area(best) / max(area(p), 1e-9)))
esc = np.median([x[3] for x in cands]) if cands else None
parells = [(u, p, b) for u, p, b, k in cands if abs(k / esc - 1) < .08]
if len(parells) < 3: sys.exit(f'Només hi ha {len(parells)} unitats veïnes per situar el plànol: en calen 3 o més.')
A = np.array([[*cent(p), 1] for _, p, _ in parells]); B = np.array([cent(b) for _, _, b in parells])
M = np.linalg.lstsq(A, B, rcond=None)[0]
# fora les que no lliguen (un nom mal aparellat, una unitat redibuixada pel seu compte…)
for _ in range(3):
    e = np.linalg.norm(A @ M - B, axis=1); bo = e <= max(5.0, 3 * np.median(e))
    if bo.all() or bo.sum() < 3: break
    for (u, *_), x in zip(parells, e):
        if x > max(5.0, 3 * np.median(e)): print(f'  (descarto {u}: residu {x:.0f} m)')
    parells = [x for x, b in zip(parells, bo) if b]; A, B = A[bo], B[bo]
    M = np.linalg.lstsq(A, B, rcond=None)[0]
print(f'Encaix amb {len(parells)} unitats veïnes que no canvien:')
for (u, *_), e in zip(parells, np.linalg.norm(A @ M - B, axis=1)): print(f'  {u:22s} residu {e:5.1f} m')
al_mapa = lambda p: np.c_[p, np.ones(len(p))] @ M

nous, ok = {}, True
print('\nUnitats redibuixades:')
for u in ids_canvien:
    if not zones.get(u): print(f'  {u}: no l\'he trobada al plànol'); ok = False; continue
    peces = [al_mapa(contorn(c)) for c in zones[u]]
    s = sum(area(p) for p in peces); f = sup_fitxa.get(u)
    dif = f'{(s / f - 1) * 100:+.2f} % contra la fitxa ({f:,.0f} m²)'.replace(',', '.') if f else 'sense superfície a la fitxa'
    print(f'  {u:22s} {s:10,.0f} m²  {dif}'.replace(',', '.'))
    if f and abs(s / f - 1) > .02: ok = False
    nous[u] = peces

# imatge per revisar: gris el que hi ha, negre el que es retira, colors el nou
tot = np.vstack([p for v in nous.values() for p in v]); x0, y0 = tot.min(0) - 200; x1, y1 = tot.max(0) + 200
S = 1600 / (x1 - x0); im = np.full((int((y1 - y0) * S), 1600, 3), 255, np.uint8)
px = lambda p: np.round(np.c_[(p[:, 0] - x0) * S, (y1 - p[:, 1]) * S]).astype(np.int32)
for u, ps in ref.items():
    for p in ps: cv2.polylines(im, [px(p)], True, (0, 0, 0) if u in ids_canvien else (190, 190, 190), 1)
for i, (u, ps) in enumerate(nous.items()):
    col = [(230, 120, 0), (180, 0, 180), (0, 150, 0), (0, 0, 220)][i % 4]
    for p in ps:
        cv2.polylines(im, [px(p)], True, col, 2)
        cv2.putText(im, u, tuple(px(p).mean(0).astype(int)), cv2.FONT_HERSHEY_SIMPLEX, .7, col, 2)
os.makedirs(os.path.join(ARREL, 'sortida'), exist_ok=True)
cv2.imwrite(os.path.join(ARREL, 'sortida', 'recintes-de-pdf.png'), im)
print('\nImatge per revisar: sortida/recintes-de-pdf.png')
if a.prova: sys.exit(0)
if not ok: sys.exit('No escric res: alguna superfície no quadra a un 2 %. Revisa-ho o fes-ho amb --prova.')

# ------------------------------------------------------------------ 4. data/
a_wgs = Transformer.from_crs(pn.CADASTRE, pn.WGS84, always_xy=True)
a_web = Transformer.from_crs(pn.CADASTRE, pn.WEB, always_xy=True)
geo = json.load(open(D('geometria.json')))
ox, oy = geo['o']
seg = max(int(r['id_recinte'][1:]) for r in recs) + 1
cols = list(recs[0].keys())
for r in recs:
    if r['estat'] not in ('retirat', 'duplicat') and r['id_ua'] in ids_canvien:
        r.update(estat='retirat', canvi='DESAPAREGUT', nota=f'redibuixat per la {a.mod}')
for u, peces in nous.items():
    for p in peces:
        pts = [tuple(q) for q in p]
        idr = f'R{seg:04d}'; seg += 1
        c = pn.centre(pts)
        recs.append({**{k: '' for k in cols}, 'id_recinte': idr, 'id_ua': u, 'superficie_dwg': round(area(p), 1),
                     'assignat_per': 'plànol', 'estat': 'vigent',
                     'vist_a': f'BOPA {a.bopa} ({a.mod}) pàg. {a.pagina}'.replace('BOPA  ', 'BOPA '),
                     'nota': f'vectoritzat del plànol d\'ordenació del BOPA ({a.mod})',
                     'centre_x': round(c[0], 2), 'centre_y': round(c[1], 2), 'canvi': 'NOU'})
        web = [a_web.transform(x, y) for x, y in pts]
        geo['r'][idr] = pn.comprimeix(web, ox, oy)
        an = [list(a_wgs.transform(x, y)) for x, y in pts]; an.append(an[0])
        gj['features'].append({'type': 'Feature', 'id': idr, 'properties': {
            'id_recinte': idr, 'capa_dwg': '', 'classificacio': '', 'superficie_dwg': round(area(p), 1),
            'nom_dwg': '', 'id_ua': u}, 'geometry': {'type': 'Polygon', 'coordinates': [an]}})
with open(D('recintes.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=cols, lineterminator='\n'); w.writeheader(); w.writerows(recs)
json.dump(geo, open(D('geometria.json'), 'w'), separators=(',', ':'))
json.dump(gj, open(D('recintes.geojson'), 'w', encoding='utf-8'), ensure_ascii=False)
print('Escrit a data/: recintes.csv, geometria.json i recintes.geojson.')
