# -*- coding: utf-8 -*-
"""Escaldes-Engordany: el perímetre de cada unitat d'actuació, a partir del plànol O.9 del POUPEE (2018).

El full O.9 («Unitats d'actuació sobre vista aèria») és un PDF vectorial amb els límits de les unitats (traç de 2 pt:
vermell SUC/SUNC, verd SUble, lila PA) i les etiquetes («UA-SUBLE-21», «UA-SUC-1.3»…), damunt d'una ortofoto. Com que
no hi ha el cadastre del Comú, la georeferència surt de l'ortofoto: es casa (SIFT + RANSAC, afinat a 2 m/píxel) amb
l'ortofoto 2019 del Govern (IDE). Error mitjà de l'encaix: ~2 m.

  1. es rasteritzen els traços dels límits a 3 píxels per punt;
  2. per a cada etiqueta, s'omple la zona tancada que la conté (si toca la vora del full o és massa gran, es descarta);
  3. el contorn passa a coordenades: punt del PDF → píxel de l'ortofoto del full → píxel de l'ortofoto del Govern →
     Web Mercator → graus.

Les modificacions posteriors (III, V, IX) han canviat alguns límits que no surten a l'O.9: el perímetre és el del 2018.

    python3 scripts/escaldes/perimetres.py O9.pdf DIRECTORI_GEOREF data/escaldes/recintes.geojson
"""
import json, math, re, sys, os
import numpy as np, cv2, pymupdf

PDF, G, SORT = sys.argv[1:4]
R = 6378137
doc = pymupdf.open(PDF)
p = doc[0]
info = [i for i in p.get_image_info(xrefs=True) if i['xref'] == 3][0]
a, b, c, d, e, f = info['transform']
IW, IH = info['width'], info['height']
F = np.load(os.path.join(G, 'A_to_mosaic.npy'))
MJ = json.load(open(os.path.join(G, 'mosaic.json')))


def a_graus(px, py):
    """punt del PDF (sense girar) → lon, lat"""
    u, v = (px - e) / a * IW, (py - f) / d * IH          # píxel de l'ortofoto del full
    X, Y, _ = F @ np.array([u, v, 1.0])                     # píxel del mosaic del Govern
    mx, my = MJ['x0'] + MJ['mx'] * X, MJ['ytop'] - MJ['my'] * Y
    return math.degrees(mx / R), math.degrees(2 * math.atan(math.exp(my / R)) - math.pi / 2)


COLORS = {(1.0, 0.0, 0.0), (0.0, 0.75, 0.0), (0.63, 0.0, 0.63)}
CANON = lambda t: t.upper().replace('SUBLE', 'SUble')


def fitxa_de(et):
    """«UA-SUBLE-19a» → UA-SUble-19; «UA-SUC-1.3» i «UA-SUC-01.1» → UA-SUC-01; «UA-SUNC-02b» → UA-SUNC-02"""
    if re.match(r'^(UA-SUC)-0?1\.\d+$', et):
        return 'UA-SUC-01'
    et = re.sub(r'^(UA-SU(?:BLE|NC|C)-\d+(?:\.\d)?)[a-c]$', r'\1', et)
    return CANON(et)


def etiquetes(pg):
    """{etiqueta: [punts]} (una etiqueta repetida al mateix lloc compta un cop)"""
    d = {}
    for w in pg.get_text('words'):
        if re.match(r'^(UA|PA)-', w[4]):
            c = ((w[0] + w[2]) / 2, (w[1] + w[3]) / 2)
            if not any(abs(c[0] - q[0]) < 3 and abs(c[1] - q[1]) < 3 for q in d.get(w[4], [])):
                d.setdefault(w[4], []).append(c)
    return d


def recintes(pg, K, caixa, a_o9):
    """els recintes de les etiquetes d'un full: [(etiqueta, [punts en coordenades de l'O.9])]; i les descartades"""
    x0, y0, x1, y1 = caixa
    Wp, Hp = int((x1 - x0) * K) + 4, int((y1 - y0) * K) + 4
    mask = np.zeros((Hp, Wp), np.uint8)
    for dr in pg.get_drawings():
        col = tuple(round(v, 2) for v in (dr.get('color') or ()))
        if col not in COLORS or (dr.get('width') or 0) < 1.5:
            continue
        for it in dr['items']:
            pts = [it[1], it[2]] if it[0] == 'l' else [it[1], it[2], it[3], it[4]] if it[0] == 'c' else []
            q = np.int32([[(pt.x - x0) * K, (pt.y - y0) * K] for pt in pts])
            if len(q) >= 2:
                cv2.polylines(mask, [q], False, 255, 3)
    t = int(os.environ.get('TANCA', 19))     # els límits són discontinus: es tanquen els buits entre traços
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (t, t)))
    out, desc = [], []
    for et, punts in etiquetes(pg).items():
        for cx, cy in punts:
            px, py = int((cx - x0) * K), int((cy - y0) * K)
            if not (0 <= px < Wp and 0 <= py < Hp):
                continue
            if mask[py, px]:
                ys, xs = np.where(mask[max(0, py - 15):py + 15, max(0, px - 15):px + 15] == 0)
                if not len(xs):
                    desc.append((et, 'sobre el traç')); continue
                k = np.argmin((xs - 15) ** 2 + (ys - 15) ** 2); px, py = max(0, px - 15) + xs[k], max(0, py - 15) + ys[k]
            ff = np.zeros((Hp + 2, Wp + 2), np.uint8)
            n, _, _, rect = cv2.floodFill(mask.copy(), ff, (int(px), int(py)), 128, flags=8 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY)
            x, y, w, h = rect
            if x <= 1 or y <= 1 or x + w >= Wp - 2 or y + h >= Hp - 2 or n > 0.05 * Wp * Hp:
                desc.append((et, 'zona oberta')); continue
            zona = cv2.dilate(ff[1:-1, 1:-1], np.ones((7, 7), np.uint8))       # recupera el mig traç
            cs, _ = cv2.findContours(zona, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cnt = cv2.approxPolyDP(max(cs, key=cv2.contourArea), 1.5, True)[:, 0, :]
            out.append((et, [a_o9(x0 + X / K, y0 + Y / K) for X, Y in cnt]))
    return out, desc


def similitud(pg):
    """d'un full a l'O.9, per les etiquetes comunes (els fulls surten del mateix model CAD)"""
    L9, L = etiquetes(p), etiquetes(pg)
    com = [k for k in L if k in L9 and len(L[k]) == 1 and len(L9[k]) == 1]
    T, _ = cv2.estimateAffinePartial2D(np.float32([L[k][0] for k in com]), np.float32([L9[k][0] for k in com]),
                                       method=cv2.RANSAC, ransacReprojThreshold=3)
    return lambda x, y: tuple(T @ np.array([x, y, 1.0]))


fitxes = json.load(open('norma/escaldes/fitxes.json', encoding='utf-8'))
noms = {f['nom'] for f in fitxes}
# fonts, de la més recent a la més antiga: els fulls O4.a-c de la III modificació (2019, 1:2.500) i l'O.9 (2018)
FONTS = []
for fitxer, nom_font in [(os.path.join(os.path.dirname(PDF), '..', 'mod', 'm3a4.pdf'), 'O4.a (III, 2019)'),
                         (os.path.join(os.path.dirname(PDF), '..', 'mod', 'm3a3.pdf'), 'O4.b (III, 2019)'),
                         (os.path.join(os.path.dirname(PDF), '..', 'mod', 'm3a5.pdf'), 'O4.c (III, 2019)')]:
    if os.path.exists(fitxer) and not os.environ.get('NOMES_O9'):
        pg = pymupdf.open(fitxer)[0]
        r = pg.cropbox                       # coordenades sense girar (els fulls són apaïsats i girats)
        FONTS.append((nom_font, pg, 2.0, (r.x0, r.y0, r.x1, r.y1), similitud(pg)))
FONTS.append(('O.9 (2018)', p, 3.0, (e, f, e + a, f + d), lambda x, y: (x, y)))
def area(q):
    q = np.float32(q); return abs(cv2.contourArea(q))


def dins(q, pts):
    c = np.mean(pts, axis=0)
    return cv2.pointPolygonTest(np.float32(q), (float(c[0]), float(c[1])), False) >= 0


# base: l'O.9 (2018); després, cada peça dels fulls de la III (2019) substitueix la peça de l'O.9 de la mateixa etiqueta
# que coincideix amb ella (es contenen mútuament el centre i la superfície és semblant, ±40 %). Si no coincideix amb cap
# (p. ex. el full talla la unitat o hi ha línies internes), es manté la de l'O.9.
per_et, descartades = {}, []
base = FONTS[-1]
rec, desc = recintes(base[1], base[2], base[3], base[4])
descartades += [(base[0],) + d_ for d_ in desc]
for et, pts in rec:
    per_et.setdefault(et, []).append([base[0], pts])
canvis = []
# unitats que la III modificació torna a dibuixar (fitxes substituïdes): s'hi accepta un canvi de superfície més gran
III = {'UA-SUNC-08', 'UA-SUNC-09', 'UA-SUBLE-25', 'UA-SUBLE-21', 'UA-SUBLE-30', 'UA-SUBLE-13', 'UA-SUBLE-08', 'PA-14'}
for nom_font, pg, k, caixa, T in FONTS[:-1]:
    rec, _ = recintes(pg, k, caixa, T)
    for et, pts in rec:
        for peca in per_et.get(et, []):
            lim = (0.3, 3.0) if et in III else (0.6, 1.6)
            if peca[0] == base[0] and (dins(peca[1], pts) or dins(pts, peca[1])) and lim[0] < area(pts) / area(peca[1]) < lim[1]:
                canvis.append((et, round(area(pts) / area(peca[1]), 2)))
                peca[0], peca[1] = nom_font, pts
                break

feats, falten = [], []
for et, pols in sorted(per_et.items()):
    nom = fitxa_de(et)
    if nom not in noms:
        falten.append(et); continue
    vist = set()
    for nom_font, pts in map(tuple, pols):
        cl = tuple(np.round(pts[0], 1))
        if cl in vist:
            continue
        vist.add(cl)
        anell = [a_graus(x, y) for x, y in pts]
        anell.append(anell[0])
        mm = [(R * math.radians(lo), R * math.log(math.tan(math.pi / 4 + math.radians(la) / 2))) for lo, la in anell]
        sup = abs(sum(mm[i][0] * mm[i + 1][1] - mm[i + 1][0] * mm[i][1] for i in range(len(mm) - 1))) / 2 * math.cos(math.radians(anell[0][1])) ** 2
        feats.append({'type': 'Feature', 'properties': {'etiqueta': et, 'fitxa': nom, 'superficie_dibuix': round(sup), 'font': nom_font},
                      'geometry': {'type': 'Polygon', 'coordinates': [[[round(lo, 7), round(la, 7)] for lo, la in anell]]}})
os.makedirs(os.path.dirname(SORT), exist_ok=True)
json.dump({'type': 'FeatureCollection', 'features': feats}, open(SORT, 'w'), ensure_ascii=False)
sup_f = {f['nom']: f.get('superficie_m2') for f in fitxes}
per = {}
for ft in feats:
    per[ft['properties']['fitxa']] = per.get(ft['properties']['fitxa'], 0) + ft['properties']['superficie_dibuix']
import collections
print('substituïdes per la III:', canvis)
print(f'{len(feats)} recintes de {len(per)} fitxes; etiquetes sense fitxa: {sorted(set(falten))}; per font: {dict(collections.Counter(ft["properties"]["font"] for ft in feats))}')
for nom, s in sorted(per.items()):
    r = s / sup_f[nom] if sup_f.get(nom) else None
    if r and not 0.75 < r < 1.3:
        print(f'  {nom}: dibuix {s} m² / fitxa {sup_f[nom]:.0f} m² ({r:.2f})')
print('sense perímetre:', sorted(noms - set(per)))
