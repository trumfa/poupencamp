# -*- coding: utf-8 -*-
"""Ordino: el perímetre de cada unitat d'actuació, a partir del plànol de qualificació de la seva fitxa.

Darrere de cada fitxa del volum II hi ha un plànol de qualificació on la unitat surt ressaltada amb
el seu límit més gruixut (vermell PAU, taronja SUNC, blau SUBLE hàbitat urbà, verd SUBLE hàbitat rural),
i és l'única que hi surt així. El plànol porta el parcel·lari (línies blau fosc fines), que permet
situar-lo al mapa contra el cadastre del Comú:

  1. on és la unitat, aproximadament: les seves etiquetes als plànols índex (pàgines 6–13, situats amb
     scripts/ordino/georef.py);
  2. l'escala i la posició del plànol de la fitxa: correlació del parcel·lari a diverses escales al
     voltant d'aquest punt i, després, ICP amb les vores de les parcel·les del Comú;
  3. el perímetre: els traços ressaltats en una imatge (0,5 m/píxel), es tanquen els forats dels traços
     discontinus, s'omplen les zones tancades i se'n treu el contorn (cada peça, si n'hi ha diverses).

    python scripts/ordino/perimetres.py VOLII.pdf MODIFICACIO.pdf norma/ordino/fitxes.json data/ordino/recintes.geojson [--prova NOM...]
"""
import json, re, sys, math, collections
import numpy as np, cv2, pymupdf
from pyproj import Transformer
from scipy.spatial import cKDTree

VOL, MOD, FITXES, SORTIDA = sys.argv[1:5]
PROVA = sys.argv[sys.argv.index('--prova') + 1:] if '--prova' in sys.argv else None
R = 6378137
merc = lambda lon, lat: (R * math.radians(lon), R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))
to4326 = Transformer.from_crs('EPSG:3857', 'EPSG:4326', always_xy=True)
CAD = (0.0, 0.23, 0.59)
RESSALT = {(1.0, 0.0, 0.0), (0.97, 0.34, 0.18), (0.0, 0.39, 0.9), (0.0, 0.38, 0.28)}
PX = 0.5
K = 0.3528e-3 / math.cos(math.radians(42.57))       # m de Web Mercator per pt i per unitat d'escala

doc, docm = pymupdf.open(VOL), pymupdf.open(MOD)
G = json.load(open('data/ordino/georef.json'))
fitxes = json.load(open(FITXES)); per_nom = {f['nom']: f for f in fitxes}
col = lambda x: tuple(round(v, 2) for v in (x.get('color') or ()))

def segments(page, pred):
    S = []
    for x in page.get_drawings():
        if not pred(x): continue
        for it in x['items']:
            if it[0] == 'l': S.append((it[1].x, it[1].y, it[2].x, it[2].y))
            elif it[0] == 'c': S += [(it[1].x, it[1].y, it[2].x, it[2].y), (it[2].x, it[2].y, it[3].x, it[3].y), (it[3].x, it[3].y, it[4].x, it[4].y)]
            elif it[0] == 're':
                r = it[1]; S += [(r.x0, r.y0, r.x1, r.y0), (r.x1, r.y0, r.x1, r.y1), (r.x1, r.y1, r.x0, r.y1), (r.x0, r.y1, r.x0, r.y0)]
    return np.array(S) if S else np.zeros((0, 4))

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

# ------------------------------------------------------------ el cadastre del Comú
ref = []
for f in json.load(open('data/ordino/cadastre/parcelles.geojson'))['features']:
    g = f['geometry']
    for p in ([g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']):
        for an in p:
            a = np.array([merc(*c[:2]) for c in an]); ref.append(np.c_[a[:-1], a[1:]])
ref = np.vstack(ref); RP = densifica(ref, 1.0); arbre = cKDTree(RP)
RES = 2.0
BX0, BY0 = RP.min(0) - 2000; BX1, BY1 = RP.max(0) + 2000
rast = np.zeros((int((BY1 - BY0) / RES), int((BX1 - BX0) / RES)), np.uint8)
for x0, y0, x1, y1 in ref:
    cv2.line(rast, (int((x0 - BX0) / RES), int((BY1 - y0) / RES)), (int((x1 - BX0) / RES), int((BY1 - y1) / RES)), 255, 1)
rast = cv2.GaussianBlur(cv2.dilate(rast, np.ones((3, 3))), (0, 0), 1.5)

# ------------------------------------------------------------ on és cada unitat (plànols índex)
clau = lambda c: re.sub(r'^0+(?=\d)', '', c)
per_codi = {clau(f['codi']): f['nom'] for f in fitxes if f['cls'] in ('SUNC', 'SUBLE', 'SUC')}
pau = {f['codi']: f['nom'] for f in fitxes if f['cls'] == 'PAU'}
lloc = collections.defaultdict(list)
for pg, F in G['fulls'].items():
    M, t = np.array(F['M']), np.array(F['t']); p = doc[int(pg) - 1]
    for b in p.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                tx = s['text'].strip()
                n = per_codi.get(clau(tx)) if re.match(r'^\d{1,3}[A-Za-z]?$', tx) else None
                if n and s['size'] >= 3:
                    x0, y0, x1, y1 = s['bbox']; lloc[n].append(np.array([(x0 + x1) / 2, (y0 + y1) / 2]) @ M.T + t)
    for x in p.get_drawings():
        r = x['rect']
        if col(x) != (1.0, 0.0, 0.0) or not (5 < r.width < 16) or abs(r.width - r.height) > 1.5 or not any(it[0] == 'c' for it in x['items']): continue
        ll = [w for w in re.findall(r'\b[A-N]\b', p.get_textbox(r + (-1, -1, 1, 1))) if w in pau]
        if ll: lloc[pau[ll[-1]]].append(np.array([(r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2]) @ M.T + t)
print('unitats situades als plànols índex:', len(lloc))

def area_real(W):
    lat = math.radians(to4326.transform(*W.mean(0))[1])
    x, y = W[:, 0], W[:, 1]
    return abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))) / 2 * math.cos(lat) ** 2

ESCALES = [500, 750, 1000, 1250, 1500, 2000, 2500, 3000, 4000, 5000, 6000, 8000]
def gruix(page):
    """el gruix del parcel·lari d'aquest PDF (0,07 pt al volum II, 0,32 a la modificació): els altres gruixos van a la mateixa escala"""
    c = collections.Counter(round(x.get('width') or 0, 2) for x in page.get_drawings() if col(x) == CAD)
    return (c.most_common(1)[0][0] or 0.07) if c else 0.07

def situa(page, H, punts, gw):
    """M, t (pàgina → Web Mercator) del plànol de la fitxa"""
    S = segments(page, lambda x: col(x) == CAD and (x.get('width') or 0) < gw * 2)
    if len(S) < 100: return None, 'sense parcel·lari'
    hc = densifica(H, 1).mean(0)
    millor = {}
    # la posició aproximada: el centre de les etiquetes (si la unitat té trossos lluny, en prova cadascun)
    candidats = [np.mean(punts, 0)] + ([np.array(p) for p in punts[:6]] if len(punts) > 1 else [])
    for aprox in candidats:
        for e in ESCALES:
            s = e * K; f = s / RES
            w, h = int(page.rect.width * f) + 2, int(page.rect.height * f) + 2
            if w < 60 or w > 5000: continue
            tpl = np.zeros((h, w), np.uint8)
            for x0, y0, x1, y1 in S: cv2.line(tpl, (int(x0 * f), int(y0 * f)), (int(x1 * f), int(y1 * f)), 255, 1)
            tpl = cv2.GaussianBlur(cv2.dilate(tpl, np.ones((3, 3))), (0, 0), 1.5)
            cx = (aprox[0] - s * hc[0] - BX0) / RES; cy = (BY1 - (aprox[1] + s * hc[1])) / RES
            mg = 500 / RES
            xa, ya = int(max(0, cx - mg)), int(max(0, cy - mg))
            xb, yb = int(min(rast.shape[1], cx + mg + w)), int(min(rast.shape[0], cy + mg + h))
            win = rast[ya:yb, xa:xb]
            if win.shape[0] <= h or win.shape[1] <= w: continue
            r = cv2.matchTemplate(win, tpl, cv2.TM_CCORR_NORMED)
            _, mv, _, ml = cv2.minMaxLoc(r)
            if e not in millor or mv > millor[e][0]: millor[e] = (mv, e, (xa + ml[0]) * RES + BX0, BY1 - (ya + ml[1]) * RES)
    if not millor: return None, 'no s\'ha pogut situar'
    # les plantilles petites (escales grans) treuen correlacions altes per casualitat: es fa l'ICP a les
    # quatre millors escales i es queda la que més parcel·les fa coincidir
    V = densifica(S, 0.5)
    resultat = None
    for mv, e, tx, ty in sorted(millor.values(), reverse=True)[:4]:
        M = np.array([[e * K, 0], [0, -e * K]]); t = np.array([tx, ty])
        for lim in [30, 18, 10, 6, 4, 3]:
            for _ in range(5):
                W = V @ M.T + t; dd, j = arbre.query(W); k = dd < lim
                if k.sum() < 50: break
                M2, t = umeyama(V[k] * np.array([1, -1]), RP[j[k]]); M = M2 @ np.diag([1, -1])
        dd, _ = arbre.query(V @ M.T + t)
        frac = float((dd < 3).mean())
        if not resultat or frac > resultat[5]:
            resultat = (M, t, e, mv, float(np.median(dd[dd < 3])) if (dd < 3).any() else 99, frac)
    return resultat, None

def situa_global(page, H, punts, gw):
    """com situa(), però sense saber on és: es prova l'escala 1:4.000 (la de gairebé tots els plànols)
    sobre tot el ràster i, després, l'ICP"""
    S = segments(page, lambda x: col(x) == CAD and (x.get('width') or 0) < gw * 2)
    if len(S) < 100: return None, 'sense parcel·lari'
    millor = None
    for e in (4000, 5000, 3000):
        s = e * K; f = s / (RES * 2)
        tpl = np.zeros((int(page.rect.height * f) + 2, int(page.rect.width * f) + 2), np.uint8)
        for x0, y0, x1, y1 in S: cv2.line(tpl, (int(x0 * f), int(y0 * f)), (int(x1 * f), int(y1 * f)), 255, 1)
        petit = cv2.resize(rast, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        r = cv2.matchTemplate(petit, cv2.GaussianBlur(tpl, (0, 0), 1), cv2.TM_CCORR_NORMED)
        _, mv, _, ml = cv2.minMaxLoc(r)
        if not millor or mv > millor[0]: millor = (mv, e, ml[0] * RES * 2 + BX0, BY1 - ml[1] * RES * 2)
    mv, e, tx, ty = millor
    hc = densifica(H, 1).mean(0)
    return situa(page, H, [np.array([tx + e * K * hc[0], ty - e * K * hc[1]])], gw)

def poligons(W, gruix_m, tanca_m):
    """peces tancades formades pels traços ressaltats (ja en coordenades del món)"""
    x0, y0 = W[:, [0, 2]].min() - 60, W[:, [1, 3]].min() - 60
    x1, y1 = W[:, [0, 2]].max() + 60, W[:, [1, 3]].max() + 60
    n, m = int((x1 - x0) / PX), int((y1 - y0) / PX)
    if n * m > 9e7: return []
    im = np.zeros((m, n), np.uint8)
    g = max(1, int(gruix_m / PX))
    for a, b, c, d in W:
        cv2.line(im, (int((a - x0) / PX), int((y1 - b) / PX)), (int((c - x0) / PX), int((y1 - d) / PX)), 255, g)
    k = max(3, int(tanca_m / PX) | 1)
    im = cv2.morphologyEx(im, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    cs, hier = cv2.findContours(im, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    out = []
    if hier is None: return out
    # les zones tancades són els forats (contorns interiors) del dibuix de la línia; se'ls torna la
    # meitat del gruix de la línia, que és on passa el límit de debò
    for i, c in enumerate(cs):
        if hier[0][i][3] < 0 or cv2.contourArea(c) < (10 / PX) ** 2: continue
        reg = np.zeros_like(im); cv2.drawContours(reg, [c], -1, 255, -1)
        reg = cv2.dilate(reg, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (g + 1, g + 1)))
        cc, _ = cv2.findContours(reg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        P = max(cc, key=cv2.contourArea).reshape(-1, 2).astype(float)
        out.append(np.c_[P[:, 0] * PX + x0, y1 - P[:, 1] * PX])
    return out

feats, informe, georef_fitxes = [], [], {}
for f in fitxes:
    n = f['nom']
    if PROVA and n not in PROVA: continue
    if not f.get('planol'): informe.append((n, 'sense plànol')); continue
    d = docm if f['origen'].startswith('1a modificació') else doc
    page = d[f['planol'] - 1]
    gw = gruix(page)
    # el ressaltat: el traç més gruixut dels colors de límit d'unitat (2,84 pt al volum II, 3,85 a la modificació)
    wmax = max([x.get('width') or 0 for x in page.get_drawings() if col(x) in RESSALT] or [0])
    H = segments(page, lambda x: col(x) in RESSALT and (x.get('width') or 0) >= wmax * 0.95) if wmax > 2 else np.zeros((0, 4))
    if len(H) < 3: informe.append((n, 'sense límit ressaltat')); continue
    if n not in lloc:
        # no té etiqueta als plànols índex (les SUC): es busca per tota la parròquia, prenent com a
        # punts de partida una graella de 600 m sobre la zona amb parcel·les
        xs = np.arange(BX0 + 2000, BX1 - 2000, 600); ys = np.arange(BY0 + 2000, BY1 - 2000, 600)
        punts = [np.array([x, y]) for x in xs for y in ys if arbre.query([x, y])[0] < 150]
        r, err = situa_global(page, H, punts, gw)
    else:
        r, err = situa(page, H, lloc[n], gw)
    if err: informe.append((n, err)); continue
    M, t, esc, mv, med, frac = r
    georef_fitxes[f['id']] = {'pagina': f['planol'], 'escala': esc, 'M': M.tolist(), 't': t.tolist(), 'mediana_m': round(med, 2), 'encaix': round(frac, 2)}
    W = np.c_[H[:, :2] @ M.T + t, H[:, 2:] @ M.T + t]
    sup = f.get('superficie_m2')
    s = math.sqrt(abs(np.linalg.det(M)))                     # m de Web Mercator per pt
    millor = None
    for tanca in (3, 5, 8):                                   # pt: el forat més gran entre traços
        peces = poligons(W, 2.0 * s, tanca * s)
        a = sum(area_real(P) for P in peces)
        if not peces: continue
        if not millor or (sup and abs(a / sup - 1) < abs(millor[1] / sup - 1)): millor = (peces, a)
    if not millor: informe.append((n, f'no tanca (escala 1:{esc}, encaix {frac:.0%})')); continue
    peces, a = millor
    dif = (a / sup - 1) * 100 if sup else None
    for P in peces:
        W2 = cv2.approxPolyDP(((P - P.min(0)) / PX).astype(np.float32).reshape(-1, 1, 2), 0.6 / PX, True).reshape(-1, 2) * PX + P.min(0)
        ll = [list(to4326.transform(x, y)) for x, y in W2]; ll.append(ll[0])
        feats.append({'type': 'Feature', 'properties': {'etiqueta': n, 'fitxa': n, 'subunitat': None, 'full': f['planol'], 'peces': len(peces),
                      'superficie_dibuix': round(area_real(W2), 1), 'superficie_fitxa': sup, 'diferencia_pct': round(dif, 2) if dif is not None else None,
                      'escala_planol': esc, 'encaix_cadastre_m': round(med, 2)},
                      'geometry': {'type': 'Polygon', 'coordinates': [ll]}})
    informe.append((n, f'{len(peces)} peça(es) · {a:,.0f} m² · fitxa {sup or 0:,.0f} m²' + (f' · {dif:+.1f} %' if dif is not None else '') +
                    f' · 1:{esc} · encaix {med:.2f} m ({frac:.0%})'))

for n, r in informe: print(f'  {n:14s} {r}')
per_fitxa = collections.defaultdict(float)
for f in feats: per_fitxa[f['properties']['fitxa']] += f['properties']['superficie_dibuix']
difs = [(k, v / per_nom[k]['superficie_m2'] - 1) for k, v in per_fitxa.items() if per_nom[k].get('superficie_m2')]
print(f'per fitxa: {len(per_fitxa)} de {len(PROVA or fitxes)} amb recinte · {sum(abs(d) < 0.05 for _, d in difs)} de {len(difs)} a menys d\'un 5 % de la superfície de la fitxa')
print('  fora del 5 %:', ', '.join(f'{k} {d * 100:+.0f}%' for k, d in sorted(difs, key=lambda x: -abs(x[1])) if abs(d) >= 0.05))
if not PROVA:
    json.dump({'type': 'FeatureCollection', 'features': feats}, open(SORTIDA, 'w'), ensure_ascii=False)
    json.dump(georef_fitxes, open('data/ordino/georef-fitxes.json', 'w'), indent=1)
    print(len(feats), 'recintes a', SORTIDA)
