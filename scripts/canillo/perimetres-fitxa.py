# -*- coding: utf-8 -*-
"""Canillo: el perímetre de cada unitat d'actuació a partir del plànol de la SEVA fitxa (M05, volums IVa i
IVb: SUBLE i SUNC, plànols vectorials a 1:2.000–1:5.000).

El traçat anterior (perimetres.py) omplia des de les etiquetes dels plànols O.3/O.4 i, en alguns llocs,
l'etiqueta queia en una peça veïna (la SUBLE 2 sortia damunt de la CG-2). A la fitxa, en canvi, la unitat
és la que porta l'etiqueta «UASUble N» i surt ressaltada. Per a cada fitxa:

  1. es georeferencia el plànol de la fitxa: escala de la pàgina («E. 1/3000»), posició aproximada (la
     del recinte antic o la de les etiquetes) i ICP dels contorns d'edifici del plànol contra els edificis
     de la BTA 2019 del Govern, provant els quatre girs possibles de la pàgina;
  2. la unitat: el ressaltat (els emplenaments del color que hi ha sota l'etiqueta, peça connectada amb
     l'etiqueta) o, si no és net, l'ompliment entre els límits d'unitat del plànol des de l'etiqueta; es
     tria el que quadra més amb la superfície de la fitxa;
  3. es passa al món (Web Mercator → lon/lat).

    python scripts/canillo/perimetres-fitxa.py M05.pdf bta-edificis.geojson data/canillo/recintes.geojson [--prova ID...]

Les fitxes que no tenen plànol vectorial (PA i SUC) conserven el recinte que ja tenien.
"""
import json, re, sys, math, collections
import numpy as np, cv2, pymupdf
from pyproj import Transformer
from scipy.spatial import cKDTree

PDF, BTA, SORTIDA = sys.argv[1:4]
PROVA = [a for a in sys.argv[sys.argv.index('--prova') + 1:] if not a.startswith('--')][:999] if '--prova' in sys.argv else None
if PROVA and '--sortida' in sys.argv: PROVA = PROVA[:-1]
R = 6378137
merc = lambda lon, lat: (R * math.radians(lon), R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))
to4326 = Transformer.from_crs('EPSG:3857', 'EPSG:4326', always_xy=True)
K = 0.3528e-3 / math.cos(math.radians(42.56))           # m de Web Mercator per pt i per unitat d'escala
EDI = (0.14, 0.12, 0.13)
LIMITS = {(1.0, 0.0, 0.0), (0.59, 0.2, 0.0), (1.0, 0.55, 0.0), (0.0, 0.75, 0.0), (0.95, 0.38, 0.38)}
col = lambda c: tuple(round(v, 2) for v in (c or ()))

doc = pymupdf.open(PDF)
fitxes = json.load(open('norma/canillo/fitxes.json'))
antics = json.load(open('data/canillo/recintes.geojson'))['features']

def area_real(W):
    lat = math.radians(to4326.transform(*W.mean(0))[1])
    return abs(np.dot(W[:, 0], np.roll(W[:, 1], 1)) - np.dot(W[:, 1], np.roll(W[:, 0], 1))) / 2 * math.cos(lat) ** 2

def densifica(S, pas):
    P = []
    for x0, y0, x1, y1 in S:
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / pas)); t = np.arange(n + 1) / n
        P.append(np.c_[x0 + (x1 - x0) * t, y0 + (y1 - y0) * t])
    return np.vstack(P) if P else np.zeros((0, 2))

def umeyama(P, Q):
    mp, mq = P.mean(0), Q.mean(0); P0, Q0 = P - mp, Q - mq
    U, s, Vt = np.linalg.svd(Q0.T @ P0 / len(P)); D = np.eye(2)
    if np.linalg.det(U @ Vt) < 0: D[1, 1] = -1
    Rm = U @ D @ Vt; c = (s * np.diag(D)).sum() / (P0 ** 2).sum(1).mean()
    return c * Rm, mq - c * Rm @ mp

# referència: el dibuix dels fulls O.3 (683–691) i O.4 (693–702) ja situats (data/canillo/georef.json): és el
# mateix dibuix CAD que el dels plànols de les fitxes, i coincideix línia a línia
GRISOS = {(0.68, 0.68, 0.68), (0.14, 0.12, 0.13), (0.54, 0.54, 0.54), (0.5, 0.5, 0.5), (0.36, 0.36, 0.36)}
GR = json.load(open('data/canillo/georef.json')); Mo, to = np.array(GR['o7']['M']), np.array(GR['o7']['t'])
RB = []
for pg in list(range(683, 692)) + list(range(693, 703)):
    F = GR['fulls'][str(pg)]; Mf, tf = np.array(F['M']), np.array(F['t'])
    S_ = []
    for x in doc[pg - 1].get_drawings():
        if col(x.get('color')) not in GRISOS: continue
        for it in x['items']:
            if it[0] == 'l': S_.append((it[1].x, it[1].y, it[2].x, it[2].y))
            elif it[0] == 'c': S_.append((it[1].x, it[1].y, it[4].x, it[4].y))
    P = densifica(np.array(S_), 0.25 if pg >= 693 else 0.12) if S_ else np.zeros((0, 2))   # ≈ 1 m
    RB.append((P @ Mf.T + tf) @ Mo.T + to)
RB = np.vstack(RB)
RB = np.unique(np.round(RB, 0), axis=0)
arbreB = cKDTree(RB)
print('punts de referència (fulls O.3/O.4)', len(RB))
RES = 2.0

def traços(page, pred):
    S = []
    for x in page.get_drawings():
        if not pred(x): continue
        for it in x['items']:
            if it[0] == 'l': S.append((it[1].x, it[1].y, it[2].x, it[2].y))
            elif it[0] == 'c': S.append((it[1].x, it[1].y, it[4].x, it[4].y))
            elif it[0] == 're':
                r = it[1]; S += [(r.x0, r.y0, r.x1, r.y0), (r.x1, r.y0, r.x1, r.y1), (r.x1, r.y1, r.x0, r.y1), (r.x0, r.y1, r.x0, r.y0)]
    return np.array(S) if S else np.zeros((0, 4))

# les etiquetes d'unitat dels fulls O.3/O.4, situades al món (les mateixes que fa servir perimetres.py)
_src = open('scripts/canillo/perimetres.py').read().split('# 3. ompliment')[0]
_src = _src.replace("PDF, FITXES, SORTIDA = sys.argv[1:4]", "PDF, FITXES, SORTIDA = sys.argv[1], 'norma/canillo/fitxes.json', '/dev/null'")
_g = {'__name__': 'etiq'}
exec(_src, _g)
ETIQ, NORM = _g['etiq'], _g['norm']
print('etiquetes dels fulls:', len(ETIQ))

def etiquetes_fitxa(page):
    """les etiquetes d'unitat del plànol de la fitxa («UASUble 127b» → «SUBLE 127b»), amb el punt de la pàgina"""
    out = []
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ''.join(s_['text'] for s_ in l['spans']).strip()
            m = re.match(r'^UA\s*(SU(?:ble|BLE|NC)|PA|SUC)\s*-?\s*(.+)$', t)
            if not m or m.group(2).startswith('-'): continue
            tipus = {'SUBLE': 'SUBLE', 'SUNC': 'SUNC', 'PA': 'PA', 'SUC': 'SUC'}[m.group(1).upper()]
            n = NORM(f'{tipus} {m.group(2)}' if tipus != 'PA' else f'PA-{m.group(2)}', 0)
            if n and n in ETIQ:
                x0, y0, x1, y1 = l['bbox']; out.append((n, np.array([(x0 + x1) / 2, (y0 + y1) / 2])))
    return out

def semblanca2(P, Q):
    M2, t = umeyama(P * np.array([1, -1]), Q); return M2 @ np.diag([1, -1]), t

def georef(page, escala, punt_pagina, aprox):
    """M, t (pàgina → Web Mercator): parells d'etiquetes comunes amb els fulls (RANSAC) i ICP del dibuix"""
    L = etiquetes_fitxa(page)
    if len(L) < 2: return None
    millor = None
    for i in range(len(L)):
        for j in range(i + 1, len(L)):
            (na, pa), (nb, pb) = L[i], L[j]
            if na == nb or np.linalg.norm(pa - pb) < 20: continue
            for qa in ETIQ[na][:6]:
                for qb in ETIQ[nb][:6]:
                    qa_, qb_ = qa[1], qb[1]
                    if np.linalg.norm(qa_ - aprox) > 3000: continue
                    M, t = semblanca2(np.array([pa, pb]), np.array([qa_, qb_]))
                    sc = math.sqrt(abs(np.linalg.det(M)))
                    if not (0.6 < sc / (escala * K) < 3.5): continue
                    # inliers: les altres etiquetes cauen a prop d'una posició seva als fulls
                    inl = []
                    for n, p in L:
                        w = M @ p + t
                        d = min(np.linalg.norm(q[1] - w) for q in ETIQ[n])
                        if d < 25: inl.append((p, min(ETIQ[n], key=lambda q: np.linalg.norm(q[1] - w))[1]))
                    if not millor or len(inl) > len(millor[0]): millor = (inl, M, t)
    if not millor or len(millor[0]) < 3: return None
    inl, M, t = millor
    M, t = semblanca2(np.array([a for a, _ in inl]), np.array([b for _, b in inl]))
    V = densifica(traços(page, lambda x: col(x.get('color')) in GRISOS), 0.4)
    for lim in [15, 8, 4, 2, 1]:
        for _ in range(4):
            W = V @ M.T + t; dd, j = arbreB.query(W); kk = dd < lim
            if kk.sum() < 80: break
            M, t = semblanca2(V[kk], RB[j[kk]])
    dd, _ = arbreB.query(V @ M.T + t)
    frac = float((dd < 0.5).mean())
    if PROVA: print(f'        {len(inl)} etiquetes comunes · escala ×{math.sqrt(abs(np.linalg.det(M))) / (escala * K):.3f} · encaix {frac:.0%} a <0,5 m')
    return (M, t, frac, float(np.median(dd)))

def regio_ressaltat(page, punt):
    """la peça d'emplenament (del color que hi ha sota l'etiqueta) que conté l'etiqueta, i les seves veïnes del mateix color"""
    sota = [x for x in page.get_drawings() if x.get('fill') and x['rect'].contains(punt)]
    cols = collections.Counter(col(x['fill']) for x in sota if x['rect'].width * x['rect'].height < 4e4)
    out = []
    for c, _ in cols.most_common(3):
        if c in ((1.0, 1.0, 1.0),): continue
        Z = 4
        im = np.zeros((int(page.rect.height * Z) + 2, int(page.rect.width * Z) + 2), np.uint8)
        for x in page.get_drawings():
            if col(x.get('fill')) != c: continue
            for it in x['items']:
                pass
            pts = []
            for it in x['items']:
                if it[0] == 'l': pts += [(it[1].x, it[1].y), (it[2].x, it[2].y)]
                elif it[0] == 'c': pts += [(it[1].x, it[1].y), (it[2].x, it[2].y), (it[3].x, it[3].y), (it[4].x, it[4].y)]
                elif it[0] == 're': r = it[1]; pts += [(r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1)]
                elif it[0] == 'qu': q = it[1]; pts += [(q.ul.x, q.ul.y), (q.ur.x, q.ur.y), (q.lr.x, q.lr.y), (q.ll.x, q.ll.y)]
            if len(pts) >= 3: cv2.fillPoly(im, [(np.array(pts) * Z).astype(np.int32)], 255)
        # el ressaltat ve a trossos (cada parcel·la és un polígon, i les línies hi fan esquerdes): es tanquen
        # les esquerdes d'uns 2 pt i s'omplen els forats
        im = cv2.morphologyEx(im, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
        cs0, _ = cv2.findContours(im, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        im = np.zeros_like(im); cv2.drawContours(im, cs0, -1, 255, -1)
        n, lab = cv2.connectedComponents(im)
        sx, sy = int(punt.x * Z), int(punt.y * Z)
        l = lab[sy, sx] if 0 <= sy < lab.shape[0] and 0 <= sx < lab.shape[1] else 0
        if not l: continue
        reg = (lab == l).astype(np.uint8) * 255
        cs, _ = cv2.findContours(reg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        out.append(('ressaltat ' + str(c), [cc.reshape(-1, 2) / Z for cc in cs if cv2.contourArea(cc) > 30 * Z * Z]))
    return out

def regio_limits(page, punt):
    """ompliment entre els límits d'unitat del plànol de la fitxa, des de l'etiqueta"""
    Z = 4
    im = np.zeros((int(page.rect.height * Z) + 2, int(page.rect.width * Z) + 2), np.uint8)
    for x0, y0, x1, y1 in traços(page, lambda x: col(x.get('color')) in LIMITS or col(x.get('fill')) in LIMITS):
        cv2.line(im, (int(x0 * Z), int(y0 * Z)), (int(x1 * Z), int(y1 * Z)), 255, 2)
    im = cv2.morphologyEx(im, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    sx, sy = int(punt.x * Z), int(punt.y * Z)
    if im[sy, sx]:
        ys, xs = np.nonzero(im[sy - 10:sy + 11, sx - 10:sx + 11] == 0)
        if not len(ys): return []
        sy, sx = sy - 10 + ys[0], sx - 10 + xs[0]
    msk = np.zeros((im.shape[0] + 2, im.shape[1] + 2), np.uint8)
    cv2.floodFill(im.copy(), msk, (sx, sy), 128, flags=4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY)
    reg = msk[1:-1, 1:-1]
    if reg[0, :].any() or reg[-1, :].any() or reg[:, 0].any() or reg[:, -1].any(): return []
    reg = cv2.dilate(reg, np.ones((5, 5), np.uint8))
    cs, _ = cv2.findContours(reg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    return [('límits', [cc.reshape(-1, 2) / Z for cc in cs if cv2.contourArea(cc) > 30 * Z * Z])]

def etiqueta(page, f):
    """on és el nom de la unitat al plànol de la fitxa («UASUble 2», «UASUble 120a», «UASUNC C8»…): totes les peces"""
    codi = re.sub(r'^(SUBLE|SUNC|SUC|PA-?)\s*', '', f['nom']).strip().replace(' ', '')
    rx = re.compile(r'^UA\s*SU(?:ble|BLE|NC)?\s*-?\s*' + re.escape(codi) + r'([a-z]?)$', re.I)
    cands = []
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ''.join(s['text'] for s in l['spans']).strip()
            m = rx.match(t)
            if m:
                x0, y0, x1, y1 = l['bbox']; cands.append(pymupdf.Point((x0 + x1) / 2, (y0 + y1) / 2))
    return cands

per_nom = {f['nom']: f for f in fitxes}
antic_per = collections.defaultdict(list)
for a in antics: antic_per[a['properties']['fitxa']].append(np.array([merc(*c) for c in a['geometry']['coordinates'][0]]))

feats_nous, informe = {}, []
for f in fitxes:
    if PROVA and f['id'] not in PROVA: continue
    if not f.get('planol') or f['cls'] not in ('SUBLE', 'SUNC'): continue
    page = doc[f['planol'] - 1]
    m = re.search(r'E\.\s*1\s*/\s*([\d.]+)', page.get_text())
    if not m: informe.append((f['nom'], 'sense escala')); continue
    escala = float(m.group(1).replace('.', ''))
    labs = etiqueta(page, f)
    if not labs: informe.append((f['nom'], 'sense etiqueta al plànol de la fitxa')); continue
    if f['nom'] not in antic_per: informe.append((f['nom'], 'sense posició aproximada')); continue
    aprox = np.vstack(antic_per[f['nom']]).mean(0)
    g = None
    for punt in labs[:3]:
        r = georef(page, escala, np.array([punt.x, punt.y]), aprox)
        if r and (not g or r[2] > g[0][2]): g = (r, punt)
    # prou etiquetes comunes ja són una prova de la posició; l'encaix del dibuix confirma l'escala i el gir
    if not g or g[0][2] < 0.05: informe.append((f['nom'], f'no s\'ha pogut situar (encaix {g[0][2] if g else 0:.0%})')); continue
    (M, t, frac, med), punt = g
    sup = f.get('superficie_m2')
    opcions = []
    for fn in (regio_ressaltat, regio_limits):
        per_tipus = collections.defaultdict(list)
        for p_ in labs:
            for nom_op, peces in fn(page, p_):
                per_tipus[nom_op.split(' (')[0] if nom_op.startswith('ressaltat') else nom_op] += peces
        for k, v in per_tipus.items():
            # peces repetides (dues etiquetes a la mateixa peça): fora
            uniq = []
            for P in v:
                if not any(abs(cv2.contourArea(P.astype(np.float32)) - cv2.contourArea(Q.astype(np.float32))) < 1 and np.allclose(P.mean(0), Q.mean(0), atol=0.5) for Q in uniq): uniq.append(P)
            opcions.append((k, uniq))
    millor = None
    for nom_op, peces in opcions:
        if not peces: continue
        W = [P @ M.T + t for P in peces]
        a = sum(area_real(w) for w in W)
        d = abs(a / sup - 1) if sup else 0
        print(f'     {f["nom"]}: {nom_op} {len(W)} peces {a:,.0f} m² ({(a / sup - 1) * 100 if sup else 0:+.0f} %)') if PROVA else None
        if not millor or d < millor[0]: millor = (d, nom_op, W, a)
    if not millor: informe.append((f['nom'], f'cap regió (encaix {frac:.0%})')); continue
    d, nom_op, W, a = millor
    feats_nous[f['nom']] = (W, a, nom_op, frac, med, escala)
    informe.append((f['nom'], f'{len(W)} peça(es) · {a:,.0f} m² · fitxa {sup or 0:,.0f} m² · {(a / sup - 1) * 100 if sup else 0:+.1f} % · {nom_op} · encaix BTA {frac:.0%} ({med:.1f} m)'))

for n, r in informe: print(f'  {n:16s} {r}')
bons = sum(1 for n, (W, a, *_) in feats_nous.items() if per_nom[n].get('superficie_m2') and abs(a / per_nom[n]['superficie_m2'] - 1) < 0.05)
print(f'{len(feats_nous)} unitats refetes · {bons} a menys d\'un 5 % de la fitxa')
if PROVA and '--sortida' in sys.argv: SORTIDA = sys.argv[sys.argv.index('--sortida') + 1]; PROVA = None
if not PROVA:
    feats = [a for a in antics if a['properties']['fitxa'] not in feats_nous]
    for n, (W, a, nom_op, frac, med, escala) in feats_nous.items():
        sup = per_nom[n].get('superficie_m2')
        for w in W:
            w2 = cv2.approxPolyDP(((w - w.min(0)) / 0.5).astype(np.float32).reshape(-1, 1, 2), 1.2, True).reshape(-1, 2) * 0.5 + w.min(0)
            ll = [list(to4326.transform(x, y)) for x, y in w2]; ll.append(ll[0])
            feats.append({'type': 'Feature', 'properties': {'etiqueta': n, 'fitxa': n, 'subunitat': None, 'full': per_nom[n]['planol'], 'peces': len(W),
                          'superficie_dibuix': round(area_real(w2), 1), 'superficie_fitxa': sup,
                          'diferencia_pct': round((a / sup - 1) * 100, 2) if sup else None, 'font': 'plànol de la fitxa · ' + nom_op,
                          'encaix_bta': round(frac, 2), 'escala_planol': escala}, 'geometry': {'type': 'Polygon', 'coordinates': [ll]}})
    json.dump({'type': 'FeatureCollection', 'features': feats}, open(SORTIDA, 'w'), ensure_ascii=False)
    print(len(feats), 'recintes a', SORTIDA)
