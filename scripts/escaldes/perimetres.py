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
K = 3.0
x0, y0 = e, f
Wp, Hp = int(a * K) + 4, int(d * K) + 4
mask = np.zeros((Hp, Wp), np.uint8)
for dr in p.get_drawings():
    col = tuple(round(v, 2) for v in (dr.get('color') or ()))
    if col not in COLORS or (dr.get('width') or 0) < 1.5:
        continue
    for it in dr['items']:
        pts = []
        if it[0] == 'l':
            pts = [it[1], it[2]]
        elif it[0] == 'c':
            pts = [it[1], it[2], it[3], it[4]]
        elif it[0] == 're':
            r = it[1]; pts = [r.tl, r.tr, r.br, r.bl, r.tl]
        elif it[0] == 'qu':
            q = it[1]; pts = [q.ul, q.ur, q.lr, q.ll, q.ul]
        q = np.int32([[(pt.x - x0) * K, (pt.y - y0) * K] for pt in pts])
        if len(q) >= 2:
            cv2.polylines(mask, [q], False, 255, 3)
# els límits són discontinus (segments solts): es tanquen els buits entre traços
TANCA = int(os.environ.get('TANCA', 19))
mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (TANCA, TANCA)))

CANON = lambda t: t.upper().replace('SUBLE', 'SUble')


def fitxa_de(et):
    """«UA-SUBLE-19a» → UA-SUble-19; «UA-SUC-1.3» i «UA-SUC-01.1» → UA-SUC-01; «UA-SUNC-02b» → UA-SUNC-02"""
    m = re.match(r'^(UA-SUC)-0?1\.\d+$', et)
    if m:
        return 'UA-SUC-01'
    et = re.sub(r'^(UA-SU(?:BLE|NC|C)-\d+(?:\.\d)?)[a-c]$', r'\1', et)
    return CANON(et)


fitxes = json.load(open('norma/escaldes/fitxes.json', encoding='utf-8'))
noms = {f['nom'] for f in fitxes}
feats, falten, descartades = [], [], []
etiq = [(w[4], (w[0] + w[2]) / 2, (w[1] + w[3]) / 2) for w in p.get_text('words') if re.match(r'^(UA|PA)-', w[4])]
vist = set()
for et, cx, cy in etiq:
    nom = fitxa_de(et)
    if nom not in noms:
        falten.append(et); continue
    px, py = int((cx - x0) * K), int((cy - y0) * K)
    if not (0 <= px < Wp and 0 <= py < Hp):
        continue
    # el punt pot caure sobre un traç: busca el píxel lliure més proper
    if mask[py, px]:
        ys, xs = np.where(mask[max(0, py - 15):py + 15, max(0, px - 15):px + 15] == 0)
        if not len(xs):
            descartades.append((et, 'sobre el traç')); continue
        k = np.argmin((xs - 15) ** 2 + (ys - 15) ** 2); px, py = max(0, px - 15) + xs[k], max(0, py - 15) + ys[k]
    ff = np.zeros((Hp + 2, Wp + 2), np.uint8)
    reg = mask.copy()
    n, _, _, rect = cv2.floodFill(reg, ff, (int(px), int(py)), 128, flags=8 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY)
    zona = ff[1:-1, 1:-1]
    x, y, w, h = rect
    if x <= 1 or y <= 1 or x + w >= Wp - 2 or y + h >= Hp - 2 or n > 0.05 * Wp * Hp:
        descartades.append((et, 'zona oberta')); continue
    zona = cv2.dilate(zona, np.ones((7, 7), np.uint8))          # recupera el mig traç
    cs, _ = cv2.findContours(zona, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cnt = max(cs, key=cv2.contourArea)
    cnt = cv2.approxPolyDP(cnt, 1.5, True)[:, 0, :]
    clau = (nom, tuple(cnt[0]))
    if clau in vist:
        continue
    vist.add(clau)
    anell = [a_graus(x0 + X / K, y0 + Y / K) for X, Y in cnt]
    anell.append(anell[0])
    # superfície en m² (Web Mercator corregit per la latitud)
    mm = [(R * math.radians(lo), R * math.log(math.tan(math.pi / 4 + math.radians(la) / 2))) for lo, la in anell]
    sup = abs(sum(mm[i][0] * mm[i + 1][1] - mm[i + 1][0] * mm[i][1] for i in range(len(mm) - 1))) / 2 * math.cos(math.radians(anell[0][1])) ** 2
    feats.append({'type': 'Feature', 'properties': {'etiqueta': et, 'fitxa': nom, 'superficie_dibuix': round(sup), 'font': 'O.9 (2018)'},
                  'geometry': {'type': 'Polygon', 'coordinates': [[[round(lo, 7), round(la, 7)] for lo, la in anell]]}})

os.makedirs(os.path.dirname(SORT), exist_ok=True)
json.dump({'type': 'FeatureCollection', 'features': feats}, open(SORT, 'w'), ensure_ascii=False)
sup_f = {f['nom']: f.get('superficie_m2') for f in fitxes}
per = {}
for ft in feats:
    per[ft['properties']['fitxa']] = per.get(ft['properties']['fitxa'], 0) + ft['properties']['superficie_dibuix']
print(f'{len(feats)} recintes de {len(per)} fitxes; etiquetes sense fitxa: {sorted(set(falten))}; descartades: {descartades}')
for nom, s in sorted(per.items()):
    r = s / sup_f[nom] if sup_f.get(nom) else None
    if r and not 0.75 < r < 1.3:
        print(f'  {nom}: dibuix {s} m² / fitxa {sup_f[nom]:.0f} m² ({r:.2f})')
print('sense perímetre:', sorted(noms - set(per)))
