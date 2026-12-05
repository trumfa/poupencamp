# -*- coding: utf-8 -*-
"""La Massana: situa al mapa els 30 fulls del plànol 03 (qualificació del sòl, 1:2.000) de la 2a revisió (document 07,
pàgines 9 a 38). Escriu data/massana/georef.json: per a cada pàgina, merc = M·(x, −y) + t (EPSG:3857), amb (x, y) en
píxels de la imatge escanejada (9.933 × 7.015, 0,1693 m/px).

Els fulls són imatges sense coordenades i la barra d'escala és errònia (és la d'un altre plànol); l'escala és la del
text (1:2.000) i el gir és el de la projecció del plànol (0,52°). Passos:
  1. on és cada full a l'esquema de situació del caixetí (la casella en vermell);
  2. correlació de les línies grises del full (edificis, parcel·les) amb el cadastre del Comú (edificis i parcel·les) a
     tota la parròquia (4 m/px); els fulls amb un pic clar fan de llavor;
  3. amb les llavors, posició prevista de tots els fulls a partir de l'esquema, i correlació local (±350 m);
  4. afinament per trossos de 240 m (0,6 m/px, ±45 m): només desplaçament, amb l'escala i el gir comuns;
  5. els fulls formen una quadrícula regular (2.169,6 × 1.304,7 m de Web Mercator, en el sistema girat): els que no tenen
     prou trossos encaixats (muntanya, pocs edificis) es posen a la seva casella.
Resultat de data/massana/georef.json: 19 fulls per correlació (residu mediana 1–3 m) i 11 per la quadrícula. Si es torna a
passar, els fulls de muntanya poden variar uns metres (fins a ~20 m en els 21 i 22, que no tenen gairebé edificis).

    python3 scripts/massana/georef03.py 07_PLANOLS.pdf [sortida.json]
"""
import json, math, os, sys
import numpy as np, cv2, pymupdf

PDF = sys.argv[1]
SORTIDA = sys.argv[2] if len(sys.argv) > 2 else None
ARREL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
R = 6378137
merc = lambda lon, lat: (R * math.radians(lon), R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))
KM = 1 / math.cos(math.radians(42.55))
MPX = 841.0 / 9933 * 2                      # m de terreny per px (A1 a 1:2.000)
ESC, GIR = 0.22975, math.radians(0.52)       # merc per px i gir (ajustats amb els fulls ben encaixats)
M = ESC * np.array([[math.cos(GIR), -math.sin(GIR)], [math.sin(GIR), math.cos(GIR)]])
PAGS = list(range(9, 39))
# (columna, fila) de cada full (1–30) a la quadrícula, llegits de l'esquema de situació
CR = {1: (-.5, 0), 2: (.5, 0), 3: (0, 1), 4: (1, 1), 5: (0, 2), 6: (1, 2), 7: (1, 3), 8: (2, 3), 9: (0, 4), 10: (1, 4), 11: (2, 4),
      12: (3, 4), 13: (-2, 4.5), 14: (-1, 4.5), 15: (0, 5), 16: (1, 5), 17: (2, 5), 18: (3, 5), 19: (4, 5), 20: (-1, 5.5),
      21: (0, 6), 22: (1, 6), 23: (2, 6), 24: (3, 6), 25: (0, 7), 26: (1, 7), 27: (2, 7), 28: (3, 7), 29: (4, 7), 30: (0, 8)}

segs = []
for capa in ('edificis', 'parcelles'):
    G = json.load(open(os.path.join(ARREL, 'data', 'massana', 'cadastre', f'{capa}.geojson')))
    for ft in G['features']:
        g = ft['geometry']; ps = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
        for P in ps:
            for ring in P: segs.append(np.array([merc(*c[:2]) for c in ring]))
BB = np.array([[s[:, 0].min(), s[:, 1].min(), s[:, 0].max(), s[:, 1].max()] for s in segs])


def raster(x0, y1, w, h, res):
    im = np.zeros((h, w), np.uint8)
    for i in np.nonzero((BB[:, 2] > x0) & (BB[:, 0] < x0 + w * res) & (BB[:, 3] > y1 - h * res) & (BB[:, 1] < y1))[0]:
        s = segs[i]; cv2.polylines(im, [np.c_[(s[:, 0] - x0) / res, (y1 - s[:, 1]) / res].astype(np.int32)], True, 255, 1)
    return cv2.GaussianBlur(im, (5, 5), 0).astype(np.float32)


doc = pymupdf.open(PDF)
def linies(pg):
    p = doc[pg - 1]; pm = pymupdf.Pixmap(doc, p.get_images(full=True)[0][0])
    a = np.frombuffer(pm.samples, np.uint8).reshape(pm.h, pm.w, pm.n)[..., :3]
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
    lin = ((hsv[..., 1] < 35) & (hsv[..., 2] < 200)).astype(np.uint8) * 255
    lin[int(lin.shape[0] * 0.865):] = 0
    return lin


def pic(ref, t):
    r = cv2.matchTemplate(ref, t, cv2.TM_CCOEFF_NORMED)
    _, mx, _, loc = cv2.minMaxLoc(r); r2 = r.copy(); cv2.circle(r2, loc, 40, -1, -1)
    return mx, mx / max(r2.max(), 1e-6), loc


# 1. l'esquema de situació
km = {}
for pg in PAGS:
    p = doc[pg - 1]; r = p.rect
    pm = p.get_pixmap(dpi=150, clip=pymupdf.Rect(r.width * 0.70, r.height * 0.885, r.width * 0.80, r.height * 0.99))
    a = np.frombuffer(pm.samples, np.uint8).reshape(pm.h, pm.w, pm.n)[..., :3].astype(int)
    red = (a[..., 0] - a[..., 1] > 80) & (a[..., 0] > 150); red[:130] = 0; red[:, :40] = 0; red[:, 276:] = 0; red[322:] = 0
    ys, xs = np.nonzero(red); km[pg] = ((xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2)

# 2. correlació a tota la parròquia (4 m/px)
RES = 4.0
X0, Y0 = BB[:, 0].min() - 1500, BB[:, 1].min() - 1500; X1, Y1 = BB[:, 2].max() + 1500, BB[:, 3].max() + 1500
mapa = raster(X0, Y1, int((X1 - X0) / RES), int((Y1 - Y0) / RES), RES)
LIN, coarse = {}, {}
for pg in PAGS:
    LIN[pg] = linies(pg)
    t = cv2.GaussianBlur(cv2.resize(LIN[pg], None, fx=MPX * KM / RES, fy=MPX * KM / RES, interpolation=cv2.INTER_AREA).astype(np.float32), (5, 5), 0)
    mx, rt, loc = pic(mapa, t)
    coarse[pg] = (rt, np.array([X0 + loc[0] * RES, Y1 - loc[1] * RES]))
    print('gruixut', pg, round(rt, 2), flush=True)

# 3. llavors → previsió per l'esquema → correlació local
lla = [pg for pg in PAGS if coarse[pg][0] >= 1.45]
A = np.array([[*km[pg], 1] for pg in lla]); T = np.array([coarse[pg][1] for pg in lla])
C, *_ = np.linalg.lstsq(A, T, rcond=None)
pos = {}
for pg in PAGS:
    pr = np.array([*km[pg], 1]) @ C; W_ = 350; RES2 = 2.0
    t = cv2.GaussianBlur(cv2.resize(LIN[pg], None, fx=MPX * KM / RES2, fy=MPX * KM / RES2, interpolation=cv2.INTER_AREA).astype(np.float32), (5, 5), 0)
    ref = raster(pr[0] - W_, pr[1] + W_, t.shape[1] + int(2 * W_ / RES2), t.shape[0] + int(2 * W_ / RES2), RES2)
    mx, rt, loc = pic(ref, t)
    pos[pg] = np.array([pr[0] - W_ + loc[0] * RES2, pr[1] + W_ - loc[1] * RES2])

# 4. afinament per trossos (només desplaçament)
def fina(pg, t):
    lin = LIN[pg]; Hh = int(lin.shape[0] * 0.865); PATCH, R3, WIN = 1400, 0.6, 45
    D = []
    for py in range(0, Hh - PATCH, PATCH // 2):
        for px in range(0, lin.shape[1] - PATCH, PATCH // 2):
            pat = lin[py:py + PATCH, px:px + PATCH]
            if (pat > 0).mean() < 0.004: continue
            tp = cv2.GaussianBlur(cv2.resize(pat, None, fx=ESC / R3, fy=ESC / R3, interpolation=cv2.INTER_AREA).astype(np.float32), (5, 5), 0)
            c0 = M @ np.array([px, -py]) + t
            ref = raster(c0[0] - WIN, c0[1] + WIN, tp.shape[1] + int(2 * WIN / R3), tp.shape[0] + int(2 * WIN / R3), R3)
            if ref.max() == 0: continue
            mx, rt, loc = pic(ref, tp)
            if mx < 0.12 or rt < 1.15: continue
            D.append((loc[0] * R3 - WIN, -(loc[1] * R3 - WIN)))
    if len(D) < 3: return t, 0, None
    D = np.array(D); d = np.median(D, 0); res = np.hypot(*(D - d).T); ok = res < max(5, np.median(res) * 2.5)
    d = np.median(D[ok], 0)
    return t + d, int(ok.sum()), float(np.median(np.hypot(*(D[ok] - d).T)))

fi = {}
for pg in PAGS:
    t = pos[pg]
    for _ in range(3): t, n, res = fina(pg, t)
    fi[pg] = (t, n, res); print('fi', pg, n, res and round(res, 2), flush=True)

# 5. la quadrícula (en el sistema girat) per als fulls sense prou trossos
Rm = np.array([[math.cos(-GIR), -math.sin(-GIR)], [math.sin(-GIR), math.cos(-GIR)]])
bons = [pg for pg in PAGS if fi[pg][1] >= 7 and fi[pg][2] < 2.5]
A, B = [], []
for pg in bons:
    c, r = CR[pg - 8]; u = Rm @ fi[pg][0]; A += [[1, 0, c, 0], [0, 1, 0, -r]]; B += [u[0], u[1]]
X0g, Y0g, dx, dy = np.linalg.lstsq(np.array(A, float), np.array(B), rcond=None)[0]
out = {}
for pg in PAGS:
    c, r = CR[pg - 8]; graella = np.linalg.inv(Rm) @ np.array([X0g + c * dx, Y0g - r * dy])
    t, n, res = fi[pg]
    if n >= 3 and res is not None and res < 3.5: font, tt = f'correlació ({n} peces, residu {res:.1f} m)', t
    else: font, tt = 'graella', graella
    out[str(pg)] = {'M': M.tolist(), 't': tt.tolist(), 'font': font, 'full': pg - 8}
json.dump({'nota': "Pàgina del PDF 07 (plànol 03, qualificació del sòl, 1:2.000) → EPSG:3857: merc = M·(x, −y) + t, amb (x, y) en "
           "píxels de la imatge escanejada (9.933 × 7.015). Fet amb scripts/massana/georef03.py.", 'fulls': out},
          open(SORTIDA or os.path.join(ARREL, 'data', 'massana', 'georef.json'), 'w'), ensure_ascii=False, indent=1)
print('quadrícula', round(dx, 1), round(dy, 1), '·', sum(1 for v in out.values() if v['font'] != 'graella'), 'per correlació')
