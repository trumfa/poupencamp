# Superposa els traços d'un full O.4 (georeferenciats) sobre l'ortofoto d'Esri
import json, sys, math, io, urllib.request, numpy as np, pymupdf, cv2
pg = int(sys.argv[1]); z = int(sys.argv[2]) if len(sys.argv) > 2 else 18
d = pymupdf.open('pdf/M05.pdf'); F = json.load(open('fulls-a-o7.json')); G = json.load(open('georef-o7-final.json'))
Mf, tf = np.array(F[str(pg)]['M']), np.array(F[str(pg)]['t']); Mg, tg = np.array(G['M']), np.array(G['t'])
A = lambda P: (P @ Mf.T + tf) @ Mg.T + tg
linies = {}
for x in d[pg - 1].get_drawings():
    if x['type'] not in ('s', 'fs'): continue
    c = tuple(round(v, 2) for v in (x.get('color') or ()))
    for it in x['items']:
        if it[0] == 'l': linies.setdefault(c, []).append(A(np.array([[it[1].x, it[1].y], [it[2].x, it[2].y]])))
cx, cy = [float(v) for v in sys.argv[3].split(',')] if len(sys.argv) > 3 else np.vstack(linies[(0.14, 0.12, 0.13)]).mean(0)
R = 6378137; mida = 2 * math.pi * R / 2 ** z
tx, ty = int((cx + math.pi * R) / mida), int((math.pi * R - cy) / mida)
im = np.zeros((256 * 4, 256 * 4, 3), np.uint8)
for i in range(4):
    for j in range(4):
        u = f'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{ty - 1 + j}/{tx - 1 + i}'
        b = urllib.request.urlopen(u, timeout=30).read(); t = cv2.imdecode(np.frombuffer(b, np.uint8), 1)
        im[j * 256:(j + 1) * 256, i * 256:(i + 1) * 256] = t
X0, Y0 = (tx - 1) * mida - math.pi * R, math.pi * R - (ty - 1) * mida
px = lambda P: np.c_[(P[:, 0] - X0) / mida * 256, (Y0 - P[:, 1]) / mida * 256].astype(int)
for c, col in [((0.14, 0.12, 0.13), (0, 255, 255)), ((0.54, 0.54, 0.54), (255, 0, 255))]:
    for s in linies.get(c, []): cv2.line(im, *map(tuple, px(s)), col, 1)
cv2.imwrite(f'superposa-{pg}.png', im); print('fet', cx, cy)
