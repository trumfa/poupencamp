# -*- coding: utf-8 -*-
"""Ordino: situa al mapa els plànols índex de les unitats d'actuació (volum II del POUP, pàgines 6–13,
fulls f01a… a escala 1:5.000) fent coincidir el parcel·lari que hi ha dibuixat (línies blau fosc
fines) amb el cadastre del Comú d'Ordino (data/ordino/cadastre/parcelles.geojson).

    python scripts/ordino/georef.py VOLII.pdf [--edificis bta-edificis-ordino.geojson]

1. Encaix aproximat: el parcel·lari del full i el del Comú, rasteritzats a 4 m/px (l'escala
   1:5.000 dona 1 pt ≈ 2,39 m de Web Mercator a la latitud d'Ordino), i correlació (matchTemplate).
2. Afinament: ICP (semblança: desplaçament, escala i gir) entre les línies del full i les vores de
   les parcel·les del Comú, amb llindars que es van estrenyent.
3. Opcional: un segon ICP amb els edificis del full (gris fosc) contra els de la BTA del Govern.

Escriu data/ordino/georef.json: {fulls: {pàgina: {M, t, residu_m}}}, de coordenades de la pàgina
(pymupdf, y cap avall) a Web Mercator.
"""
import json, math, sys
import numpy as np, cv2, pymupdf
from scipy.spatial import cKDTree

PDF = sys.argv[1]
R = 6378137
merc = lambda lon, lat: (R * math.radians(lon), R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))
FULLS = range(6, 14)
CAD = (0.0, 0.23, 0.59)
EDI = (0.17, 0.17, 0.17)

def segments(page, color, wmax=0.2):
    S = []
    for x in page.get_drawings():
        if tuple(round(v, 2) for v in (x.get('color') or ())) != color or (x.get('width') or 0) > wmax: continue
        for it in x['items']:
            if it[0] == 'l': S.append((it[1].x, it[1].y, it[2].x, it[2].y))
            elif it[0] == 'c': S.append((it[1].x, it[1].y, it[4].x, it[4].y))
            elif it[0] == 're':
                r = it[1]; S += [(r.x0, r.y0, r.x1, r.y0), (r.x1, r.y0, r.x1, r.y1), (r.x1, r.y1, r.x0, r.y1), (r.x0, r.y1, r.x0, r.y0)]
    return np.array(S) if S else np.zeros((0, 4))

def densifica(S, pas):
    P = []
    for x0, y0, x1, y1 in S:
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / pas))
        t = np.arange(n + 1)[:, None] / n
        P.append(np.c_[x0 + (x1 - x0) * t[:, 0], y0 + (y1 - y0) * t[:, 0]])
    return np.vstack(P) if P else np.zeros((0, 2))

def umeyama(P, Q):
    mp, mq = P.mean(0), Q.mean(0); P0, Q0 = P - mp, Q - mq
    U, s, Vt = np.linalg.svd(Q0.T @ P0 / len(P)); D = np.eye(2)
    if np.linalg.det(U @ Vt) < 0: D[1, 1] = -1
    Rm = U @ D @ Vt; c = (s * np.diag(D)).sum() / (P0 ** 2).sum(1).mean()
    return c * Rm, mq - c * Rm @ mp

def icp(V, R_, arbre, M, t, llindars):
    refl = np.sign(np.linalg.det(M))
    for lim in llindars:
        for _ in range(6):
            W = V @ M.T + t; dd, j = arbre.query(W); k = dd < lim
            if k.sum() < 50: break
            M2, t = umeyama(V[k] * np.array([1, refl]), R_[j[k]]); M = M2 @ np.diag([1, refl])
    W = V @ M.T + t; dd, _ = arbre.query(W)
    return M, t, dd

# ------------------------------------------------------------ el cadastre del Comú
ref = []
for f in json.load(open('data/ordino/cadastre/parcelles.geojson'))['features']:
    g = f['geometry']; polis = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
    for p in polis:
        for an in p:
            a = np.array([merc(*c[:2]) for c in an])
            ref.append(np.c_[a[:-1], a[1:]])
ref = np.vstack(ref)
RP = densifica(ref, 1.0); arbre = cKDTree(RP)
X0, Y0 = RP.min(0) - 3000; X1, Y1 = RP.max(0) + 3000
RES = 4.0
W_, H_ = int((X1 - X0) / RES), int((Y1 - Y0) / RES)
img = np.zeros((H_, W_), np.uint8)
for x0, y0, x1, y1 in ref:
    cv2.line(img, (int((x0 - X0) / RES), int((Y1 - y0) / RES)), (int((x1 - X0) / RES), int((Y1 - y1) / RES)), 255, 1)
img = cv2.GaussianBlur(cv2.dilate(img, np.ones((3, 3))), (0, 0), 1.5)
print(f'cadastre del Comú: {len(ref)} segments, ràster {W_}x{H_}')

doc = pymupdf.open(PDF)
ESC = 2.394   # m de Web Mercator per pt a 1:5.000 (1 pt = 0,3528 mm → 1,764 m a terra; / cos 42,58°)
out = {'descripcio': "Plànols índex de les UA (vol. II, pàgines 6–13) → Web Mercator. Encaix amb el parcel·lari del Comú d'Ordino (ICP).", 'fulls': {}}
for pg in FULLS:
    page = doc[pg - 1]
    S = segments(page, CAD)
    if len(S) < 200: print(pg, 'sense parcel·lari'); continue
    V = densifica(S, 0.5)
    # 1. encaix aproximat: el full rasteritzat a la mateixa resolució (y del PDF cap avall = nord amunt)
    s = ESC / RES
    w, h = int(page.rect.width * s) + 2, int(page.rect.height * s) + 2
    tpl = np.zeros((h, w), np.uint8)
    for x0, y0, x1, y1 in S: cv2.line(tpl, (int(x0 * s), int(y0 * s)), (int(x1 * s), int(y1 * s)), 255, 1)
    tpl = cv2.GaussianBlur(cv2.dilate(tpl, np.ones((3, 3))), (0, 0), 1.5)
    millor = None
    for esc in (0.97, 1.0, 1.03):
        t2 = cv2.resize(tpl, None, fx=esc, fy=esc)
        if t2.shape[0] >= H_ or t2.shape[1] >= W_: continue
        r = cv2.matchTemplate(img, t2, cv2.TM_CCORR_NORMED)
        _, mv, _, ml = cv2.minMaxLoc(r)
        if not millor or mv > millor[0]: millor = (mv, ml, esc)
    mv, (cx, cy), esc = millor
    M = np.array([[ESC * esc, 0], [0, -ESC * esc]]); t = np.array([X0 + cx * RES, Y1 - cy * RES])
    # 2. ICP amb les vores de les parcel·les
    M, t, dd = icp(V, RP, arbre, M, t, [60, 40, 25, 15, 10, 6, 4, 3])
    bo = dd < 3
    ang = math.degrees(math.atan2(M[1, 0], M[0, 0]))
    print(f'full {pg}: correlació {mv:.2f} · escala {math.sqrt(abs(np.linalg.det(M))):.4f} m/pt · gir {ang:+.2f}° · '
          f'{bo.mean() * 100:.0f} % dels punts a menys de 3 m · mediana {np.median(dd[bo]):.2f} m')
    out['fulls'][str(pg)] = {'M': M.tolist(), 't': t.tolist(), 'correlacio': round(float(mv), 3),
                             'encaix_pct': round(float(bo.mean() * 100), 1), 'mediana_m': round(float(np.median(dd[bo])), 2)}

if '--edificis' in sys.argv:
    E = []
    for f in json.load(open(sys.argv[sys.argv.index('--edificis') + 1]))['features']:
        g = f['geometry']; polis = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
        for p in polis:
            for an in p:
                a = np.array(an); E.append(np.c_[a[:-1], a[1:]])
    EP = densifica(np.vstack(E), 0.5); arbreE = cKDTree(EP)
    for pg, F in out['fulls'].items():
        V = densifica(segments(doc[int(pg) - 1], EDI), 0.25)
        if len(V) < 500: continue
        M, t, dd = icp(V, EP, arbreE, np.array(F['M']), np.array(F['t']), [8, 5, 3.5, 2.5, 2])
        bo = dd < 2.5
        print(f'full {pg} (edificis BTA): mediana {np.median(dd[bo]):.2f} m · {bo.mean() * 100:.0f} % a menys de 2,5 m')
        F.update(M=M.tolist(), t=t.tolist(), edificis_mediana_m=round(float(np.median(dd[bo])), 2))

json.dump(out, open('data/ordino/georef.json', 'w'), indent=1)
print('data/ordino/georef.json')
