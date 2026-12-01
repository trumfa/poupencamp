# Situa un full de detall (O.4x, O.3x, O.5x) sobre el plànol general O.7 pels codis de parcel·la comuns
import json, re, sys, numpy as np, pymupdf

d = pymupdf.open('pdf/M05.pdf')
def codis(pg):
    out = {}
    for w in d[pg - 1].get_text('words'):
        if re.match(r'^1[PVHQL]\d{5}$', w[4]):
            out.setdefault(w[4], []).append(((w[0] + w[2]) / 2, (w[1] + w[3]) / 2))
    return out

def similitud(P, Q):
    mp, mq = P.mean(0), Q.mean(0); P0, Q0 = P - mp, Q - mq
    U, s, Vt = np.linalg.svd(Q0.T @ P0 / len(P)); D = np.eye(2)
    if np.linalg.det(U @ Vt) < 0: D[1, 1] = -1
    R = U @ D @ Vt; c = (s * np.diag(D)).sum() / (P0 ** 2).sum(1).mean()
    return c * R, mq - c * R @ mp

G = codis(714)
uniG = {k: v[0] for k, v in G.items() if len(v) == 1}
res = {}
for pg in [int(x) for x in sys.argv[1:]]:
    F = codis(pg)
    comuns = [k for k, v in F.items() if len(v) == 1 and k in uniG]
    P = np.array([F[k][0] for k in comuns]); Q = np.array([uniG[k] for k in comuns])
    rng = np.random.default_rng(0); best = None
    for _ in range(3000):
        i = rng.choice(len(P), 2, replace=False)
        if np.linalg.norm(P[i[0]] - P[i[1]]) < 5: continue
        M, t = similitud(P[i], Q[i]); r = np.linalg.norm(P @ M.T + t - Q, axis=1)
        n = (r < 1.0).sum()
        if best is None or n > best[0]: best = (n, M, t)
    n, M, t = best
    r = np.linalg.norm(P @ M.T + t - Q, axis=1); k = r < 1.0
    M, t = similitud(P[k], Q[k]); r = np.linalg.norm(P @ M.T + t - Q, axis=1)
    print(f'pàgina {pg}: {len(comuns)} codis comuns, {int((r < 1).sum())} coincidents · residu mediana {np.median(r[r < 1]):.3f} pt (O.7) · escala {np.sqrt(abs(np.linalg.det(M))):.4f}')
    res[pg] = {'M': M.tolist(), 't': t.tolist(), 'n': int((r < 1).sum())}
json.dump(res, open('fulls-a-o7.json', 'w'))
