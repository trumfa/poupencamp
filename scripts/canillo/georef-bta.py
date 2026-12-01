# -*- coding: utf-8 -*-
"""Canillo: afina la georeferència dels plànols del POUPC contra els edificis de la base topogràfica
del Govern (BTA 1:500/1:1.000 del 2019, servei IDE/bta5c1m2019, polígons d'edifici de Canillo).

La primera georeferència (georef-o7.py) es va ajustar amb les adreces, que són punts aproximats
(mediana de 6,5 m). Els contorns d'edifici dels fulls O.4 i els de la BTA són la mateixa cosa
dibuixada a escala gran: un ajust per mínims quadrats entre tots dos (ICP, com amb les adreces)
dona la transformació O.7 → món amb precisió de metre.

    python scripts/canillo/georef-bta.py M05.pdf bta-edificis.geojson [--color 0.14,0.12,0.13] [--prova]

bta-edificis.geojson: els polígons d'edifici de la BTA en EPSG:3857 (vegeu el README).
Actualitza data/canillo/georef.json (clau «o7»; l'anterior queda a «o7_adreces»).
"""
import json, sys
import numpy as np, pymupdf
from scipy.spatial import cKDTree

PDF, BTA = sys.argv[1], sys.argv[2]
COL = tuple(float(v) for v in (sys.argv[sys.argv.index('--color') + 1] if '--color' in sys.argv else '0.14,0.12,0.13').split(','))
PROVA = '--prova' in sys.argv
G = json.load(open('data/canillo/georef.json'))
M, t = np.array(G['o7']['M']), np.array(G['o7']['t'])
doc = pymupdf.open(PDF)

# contorns d'edifici dels fulls O.4 (1:2.000), al marc d'O.7, cada 0,02 pt (≈ 0,5 m)
V = []
for pg in range(693, 703):
    f = G['fulls'][str(pg)]; Mf, tf = np.array(f['M']), np.array(f['t'])
    for x in doc[pg - 1].get_drawings():
        if x['type'] not in ('s', 'fs') or tuple(round(v, 2) for v in (x.get('color') or ())) != COL: continue
        for it in x['items']:
            if it[0] != 'l': continue
            a, b = np.array([it[1].x, it[1].y]), np.array([it[2].x, it[2].y])
            n = max(1, int(np.linalg.norm(b - a) / 0.25))
            V += list((a + (b - a) * np.arange(n + 1)[:, None] / n) @ Mf.T + tf)
V = np.unique(np.round(np.array(V), 4), axis=0); print('punts de contorn al plànol', len(V))
# contorns dels edificis de la BTA, cada 0,5 m
R = []
for ft in json.load(open(BTA))['features']:
    g = ft['geometry']; polis = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
    for p in polis:
        for an in p:
            an = np.array(an)
            for a, b in zip(an[:-1], an[1:]):
                n = max(1, int(np.linalg.norm(b - a) / 0.5)); R += list(a + (b - a) * np.arange(n)[:, None] / n)
R = np.array(R); arbre = cKDTree(R); print('punts de contorn a la BTA', len(R))

def umeyama(P, Q):
    mp, mq = P.mean(0), Q.mean(0); P0, Q0 = P - mp, Q - mq
    U, s, Vt = np.linalg.svd(Q0.T @ P0 / len(P)); D = np.eye(2)
    if np.linalg.det(U @ Vt) < 0: D[1, 1] = -1
    Rm = U @ D @ Vt; c = (s * np.diag(D)).sum() / (P0 ** 2).sum(1).mean()
    return c * Rm, mq - c * Rm @ mp
refl = np.sign(np.linalg.det(M))
# només els punts del plànol que són a prop d'algun edifici de la BTA (a les zones que la BTA cobreix)
dd, _ = arbre.query(V @ M.T + t); print(f'abans: mediana {np.median(dd[dd < 30]):.2f} m (punts a menys de 30 m)')
for lim in [25, 18, 12, 8, 5, 3.5, 2.5, 2]:
    for _ in range(6):
        W = V @ M.T + t; dd, j = arbre.query(W); k = dd < lim
        M2, t = umeyama(V[k] * np.array([1, refl]), R[j[k]]); M = M2 @ np.diag([1, refl])
    W = V @ M.T + t; dd, _ = arbre.query(W)
    print(f'llindar {lim:4.1f} m · punts {int((dd < lim).sum()):7d} · mediana {np.median(dd[dd < lim]):.2f} m · escala {np.sqrt(abs(np.linalg.det(M))):.5f}')
# residu per zones: si un ajust global no n'hi ha prou, es veurà aquí
W = V @ M.T + t; dd, j = arbre.query(W); k = dd < 2.5
for nom, (cx, cy) in {'Canillo': (177950, 5246350), 'Soldeu': (185600, 5247800), 'el Tarter': (183500, 5248350),
                      'Ransol': (182450, 5248550), 'Prats': (177200, 5245150), 'el Forn': (179300, 5244700)}.items():
    z = k & (np.hypot(W[:, 0] - cx, W[:, 1] - cy) < 700)
    if z.sum() > 50:
        d = (R[j[z]] - W[z]).mean(0)
        print(f'  {nom:10s} desplaçament mitjà restant {d[0]:+.2f}, {d[1]:+.2f} m · mediana {np.median(dd[z]):.2f} m ({int(z.sum())} punts)')
if not PROVA:
    G['o7_adreces'] = G.get('o7_adreces', G['o7'])
    G['o7'] = {'M': M.tolist(), 't': t.tolist(), 'font': "ICP contra els edificis de la BTA 2019 del Govern (IDE/bta5c1m2019)"}
    json.dump(G, open('data/canillo/georef.json', 'w'), indent=1)
    print('data/canillo/georef.json actualitzat')
