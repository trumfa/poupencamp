# -*- coding: utf-8 -*-
"""Compara totes les unitats del plànol del BOPA (PDF) amb la geometria que tenim a data/.

Fa servir el mateix mètode que scripts/recintes-de-pdf.py, però per a totes les unitats
que surten amb nom a cada pàgina del plànol d'ordenació. Per a cada unitat:

  - encaixa el plànol amb les unitats veïnes (les més properes, sense comptar-hi la
    mateixa unitat: així l'encaix no s'autovalida);
  - en treu la forma i la compara amb la nostra (coincidència = intersecció / unió) i
    amb la superfície de la fitxa.

No escriu res a data/. Deixa sortida/compara/<pàgina>.json, que després es resumeix amb
--resum en sortida/compara/resum.json.

    python scripts/compara-planol-pdf.py BOPA.pdf --pagines 20-25
    python scripts/compara-planol-pdf.py --resum

Cal  pip install pymupdf opencv-python-headless numpy pyproj shapely
"""
import argparse, collections, csv, glob, importlib.util, io, json, math, os, re, sys

ARREL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SORT = os.path.join(ARREL, 'sortida', 'compara')
D = lambda *p: os.path.join(ARREL, 'data', *p)
spec = importlib.util.spec_from_file_location('pn', os.path.join(ARREL, 'scripts', 'planol-nou.py'))
pn = importlib.util.module_from_spec(spec); spec.loader.exec_module(pn)

ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
ap.add_argument('pdf', nargs='?'); ap.add_argument('--pagines', default='')
ap.add_argument('--resolucio', type=int, default=20)
ap.add_argument('--veines', type=int, default=12, help='unitats veïnes per encaixar cada una')
ap.add_argument('--resum', action='store_true')
a = ap.parse_args()
os.makedirs(SORT, exist_ok=True)

def taula_encamp(t):
    """una taula d'Encamp (norma/encamp/taules/<t>.json) com a llista de files amb totes les columnes, igual que el CSV
    que abans es baixava del full de càlcul"""
    j = json.load(open(os.path.join(ARREL, 'norma', 'encamp', 'taules', t + '.json'), encoding='utf-8'))
    return [{c: f.get(c, '') for c in j['columnes']} for f in j['files']]


full = taula_encamp      # abans es llegia del full de càlcul


unitats = full('unitats'); fitxes = full('fitxes')
nom = {u['id_ua']: u['nom_oficial'] for u in unitats}
sup = collections.defaultdict(dict)      # id_ua -> {volum: m²}
for f in fitxes:
    if f['vigent'] == 'SÍ' and f['superficie_m2']:
        try: sup[f['id_ua']][f['volum']] = float(f['superficie_m2'].replace('.', '').replace(',', '.'))
        except ValueError: pass

# ------------------------------------------------------------------ resum
if a.resum:
    per = collections.defaultdict(list)
    for fj in sorted(glob.glob(os.path.join(SORT, 'p*.json'))):
        for u, r in json.load(open(fj)).items(): per[u].append(r)
    res = {}
    for u in nom:
        rs = per.get(u, [])
        teg = rs[0]['ref_area'] if rs else None
        if not rs:
            res[u] = dict(estat='no surt', nom=nom[u]); continue
        # la millor lectura: la que més s'assembla a la nostra, o (si no en tenim) a la fitxa
        def puntua(r):
            if r['iou'] is not None: return r['iou']
            f = r['fitxa'] or 0
            return 1 - abs(r['area'] / f - 1) if f else 0
        r = max(rs, key=puntua)
        f = r['fitxa']
        if r['ref_area'] is None:
            est = 'nova' if f and abs(r['area'] / f - 1) < .05 else 'nova (revisar)'
        elif r['iou'] >= .9: est = 'coincideix'
        elif r['iou'] >= .7: est = 'difereix poc'
        else: est = 'difereix'
        res[u] = dict(r, estat=est, nom=nom[u], lectures=len(rs))
    json.dump(res, open(os.path.join(SORT, 'resum.json'), 'w'), ensure_ascii=False)
    c = collections.Counter(r['estat'] for r in res.values())
    print(' · '.join(f'{k}: {v}' for k, v in c.most_common()))
    sys.exit(0)

# ------------------------------------------------------------------ comparació
import numpy as np, cv2, pymupdf
from pyproj import Transformer
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union

K = a.resolucio
a_lam = Transformer.from_crs(pn.WGS84, pn.CADASTRE, always_xy=True)
a_wgs = Transformer.from_crs(pn.CADASTRE, pn.WGS84, always_xy=True)
recs = {r['id_recinte']: r for r in csv.DictReader(open(D('recintes.csv'), encoding='utf-8-sig'))
        if r['estat'] not in ('retirat', 'duplicat')}
ref_peces = collections.defaultdict(list)     # id_ua -> [Polygon] (també els recintes compartits)
for f in json.load(open(D('recintes.geojson'), encoding='utf-8'))['features']:
    r = recs.get(f['properties']['id_recinte'])
    if not r: continue
    p = Polygon([a_lam.transform(*c[:2]) for c in f['geometry']['coordinates'][0]]).buffer(0)
    for u in [x for x in r['id_ua'].split(';') if x]: ref_peces[u].append((p, ';' in r['id_ua']))
ref = {u: unary_union([p for p, _ in ps]) for u, ps in ref_peces.items()}
ref_sol = {u: ps[0][0] for u, ps in ref_peces.items() if len(ps) == 1 and not ps[0][1]}   # una peça i no compartida
per_nom = {}
for u in unitats:
    for n in [u['nom_oficial'], u.get('nom_public', '')] + u.get('alies', '').split(';'):
        if n.strip(): per_nom.setdefault(pn.nrm(n), u['id_ua'])

def a_poly(xy):
    p = Polygon(xy).buffer(0)
    return max(p.geoms, key=lambda g: g.area) if isinstance(p, MultiPolygon) else p

ini, fi = (int(x) for x in a.pagines.split('-')) if '-' in a.pagines else (int(a.pagines),) * 2
for P in range(ini, fi + 1):
    pg = pymupdf.open(a.pdf)[P - 1]
    W, H = int(pg.rect.width * K), int(pg.rect.height * K)
    mask = np.zeros((H, W), np.uint8)
    rr = lambda t: tuple(round(v, 2) for v in (t or ()))
    marcs = []
    for x in pg.get_drawings():
        r = x['rect']
        if x['type'] == 's' and len(x['items']) == 1 and x['items'][0][0] == 're' and r.width * r.height > 50000: marcs.append(r)
        if x['type'] == 's' or rr(x.get('fill')) != (1.0, 0.0, 0.0): continue
        its = x['items']
        if not its or not all(i[0] == 'l' for i in its): continue
        cv2.fillPoly(mask, [np.round(np.array([(i[1].x, i[1].y) for i in its] + [(its[-1][2].x, its[-1][2].y)]) * K).astype(np.int32)], 255)
    for r in marcs: cv2.rectangle(mask, (int(r.x0 * K), int(r.y0 * K)), (int(r.x1 * K), int(r.y1 * K)), 255, 3)
    mask = cv2.dilate(mask, np.ones((3, 3), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats((mask == 0).astype(np.uint8), connectivity=4)
    del mask
    src = (lab == 0).astype(np.uint8)
    _, idx = cv2.distanceTransformWithLabels(src, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    lut = np.zeros(idx.max() + 1, np.int32); lut[1:int((src == 0).sum()) + 1] = lab.ravel()[src.ravel() == 0]
    del src
    zona = lut[idx]; del idx, lut
    # els noms: cada línia de text, i també dues línies seguides del mateix bloc
    blocs = collections.defaultdict(lambda: collections.defaultdict(list))
    for w in pg.get_text('words'): blocs[w[5]][w[6]].append(w)
    zones = collections.defaultdict(set)
    for b in blocs.values():
        ls = [b[k] for k in sorted(b)]
        cands = list(ls) + [ls[i] + ls[i + 1] for i in range(len(ls) - 1)]
        for ws in cands:
            u = per_nom.get(pn.nrm(' '.join(w[4] for w in ws)))
            if not u: continue
            sx = int((min(w[0] for w in ws) + max(w[2] for w in ws)) / 2 * K)
            sy = int((min(w[1] for w in ws) + max(w[3] for w in ws)) / 2 * K)
            d = 4 * K; fin = lab[max(0, sy - d):sy + d, max(0, sx - d):sx + d]
            ys, xs = np.where(fin > 0)
            if not len(xs): continue
            k = np.argmin((xs - d) ** 2 + (ys - d) ** 2); c = int(fin[ys[k], xs[k]])
            if st[c, cv2.CC_STAT_AREA] < .2 * W * H: zones[u].add(c)
    del lab
    def contorn(c):
        x, y, w, h = st[c, :4]; x0, y0 = max(0, x - 8), max(0, y - 8)
        reg = (zona[y0:y + h + 8, x0:x + w + 8] == c).astype(np.uint8)
        cs, _ = cv2.findContours(reg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cc = max(cs, key=cv2.contourArea)[:, 0, :].astype(float)
        return (cc + [x0, y0]) / K
    pdfp = {u: [contorn(c) for c in cs] for u, cs in zones.items()}
    del zona
    # parells per encaixar: unitats d'una sola peça aquí i a la nostra geometria
    pa = []
    for u, ps in pdfp.items():
        if len(ps) != 1 or u not in ref_sol: continue
        q = a_poly(ps[0]);
        if q.area <= 0: continue
        pa.append((u, np.array(q.centroid.coords[0]), np.array(ref_sol[u].centroid.coords[0]), ref_sol[u].area / q.area))
    if len(pa) < 6: print(f'pàgina {P}: només {len(pa)} parells, la deixo'); continue
    esc = np.median([x[3] for x in pa]); pa = [x for x in pa if abs(x[3] / esc - 1) < .1]
    A = np.array([[*x[1], 1] for x in pa]); B = np.array([x[2] for x in pa])
    M = np.linalg.lstsq(A, B, rcond=None)[0]
    for _ in range(4):     # fora els que no lliguen amb l'encaix general
        e = np.linalg.norm(A @ M - B, axis=1); bo = e <= max(25, 3 * np.median(e))
        if bo.all(): break
        pa = [x for x, b in zip(pa, bo) if b]; A, B = A[bo], B[bo]; M = np.linalg.lstsq(A, B, rcond=None)[0]
    out = {}
    for u, ps in pdfp.items():
        c0 = np.mean([a_poly(p).centroid.coords[0] for p in ps], axis=0)
        alt = [i for i, x in enumerate(pa) if x[0] != u]
        prop = sorted(alt, key=lambda i: np.linalg.norm(pa[i][1] - c0))[:a.veines]
        if len(prop) < 4: continue
        Mi = np.linalg.lstsq(A[prop], B[prop], rcond=None)[0]
        res = float(np.median(np.linalg.norm(A[prop] @ Mi - B[prop], axis=1)))
        geo = unary_union([a_poly(np.c_[p, np.ones(len(p))] @ Mi) for p in ps]).simplify(.5)
        f = sup.get(u, {}); fitxa = sum(f.values()) if f else None
        r = ref.get(u)
        # una zona que es vessa (el nom cau fora del seu recinte i omple el que l'envolta)
        mesura = fitxa or (r.area if r is not None else None)
        if mesura and geo.area > 3 * mesura: continue
        iou = float(geo.intersection(r).area / geo.union(r).area) if r is not None and not r.is_empty else None
        wgs = lambda g: [[[round(v, 7) for v in a_wgs.transform(x, y)] for x, y in pol.exterior.coords]
                         for pol in (g.geoms if hasattr(g, 'geoms') else [g])]
        out[u] = dict(pagina=P, area=round(geo.area), fitxa=fitxa, fitxa_vol=f,
                      ref_area=round(r.area) if r is not None else None, iou=round(iou, 3) if iou is not None else None,
                      residu=round(res, 1), peces=len(ps), pdf=wgs(geo), nostra=wgs(r) if r is not None else None)
    json.dump(out, open(os.path.join(SORT, f'p{P}.json'), 'w'))
    c = collections.Counter('—' if r['iou'] is None else ('≥0,9' if r['iou'] >= .9 else ('≥0,7' if r['iou'] >= .7 else '<0,7')) for r in out.values())
    print(f'pàgina {P}: {len(out)} unitats llegides · {len(pa)} parells d\'encaix · coincidència {dict(c)}', flush=True)
