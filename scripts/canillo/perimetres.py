# -*- coding: utf-8 -*-
"""Canillo: el perímetre de cada unitat d'actuació a partir dels plànols d'ordenació del POUPC (M05).

Els plànols O.3a–i (sòl urbanitzable) i O.4a–j (sòl urbà) són vectorials i porten els límits
d'unitat dibuixats en colors propis i el nom de cada unitat escrit a dins. Amb la georeferència de
data/canillo/georef.json (full → O.7 → món), per a cada etiqueta d'unitat:

  1. es dibuixen en una imatge local (0,5 m per píxel) tots els límits d'unitat i de sòl urbà dels
     fulls que hi passen;
  2. s'omple la zona tancada que conté l'etiqueta i se'n treu el contorn;
  3. es compara la superfície amb la de la fitxa.

    python scripts/canillo/perimetres.py M05.pdf norma/canillo/fitxes.json data/canillo/recintes.geojson [--prova NOM...]

Cal  pip install pymupdf opencv-python-headless numpy pyproj shapely
"""
import json, re, sys, math, unicodedata, collections
import numpy as np, cv2, pymupdf
from pyproj import Transformer

PDF, FITXES, SORTIDA = sys.argv[1:4]
PROVA = sys.argv[sys.argv.index('--prova') + 1:] if '--prova' in sys.argv else None
FULLS = list(range(683, 692)) + list(range(693, 703))
# vermell: límit del sòl urbà · granat: UA SUNC · taronja: PA · verd: UA SUBLE · blau: parròquia.
# Són línies discontínues: cada traç és un polígon petit, i els forats es tanquen a la imatge.
LIMITS = {(1.0, 0.0, 0.0), (0.59, 0.2, 0.0), (1.0, 0.55, 0.0), (0.0, 0.75, 0.0), (0.0, 0.0, 1.0)}
if '--colors' in sys.argv:
    LIMITS = {tuple(float(v) for v in c.split(',')) for c in sys.argv[sys.argv.index('--colors') + 1].split(';')}
PX = 0.5                                 # metres per píxel
DIL = int(sys.argv[sys.argv.index("--dil") + 1]) if "--dil" in sys.argv else 6
TANCA = int(sys.argv[sys.argv.index('--tanca') + 1]) if '--tanca' in sys.argv else 9   # píxels: el forat més gran entre traços

doc = pymupdf.open(PDF)
G = json.load(open('data/canillo/georef.json'))
Mo, to = np.array(G['o7']['M']), np.array(G['o7']['t'])
def a_mon(pg):
    f = G['fulls'][str(pg)]; Mf, tf = np.array(f['M']), np.array(f['t'])
    return lambda P: (np.asarray(P) @ Mf.T + tf) @ Mo.T + to

# 1. tots els segments de límit, en coordenades del món
segs = []
for pg in FULLS + [692]:
    T = a_mon(pg)
    for x in doc[pg - 1].get_drawings():
        col = tuple(round(v, 2) for v in (x.get('color') or ()))
        fil = tuple(round(v, 2) for v in (x.get('fill') or ()))
        if col not in LIMITS and fil not in LIMITS: continue
        for it in x['items']:
            if it[0] == 'l': pts = [it[1], it[2]]
            elif it[0] == 'c': pts = [it[1], it[2], it[3], it[4]]
            elif it[0] == 're': r = it[1]; pts = [r.tl, r.tr, r.br, r.bl, r.tl]
            elif it[0] == 'qu': q = it[1]; pts = [q.ul, q.ur, q.lr, q.ll, q.ul]
            else: continue
            W = T([(p.x, p.y) for p in pts])
            for a, b in zip(W[:-1], W[1:]): segs.append((*a, *b))
S = np.array(segs); print('segments de límit', len(S))
mig = (S[:, :2] + S[:, 2:]) / 2

# 2. les etiquetes d'unitat
fitxes = json.load(open(FITXES)); per_nom = {f['nom']: f for f in fitxes}
# els nuclis de sòl urbà consolidat s'etiqueten amb el nom del poble
NUCLIS = {'SOLDEU': 'SUC S-SOLDEU', 'TARTER': 'SUC T-TARTER', 'EL TARTER': 'SUC T-TARTER', 'RANSOL': 'SUC R-RANSOL',
          "L'ALDOSA": 'SUC A-ALDOSA', 'MERITXELL': 'SUC M-MERITXELL', 'PRATS': 'SUC P-PRATS', 'RIBAGROSSA': 'SUC F1.1-Ribagrossa',
          "BORDES D'ENVALIRA": "SUC LES BORDES D'ENVALIRA"}
# fitxes de SUC que agrupen diverses unitats («F3.1 a F3.7»): cada etiqueta F3.n n'és una part
GRUPS = {}
for f in fitxes:
    m = re.match(r'^SUC ([A-Z])(\d+)\.(\d+) a [A-Z]\d+\.(\d+)$', f['nom'])
    if m:
        for k in range(int(m.group(3)), int(m.group(4)) + 1): GRUPS[f'{m.group(1)}{m.group(2)}.{k}'] = f['nom']
def suc(codi):
    """«C1.1» → «SUC C1.1-CANILLO»: el nom de la fitxa pot portar el del nucli darrere"""
    if 'SUC ' + codi in per_nom: return 'SUC ' + codi
    return next((n for n in per_nom if n.startswith('SUC ' + codi + '-') or n.startswith('SUC ' + codi + ' ')), None)
CLAUS_ZONA = {'1', '2', '3', '4', '5', '5.1', '5.2', '6', '6.1', '6.2', '7', '7.1', '7.2', '8', '9', '10', '11'}
def norm(t, color):
    t = t.replace('–', '-').replace('’', "'").strip()
    m = re.match(r'^(?:UA\s*)?SU[Bb][Ll][Ee]c?\s*(.+)$', t)
    if m: return 'SUBLE ' + m.group(1).replace(' ', '')
    m = re.match(r'^(?:UA\s*)?SUNC\s*(.+)$', t)
    if m: return 'SUNC ' + m.group(1).replace(' ', '')
    m = re.match(r'^PA\s*-?\s*(.+)$', t)
    if m: return 'PA-' + m.group(1).replace(' ', '')
    m = re.match(r'^(?:UA\s*)?SUC\s*-?\s*([A-Z]\d+(?:\.\d+)?)([a-z]?)$', t)        # «UA SUC-C1.1», «SUC F12.1a»
    if m and suc(m.group(1)): return suc(m.group(1)) + (m.group(2) and '|' + m.group(2))
    m = re.match(r'^(?:UA\s*)?SUC\s*(.+)$', t)
    if m: return 'SUC ' + m.group(1).strip()
    if t.upper() in NUCLIS: return NUCLIS[t.upper()]
    m = re.match(r'^([A-Z]\d+(?:\.\d+)?)([a-z]?)$', t)             # «F12.1», «R7», «F2a»: unitats de SUC
    if m:
        if suc(m.group(1)): return suc(m.group(1)) + (m.group(2) and '|' + m.group(2))
        if m.group(1) in GRUPS: return GRUPS[m.group(1)] + '|' + m.group(1)
    # només el número («66», «72.1a», «63.1b»): gris fosc als PA, negre a les SUBLE; mai una clau de zona
    m = re.match(r'^(\d+(?:\.\d+)?)([a-z]?)$', t)
    if m and m.group(1) not in CLAUS_ZONA:
        pa, sb = 'PA-' + m.group(1), 'SUBLE ' + m.group(1)
        if color == 0x333333 and pa in per_nom: return pa + m.group(2)
        if color in (0x000000, 0x231f20) and sb in per_nom: return sb + m.group(2)
    return None
etiq = collections.defaultdict(list)
# primer els fulls a 1:2.000 (O.4), després els d'1:5.000 (O.3) i el general (O.4, pàgina 692)
for pg in list(range(693, 703)) + list(range(683, 692)) + [692]:
    T = a_mon(pg)
    for b in doc[pg - 1].get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ' '.join(s['text'] for s in l['spans']).strip(); n = norm(t, l['spans'][0]['color'])
            if not n or l['spans'][0]['size'] < 0.3: continue
            x0, y0, x1, y1 = l['bbox']
            etiq[n].append((pg, T([((x0 + x1) / 2, (y0 + y1) / 2)])[0]))
print('etiquetes', len(etiq))

# 3. ompliment des de cada etiqueta
to4326 = Transformer.from_crs('EPSG:3857', 'EPSG:4326', always_xy=True)
def regio(c, mida=900):
    for m in (mida, mida * 2.5, mida * 6):
        x0, y0 = c[0] - m, c[1] - m; n = int(2 * m / PX)
        k = (mig[:, 0] > x0 - 50) & (mig[:, 0] < x0 + 2 * m + 50) & (mig[:, 1] > y0 - 50) & (mig[:, 1] < y0 + 2 * m + 50)
        im = np.zeros((n + 2, n + 2), np.uint8)
        P = ((S[k] - [x0, y0, x0, y0]) / PX).astype(np.int32)
        for a, b, c2, e in P: cv2.line(im, (a, n - b), (c2, n - e), 255, 3)
        im = cv2.morphologyEx(im, cv2.MORPH_CLOSE, np.ones((TANCA, TANCA), np.uint8))
        sx, sy = int((c[0] - x0) / PX), n - int((c[1] - y0) / PX)
        if im[sy, sx]:
            ys, xs = np.nonzero(im[sy - 6:sy + 7, sx - 6:sx + 7] == 0)
            if not len(ys): return None, 'etiqueta sobre un límit'
            sy, sx = sy - 6 + ys[0], sx - 6 + xs[0]
        msk = np.zeros((n + 4, n + 4), np.uint8)
        cv2.floodFill(im.copy(), msk, (sx, sy), 128, flags=4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY)
        reg = msk[1:-1, 1:-1]
        if reg[0, :].any() or reg[-1, :].any() or reg[:, 0].any() or reg[:, -1].any(): continue   # no tanca: més gran
        reg = cv2.dilate(reg, np.ones((DIL, DIL), np.uint8))                                          # recupera el gruix de la línia
        cs, _ = cv2.findContours(reg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cnt = max(cs, key=cv2.contourArea).reshape(-1, 2)
        W = np.c_[cnt[:, 0] * PX + x0, (n - cnt[:, 1]) * PX + y0]
        return W, None
    return None, 'no tanca'

def area_real(W):  # superfície en m² sobre el terreny (Web Mercator exagera per 1/cos²(lat))
    lat = math.radians(to4326.transform(*W.mean(0))[1])
    x, y = W[:, 0], W[:, 1]
    return abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))) / 2 * math.cos(lat) ** 2

def clau_fitxa(n):          # «SUBLE 4.2a» → «SUBLE 4.2», «PA-22a» → «PA-22»
    if '|' in n: return n.split('|')          # una unitat d'una fitxa de grup («SUC F3.1 a F3.7|F3.4»)
    if n in per_nom: return n, None
    m = re.match(r'^(.*?\d)([a-z])$', n)
    if m and m.group(1) in per_nom: return m.group(1), m.group(2)
    return None, None

feats, informe = [], []
from shapely.geometry import Polygon as Pol, Point as Pt
noms = PROVA or sorted(etiq)
for n in noms:
    if n not in etiq: informe.append((n, 'sense etiqueta')); continue
    nf, sub = clau_fitxa(n)
    if nf not in per_nom: informe.append((n, 'no és cap fitxa')); continue      # «PA-TRIMONI», «SUC -R»…
    total = (per_nom.get(nf) or {}).get('superficie_m2')
    # Una unitat pot ser feta de diverses peces separades, cadascuna amb la seva etiqueta: s'omple des de
    # totes les etiquetes i es guarda cada regió diferent. Una etiqueta que cau dins d'una regió ja feta no
    # en fa cap de nova; els fulls a més escala van primer.
    peces, errs = [], []
    for pg, c in etiq[n]:
        if any(q.buffer(3).contains(Pt(*c)) for q, _ in peces): continue
        W, err = regio(c)
        if W is None: errs.append(err); continue
        if total and area_real(W) > 2.5 * total: errs.append('surt del límit (massa gran)'); continue
        q = Pol(W).buffer(0)
        if any(q.intersection(r).area > 0.5 * min(q.area, r.area) for r, _ in peces): continue
        peces.append((q, pg))
    if not peces: informe.append((n, errs[0] if errs else 'no tanca')); continue
    sup = (per_nom.get(nf) or {}).get('superficie_m2')
    if sub and nf: sup = next((s['superficie_m2'] for s in per_nom[nf].get('subunitats', []) if s['id'] == sub), sup)
    atot = 0
    for q, pg in peces:
        W = np.asarray(q.exterior.coords)[:-1] if q.geom_type == 'Polygon' else np.asarray(max(q.geoms, key=lambda g: g.area).exterior.coords)[:-1]
        eps = 0.6 / PX
        W2 = cv2.approxPolyDP(((W - W.min(0)) / PX).astype(np.float32).reshape(-1, 1, 2), eps, True).reshape(-1, 2) * PX + W.min(0)
        a = area_real(W2); atot += a
        ll = [list(to4326.transform(x, y)) for x, y in W2]; ll.append(ll[0])
        feats.append({'type': 'Feature', 'properties': {'etiqueta': n, 'fitxa': nf, 'subunitat': sub, 'full': pg, 'peces': len(peces),
                      'superficie_dibuix': round(a, 1), 'superficie_fitxa': sup, 'diferencia_pct': None},
                      'geometry': {'type': 'Polygon', 'coordinates': [ll]}})
    dif = (atot / sup - 1) * 100 if sup else None
    for f in feats[-len(peces):]: f['properties']['diferencia_pct'] = round(dif, 2) if dif is not None else None
    informe.append((n, f'{len(peces)} peça(es) · {atot:,.0f} m² · fitxa {sup or 0:,.0f} m²' + (f' · {dif:+.1f} %' if dif is not None else '')))
# Dues peces que es trepitgen (una etiqueta que ha omplert la peça del costat, com el 7a dins del 7b): es
# queda la que quadra millor amb la seva superfície i l'altra es treu.
from shapely.geometry import shape
G = [shape(f['geometry']) for f in feats]
err_ = lambda f: abs(f['properties']['diferencia_pct']) if f['properties']['diferencia_pct'] is not None else 50
treure = set()
for i in range(len(feats)):
    for j in range(i + 1, len(feats)):
        if i in treure or j in treure or not G[i].intersects(G[j]): continue
        if G[i].intersection(G[j]).area > 0.6 * G[i].union(G[j]).area:          # gairebé la mateixa zona (una dins de l'altra és normal: un PA dins d'un nucli)
            treure.add(i if err_(feats[i]) > err_(feats[j]) else j)
if treure:
    print('peces tretes perquè en trepitgen una altra:', ', '.join(feats[k]['properties']['etiqueta'] for k in sorted(treure)))
    feats = [f for k, f in enumerate(feats) if k not in treure]
for n, r in informe: print(f'  {n:22s} {r}')
per_fitxa = collections.defaultdict(float)
for f in feats: per_fitxa[f['properties']['fitxa']] += f['properties']['superficie_dibuix']
difs = [(k, v / per_nom[k]['superficie_m2'] - 1) for k, v in per_fitxa.items() if k in per_nom and per_nom[k].get('superficie_m2')]
bons = sum(abs(d) < 0.05 for _, d in difs)
print(f'per fitxa: {len(per_fitxa)} de {len(fitxes)} amb recinte · {bons} de {len(difs)} a menys d\'un 5 % de la superfície de la fitxa')
print('  fora del 5 %:', ', '.join(f'{k} {d * 100:+.0f}%' for k, d in sorted(difs, key=lambda x: -abs(x[1])) if abs(d) >= 0.05))
print('  sense recinte:', ', '.join(f['nom'] for f in fitxes if f['nom'] not in per_fitxa))
if not PROVA:
    json.dump({'type': 'FeatureCollection', 'features': feats}, open(SORTIDA, 'w'), ensure_ascii=False)
    print(len(feats), 'recintes a', SORTIDA)
