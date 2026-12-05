# -*- coding: utf-8 -*-
"""La Massana: el perímetre de cada unitat d'actuació a partir del plànol de la SEVA fitxa (05a SUC, 05b SUNC, 05c SUBLE).

Les fitxes són pàgines escanejades (A4 a 300 ppp). El plànol de cada fitxa mostra la unitat amb els colors del plànol
de qualificació i un contorn negre gruixut; la resta surt esvaïda. L'escala és la del text del plànol («E 1:2.500»).
Per a cada fitxa:
  1. l'escala, per OCR del text del plànol;
  2. on és, aproximadament: l'etiqueta de la unitat als fulls del plànol 03 (scripts/massana/perimetres.py,
     data/massana/georef.json); si no s'hi ha llegit, es busca a tota la parròquia;
  3. la posició exacta: correlació de les línies primes del plànol (edificis, parcel·les) amb el cadastre del Comú i,
     després, afinament per trossos (només desplaçament; el gir i l'escala són els de la projecció del plànol);
  4. la unitat: la zona tancada pel contorn negre gruixut (les línies que resisteixen una obertura morfològica);
  5. es passa al món (Web Mercator → lon/lat) i es compara amb la superfície de la fitxa.

    python3 scripts/massana/perimetres-fitxa.py SUC.pdf SUNC.pdf SUBLE.pdf data/massana/etiquetes03.json data/massana/recintes.geojson --p07 07_PLANOLS.pdf [--prova NOM…]

Cal  pip install pymupdf opencv-python-headless numpy shapely pyproj (i tesseract).
"""
import io, json, math, os, re, subprocess, sys, tempfile
import numpy as np, cv2, pymupdf
from shapely.geometry import Polygon, mapping
from shapely.ops import unary_union
from shapely import transform as shp_transform
from pyproj import Transformer

SUC, SUNC, SUBLE, ETIQ, SORTIDA = sys.argv[1:6]
P07 = sys.argv[sys.argv.index('--p07') + 1] if '--p07' in sys.argv else None
PROVA = [a for a in sys.argv[sys.argv.index('--prova') + 1:] if not a.startswith('--')] if '--prova' in sys.argv else None
DEBUG = os.environ.get('DBG')
ARREL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
R = 6378137
merc = lambda lon, lat: (R * math.radians(lon), R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))
to4326 = Transformer.from_crs('EPSG:3857', 'EPSG:4326', always_xy=True)
KM = 1 / math.cos(math.radians(42.55))           # Web Mercator per metre
GIR = math.radians(0.52)                         # gir de la projecció del plànol respecte de Web Mercator (data/massana/georef.json)
ROT = np.array([[math.cos(GIR), -math.sin(GIR)], [math.sin(GIR), math.cos(GIR)]])
TMP = tempfile.mkdtemp()
GRIS = int(os.environ.get('GRIS', 110)); OBERT = int(os.environ.get('OBERT', 4))

fitxes = json.load(open(os.path.join(ARREL, 'norma', 'massana', 'fitxes.json'), encoding='utf-8'))
e06 = json.load(open(os.path.join(ARREL, 'norma', 'massana', 'edificabilitat.json'), encoding='utf-8'))
docs = {'SUC': pymupdf.open(SUC), 'SUNC': pymupdf.open(SUNC), 'SUBLE': pymupdf.open(SUBLE)}
etiq = {}
for e in json.load(open(ETIQ)): etiq.setdefault(e['nom'], []).append((e['x'], e['y']))

# ------------------------------------------------------------------ el cadastre, rasteritzable per finestres
segs = []
for capa in ('edificis', 'parcelles'):
    G = json.load(open(os.path.join(ARREL, 'data', 'massana', 'cadastre', f'{capa}.geojson')))
    for ft in G['features']:
        g = ft['geometry']; ps = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
        for P in ps:
            for ring in P: segs.append(np.array([merc(*c[:2]) for c in ring]))
BB = np.array([[s[:, 0].min(), s[:, 1].min(), s[:, 0].max(), s[:, 1].max()] for s in segs])
EXT = (BB[:, 0].min() - 500, BB[:, 1].min() - 500, BB[:, 2].max() + 500, BB[:, 3].max() + 500)


def raster(x0, y1, w, h, res):
    im = np.zeros((h, w), np.uint8)
    for i in np.nonzero((BB[:, 2] > x0) & (BB[:, 0] < x0 + w * res) & (BB[:, 3] > y1 - h * res) & (BB[:, 1] < y1))[0]:
        s = segs[i]; cv2.polylines(im, [np.c_[(s[:, 0] - x0) / res, (y1 - s[:, 1]) / res].astype(np.int32)], True, 255, 1)
    return cv2.GaussianBlur(im, (5, 5), 0).astype(np.float32)


# ------------------------------------------------------------------ el mosaic del plànol 03 (mateix dibuix que les fitxes)
GEO = json.load(open(os.path.join(ARREL, 'data', 'massana', 'georef.json')))['fulls']
D07 = pymupdf.open(P07) if P07 else None
_fulls = {}
RED07 = 4                                          # els fulls es guarden reduïts 4× (0,68 m/px)


def full07(pg):
    if pg not in _fulls:
        p = D07[int(pg) - 1]; pm = pymupdf.Pixmap(D07, p.get_images(full=True)[0][0])
        a = np.frombuffer(pm.samples, np.uint8).reshape(pm.h, pm.w, pm.n)[..., :3]
        g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY); g[int(g.shape[0] * 0.865):] = 255
        _fulls[pg] = cv2.resize(g, (g.shape[1] // RED07, g.shape[0] // RED07), interpolation=cv2.INTER_AREA)
    return _fulls[pg]


def vores(g):
    e = cv2.Canny(g, 30, 90)
    return cv2.GaussianBlur(cv2.dilate(e, np.ones((2, 2), np.uint8)).astype(np.float32), (5, 5), 0)


def mosaic(x0, y1, w, h, res):
    """les vores del plànol 03 en una finestra de Web Mercator (x0, y1 = cantonada de dalt a l'esquerra)"""
    out = np.zeros((h, w), np.float32); hi = False
    for pg, G_ in GEO.items():
        M_, t_ = np.array(G_['M']), np.array(G_['t'])
        Wf, Hf = 9933, int(7015 * 0.865)
        cant = np.array([[0, 0], [Wf, 0], [0, -Hf], [Wf, -Hf]]) @ M_.T + t_
        if cant[:, 0].max() < x0 or cant[:, 0].min() > x0 + w * res or cant[:, 1].max() < y1 - h * res or cant[:, 1].min() > y1: continue
        # finestra (i, j) → merc (x0 + i·res, y1 − j·res) → u = M⁻¹(merc − t) → imatge (u0, −u1)/RED07
        Mi = np.linalg.inv(M_)
        L = Mi @ np.array([[res, 0], [0, -res]]); c = Mi @ (np.array([x0, y1]) - t_)
        L = np.array([[1, 0], [0, -1]]) @ L / RED07; c = np.array([c[0], -c[1]]) / RED07
        A = np.c_[L, c]
        g = full07(pg)
        warp = cv2.warpAffine(g, A, (w, h), flags=cv2.WARP_INVERSE_MAP | cv2.INTER_AREA, borderValue=255)
        valid = cv2.warpAffine(np.ones((int(g.shape[0] * 0.865), g.shape[1]), np.uint8), A, (w, h), flags=cv2.WARP_INVERSE_MAP | cv2.INTER_NEAREST, borderValue=0)
        valid = cv2.erode(valid, np.ones((7, 7), np.uint8))
        if not valid.any(): continue
        out = np.maximum(out, vores(warp) * valid); hi = True
    return out if hi else None


def REF(x0, y1, w, h, res):
    r = mosaic(x0, y1, w, h, res) if D07 else None
    return r if r is not None else raster(x0, y1, w, h, res)


_global = {}


def aproxima(lin, mpx):
    """sense etiqueta: on és el plànol a tota la parròquia (mosaic a 4 m/px, calculat un sol cop, escala impresa)"""
    RES = 4.0
    if 'ref' not in _global:
        x0, y1 = EXT[0], EXT[3]; w, h = int((EXT[2] - EXT[0]) / RES), int((EXT[3] - EXT[1]) / RES)
        _global['ref'] = (REF(x0, y1, w, h, RES), x0, y1)
    ref, x0, y1 = _global['ref']
    sc = mpx * KM / RES
    tp = cv2.GaussianBlur(cv2.resize(lin, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA).astype(np.float32), (3, 3), 0)
    r = cv2.matchTemplate(ref, tp, cv2.TM_CCOEFF_NORMED)
    cands = []
    for _ in range(5):                                         # els cinc millors pics, separats
        _, mx, _, loc = cv2.minMaxLoc(r)
        t = np.array([x0 + loc[0] * RES, y1 - loc[1] * RES])
        cands.append(tuple(t + mpx * KM * ROT @ np.array([lin.shape[1] / 2, -lin.shape[0] / 2])))
        cv2.circle(r, loc, 60, -1, -1)
    return cands


def escala(im):
    """«E 1:2.500» del peu del plànol"""
    H, W = im.shape[:2]
    for zona in ((0, int(H * .80), int(W * .45), H), (0, int(H * .7), W, H)):
        c = im[zona[1]:zona[3], zona[0]:zona[2]]
        f = os.path.join(TMP, 'e.png'); cv2.imwrite(f, c)
        o = subprocess.run(['tesseract', f, '-', '--psm', '6'], capture_output=True, text=True,
                           env={**os.environ, 'OMP_THREAD_LIMIT': '1'}).stdout
        m = re.search(r'1\s*[:.]\s*(\d{1,2})[.,]?(\d{3})', o)
        if m: return int(m.group(1) + m.group(2))
    return None


def linies(im):
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    return ((hsv[..., 1] < 40) & (hsv[..., 2] < 205)).astype(np.uint8) * 255


def situa(lin, mpx0, aprox, ref_fn=None):
    """posició (t) de la cantonada de dalt a l'esquerra del plànol i escala real: correlació gruixuda (provant escales
    al voltant de la nominal, perquè la impressió de la fitxa no sempre és exacta) i afinament per trossos"""
    RES = 2.0
    millor = None
    for fe in (1.0, 0.97, 1.03, 0.94, 1.06, 0.91, 1.09, 0.88, 1.12):
        mpx = mpx0 * fe
        sc = mpx * KM / RES
        tp = cv2.GaussianBlur(cv2.resize(lin, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA).astype(np.float32), (5, 5), 0)
        if aprox is not None:
            cx, cy = aprox; WIN = 500 + max(tp.shape) * RES / 2
            x0, y1 = cx - WIN, cy + WIN; w = h = int(2 * WIN / RES)
        else:
            x0, y1 = EXT[0], EXT[3]; w, h = int((EXT[2] - EXT[0]) / RES), int((EXT[3] - EXT[1]) / RES)
        ref = (ref_fn or REF)(x0, y1, w, h, RES)
        if ref.shape[0] <= tp.shape[0] or ref.shape[1] <= tp.shape[1]: continue
        r = cv2.matchTemplate(ref, tp, cv2.TM_CCOEFF_NORMED)
        _, mx, _, loc = cv2.minMaxLoc(r); r2 = r.copy(); cv2.circle(r2, loc, 25, -1, -1); mx2 = r2.max()
        conf = mx / max(mx2, 1e-6)
        cand = (mx, conf, mpx, np.array([x0 + loc[0] * RES, y1 - loc[1] * RES]))
        if fe == 1.0: nominal = cand
        if millor is None or mx > millor[0]: millor = cand
        if aprox is None and fe == 1.0 and conf > 1.4: break          # a tota la parròquia és car: n'hi ha prou amb la nominal si és clara
    if millor is None: return None, 0, mpx0
    if 'nominal' in locals() and nominal[0] >= 0.9 * millor[0]: millor = nominal      # l'escala impresa, si no n'hi ha una de clarament millor
    _, conf, mpx, t = millor
    M = mpx * KM * ROT
    # afinament per trossos (0,6 m/px, ±40 m)
    RES2, P_, WIN2 = 0.6, 900, 40
    H, W = lin.shape
    for _ in range(2):
        D = []
        for py in range(0, H - P_ + 1, P_ // 2):
            for px in range(0, W - P_ + 1, P_ // 2):
                pat = lin[py:py + P_, px:px + P_]
                if (pat > 0).mean() < 0.004: continue
                s2 = mpx * KM / RES2
                tq = cv2.GaussianBlur(cv2.resize(pat, None, fx=s2, fy=s2, interpolation=cv2.INTER_AREA).astype(np.float32), (5, 5), 0)
                c0 = M @ np.array([px, -py]) + t
                ww, hh = tq.shape[1] + int(2 * WIN2 / RES2), tq.shape[0] + int(2 * WIN2 / RES2)
                rf = (ref_fn or REF)(c0[0] - WIN2, c0[1] + WIN2, ww, hh, RES2)
                if rf.max() == 0: continue
                rr = cv2.matchTemplate(rf, tq, cv2.TM_CCOEFF_NORMED); _, m1, _, l1 = cv2.minMaxLoc(rr)
                rr2 = rr.copy(); cv2.circle(rr2, l1, 12, -1, -1); m2 = rr2.max()
                if m1 < 0.12 or m1 / max(m2, 1e-6) < 1.15: continue
                D.append((l1[0] * RES2 - WIN2, -(l1[1] * RES2 - WIN2)))
        if len(D) < 2: break
        D = np.array(D); dmed = np.median(D, 0); res = np.hypot(*(D - dmed).T)
        D = D[res < max(5, np.median(res) * 2.5)]; t = t + np.median(D, 0)
        conf = max(conf, 1 + len(D) / 10)
    return t, conf, mpx


def unitat(im, mpx, sup):
    """la unitat: fora de la unitat el plànol és esvaït (gris clar), de manera que totes les línies fosques són de la
    unitat (el contorn i l'interior). S'omple des de la vora (només des dels punts esvaïts) entre les línies fosques i el
    marc; el que no s'hi arriba és la unitat. Els traços es tanquen amb un tancament morfològic adaptatiu: el més petit
    que dona una superfície entre 0,6 i 1,5 vegades la de la fitxa."""
    H, W = im.shape[:2]
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    g0 = ((hsv[..., 2] < 140) & (hsv[..., 1] < 90)).astype(np.uint8)
    g0[int(H * .80):, :int(W * .45)] = 0                       # la rosa dels vents i l'escala
    g0[:10, :] = 0; g0[-10:, :] = 0; g0[:, :10] = 0; g0[:, -10:] = 0
    esv = (hsv[..., 1] < 16) & (hsv[..., 2] > 200) & (hsv[..., 2] <= 251)
    pts = [(x, y) for x in range(20, W - 20, 25) for y in (20, H - 21)] + [(x, y) for y in range(20, H - 20, 25) for x in (20, W - 21)]
    millor = None
    for k in (11, 17, 25, 35, 51):
        g = cv2.morphologyEx(g0, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        cv2.rectangle(g, (12, 12), (W - 13, H - 13), 1, 3)
        ff = (1 - g).copy(); msk = np.zeros((H + 2, W + 2), np.uint8)
        for x, y in pts:
            if ff[y, x] == 1 and esv[max(0, y - 3):y + 4, max(0, x - 3):x + 4].mean() > 0.8: cv2.floodFill(ff, msk, (x, y), 2)
        ff[:16, :] = 2; ff[-16:, :] = 2; ff[:, :16] = 2; ff[:, -16:] = 2
        dins = cv2.morphologyEx((ff != 2).astype(np.uint8), cv2.MORPH_OPEN, np.ones((15, 15), np.uint8))
        area = dins.sum() * mpx ** 2
        rel = area / sup if sup else 1
        if millor is None or abs(math.log(max(rel, 1e-3))) < abs(math.log(max(millor[0], 1e-3))): millor = (rel, k, dins)
        if sup and 0.6 <= rel <= 1.5: millor = (rel, k, dins); break
        if not sup and k >= 17: break
    rel, k, dins = millor
    # segon mètode: el fons de fora només s'estén pels píxels esvaïts (clars i gairebé sense color), de manera que no
    # entra dins la unitat encara que el contorn tingui forats; es queden les peces amb línies fosques a dins
    S_ = cv2.blur(hsv[..., 1].astype(np.float32), (9, 9)); V_ = cv2.blur(hsv[..., 2].astype(np.float32), (9, 9))
    viu = ((S_ > 18) | (V_ < 190)).astype(np.uint8)
    bar = (cv2.morphologyEx(g0, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))) | viu).astype(np.uint8)
    cv2.rectangle(bar, (12, 12), (W - 13, H - 13), 1, 3)
    ff = (1 - bar).copy(); msk = np.zeros((H + 2, W + 2), np.uint8)
    for x, y in pts:
        if ff[y, x] == 1 and esv[max(0, y - 3):y + 4, max(0, x - 3):x + 4].mean() > 0.8: cv2.floodFill(ff, msk, (x, y), 2)
    d2 = 1 - cv2.dilate((ff == 2).astype(np.uint8), np.ones((5, 5), np.uint8))
    d2[:16, :] = 0; d2[-16:, :] = 0; d2[:, :16] = 0; d2[:, -16:] = 0
    d2 = cv2.morphologyEx(d2, cv2.MORPH_OPEN, np.ones((15, 15), np.uint8))
    n_, lab, st, _ = cv2.connectedComponentsWithStats(d2)
    d2b = np.zeros_like(d2)
    for i in range(1, n_):
        if st[i, 4] >= 4000 and g0[lab == i].mean() > 0.003: d2b[lab == i] = 1
    rel2 = d2b.sum() * mpx ** 2 / sup if sup else None
    if sup and d2b.any() and abs(math.log(max(rel2, 1e-3))) < abs(math.log(max(rel, 1e-3))): dins, k = d2b, 'esvaït'
    cs, _ = cv2.findContours(dins, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return [c[:, 0, :] for c in cs if cv2.contourArea(c) > 4000 and min(cv2.boundingRect(c)[2:]) > 60], k


CAU = os.environ.get('CAU')                     # memòria cau de la posició de cada fitxa (t, mpx, confiança)
cau = json.load(open(CAU)) if CAU and os.path.exists(CAU) else {}
feats, informe = [], []
for f in fitxes:
    if PROVA and f['nom'] not in PROVA: continue
    d = docs[f['cls']]; p = d[f['pagina'] - 1]
    pm = pymupdf.Pixmap(d, p.get_images(full=True)[0][0])
    pag = cv2.cvtColor(np.frombuffer(pm.samples, np.uint8).reshape(pm.h, pm.w, pm.n)[..., :3].copy(), cv2.COLOR_RGB2BGR)
    Hp, Wp = pag.shape[:2]
    x0, y0 = int(Wp * .025), int(Hp * .1135)
    im = pag[y0:int(Hp * .745), x0:int(Wp * .975)]
    e = escala(im)
    sup = f.get('superficie_m2') or (e06.get(f['nom']) or {}).get('total')
    if not e:
        informe.append((f['nom'], 'sense escala')); print(f['nom'], 'sense escala', flush=True); continue
    mpx = 25.4e-3 / 300 * e                                      # metres per píxel de la fitxa
    lin = linies(im) if not D07 else cv2.Canny(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), 30, 90)
    lin[int(im.shape[0] * .80):, :int(im.shape[1] * .45)] = 0
    pos = etiq.get(f['nom'])
    if f['nom'] in cau:
        t, mpx, conf = np.array(cau[f['nom']]['t']), cau[f['nom']]['mpx'], cau[f['nom']]['conf']
    else:
        grups = []
        for x, y in (pos or []):
            for grup in grups:
                if math.hypot(x - grup[0][0], y - grup[0][1]) < 300: grup.append((x, y)); break
            else: grups.append([(x, y)])
        candidats = [tuple(np.mean(g_, 0)) for g_ in grups] or aproxima(lin, mpx)
        mpx0 = mpx; res_s = []
        for ap in candidats: res_s.append(situa(lin, mpx0, ap))
        if max((r[1] for r in res_s if r[0] is not None), default=0) < 1.5:
            # poca confiança amb el plànol 03: també amb el cadastre (les línies primes de la fitxa)
            lin2 = linies(im); lin2[int(im.shape[0] * .80):, :int(im.shape[1] * .45)] = 0
            for ap in candidats: res_s.append(situa(lin2, mpx0, ap, raster))
        t, conf, mpx = max(res_s, key=lambda r: r[1] if r[0] is not None else -1)

        if t is not None and CAU:
            cau[f['nom']] = {'t': [float(v) for v in t], 'mpx': float(mpx), 'conf': float(conf)}; json.dump(cau, open(CAU, 'w'))
    if t is None:
        informe.append((f['nom'], 'no situada')); continue
    M = mpx * KM * ROT
    pols = []
    conts, ktanc = unitat(im, mpx, sup)
    for c in conts:
        u = np.c_[c[:, 0], -c[:, 1]].astype(float) @ M.T + t
        pols.append(Polygon(u).buffer(0))
    if not pols:
        informe.append((f['nom'], 'sense contorn')); print(f['nom'], 'sense contorn', flush=True); continue
    g = unary_union(pols)
    sdib = g.area / KM ** 2
    rel = sdib / sup if sup else None
    # si l'etiqueta del plànol 03 no cau dins, o la superfície no quadra: dubtosa
    dins = any(g.buffer(30).contains(Polygon([(x - 1, y - 1), (x + 1, y - 1), (x + 1, y + 1)])) for x, y in (pos or []))
    # sense etiqueta al plànol 03 no hi ha cap comprovació independent de la posició: cal més confiança
    dubtosa = (rel is not None and not 0.7 < rel < 1.4) or (pos is not None and not dins) or conf < (1.3 if pos else 1.6)
    informe.append((f['nom'], e, round(sdib), sup, rel and round(rel, 2), round(conf, 2), 'etiqueta dins' if dins else ('sense etiqueta' if not pos else 'ETIQUETA FORA'), 'DUBTOSA' if dubtosa else 'ok'))
    print(*informe[-1], flush=True)
    gw = shp_transform(g.simplify(0.4), lambda xy: np.c_[to4326.transform(xy[:, 0], xy[:, 1])])
    feats.append({'type': 'Feature', 'properties': {'fitxa': f['nom'], 'superficie_dibuix': round(float(sdib), 1), 'superficie_fitxa': sup,
                  'escala': e, 'confianca': round(float(conf), 2), 'dubtosa': bool(dubtosa)}, 'geometry': mapping(gw)})
    if DEBUG:
        v = im.copy()
        for c in conts: cv2.polylines(v, [c.astype(np.int32)], True, (0, 0, 255), 4)
        Mi = np.linalg.inv(M)
        for i in np.nonzero((BB[:, 2] > t[0] - 100) & (BB[:, 0] < t[0] + 2000) & (BB[:, 3] > t[1] - 2000) & (BB[:, 1] < t[1] + 100))[0]:
            q = (segs[i] - t) @ Mi.T; cv2.polylines(v, [np.c_[q[:, 0], -q[:, 1]].astype(np.int32)], True, (0, 200, 0), 3)
        cv2.imwrite(os.path.join(DEBUG, f'u-{f["id"]}.png'), cv2.resize(v, (v.shape[1] // 3, v.shape[0] // 3)))

json.dump({'type': 'FeatureCollection', 'features': feats}, open(SORTIDA, 'w'))
ok = [i for i in informe if i[-1] == 'ok']
print(f'{len(feats)} unitats amb perímetre, {len(ok)} sense dubtes; sense perímetre: {[i[0] for i in informe if len(i) == 2]}')
