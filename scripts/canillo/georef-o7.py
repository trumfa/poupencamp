# O.7 → món (EPSG:3857): ICP de les adreces del Govern contra els contorns d'edifici dels fulls O.4 (passats al marc d'O.7)
import json, sys, numpy as np, pymupdf
from scipy.spatial import cKDTree

COLOR = tuple(float(x) for x in (sys.argv[1] if len(sys.argv) > 1 else '0.14,0.12,0.13').split(','))
d = pymupdf.open('pdf/M05.pdf'); F = json.load(open('fulls-a-o7.json'))
V = []
for pg in range(693, 703):
    M, t = np.array(F[str(pg)]['M']), np.array(F[str(pg)]['t'])
    pts = []
    for x in d[pg - 1].get_drawings():
        if x['type'] != 's' or tuple(round(v, 2) for v in (x.get('color') or ())) != COLOR: continue
        for it in x['items']:
            if it[0] == 'l':
                a, b = np.array([it[1].x, it[1].y]), np.array([it[2].x, it[2].y]); n = max(1, int(np.linalg.norm(b - a) / 0.5))
                pts += [a + (b - a) * k / n for k in range(n + 1)]
    if pts: V.append(np.array(pts) @ M.T + t)
V = np.unique(np.round(np.vstack(V), 3), axis=0); print('punts de contorn', len(V))
A = np.array([[f['geometry']['x'], f['geometry']['y']] for f in json.load(open('adreces.json'))['features']])
ini = json.load(open('georef-o4-toponims.json')); M, t = np.array(ini['M']), np.array(ini['t'])
refl = np.sign(np.linalg.det(M))
def umeyama(P, Q):
    mp, mq = P.mean(0), Q.mean(0); P0, Q0 = P - mp, Q - mq
    U, s, Vt = np.linalg.svd(Q0.T @ P0 / len(P)); D = np.eye(2)
    if np.linalg.det(U @ Vt) < 0: D[1, 1] = -1
    R = U @ D @ Vt; c = (s * np.diag(D)).sum() / (P0 ** 2).sum(1).mean()
    return c * R, mq - c * R @ mp
for lim in [900, 700, 500, 400, 300, 220, 160, 120, 90, 70, 50, 40, 30, 22, 16, 12, 9, 7, 5]:
    for _ in range(10):
        W = V @ M.T + t; dd, j = cKDTree(W).query(A)
        k = dd < lim
        if k.sum() < 30: break
        M2, t = umeyama(V[j[k]] * np.array([1, refl]), A[k]); M = M2 @ np.diag([1, refl])
    W = V @ M.T + t; dd, _ = cKDTree(W).query(A)
    print(f'llindar {lim:4d} · parelles {int((dd < lim).sum()):4d} · mediana {np.median(dd):7.1f} m · p25 {np.percentile(dd, 25):6.1f} · escala {np.sqrt(abs(np.linalg.det(M))):.4f} · angle {np.degrees(np.arctan2(M[1, 0], M[0, 0])):.3f}')
json.dump({'M': M.tolist(), 't': t.tolist()}, open('georef-o7-final.json', 'w'))
