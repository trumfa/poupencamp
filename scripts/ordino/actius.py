# -*- coding: utf-8 -*-
"""Ordino: els fitxers que serveix la web per a cada unitat d'actuació.

    python scripts/ordino/actius.py VOLII.pdf [MODIFICACIO.pdf] [--nomes-planols]

- static/ordino/fitxes/ID.pdf: la fitxa (la pàgina de text tal com és) i el plànol de qualificació
  en imatge (el plànol vectorial original pesa uns 3 MB per pàgina).
- static/ordino/planols/ID.webp: el plànol de qualificació retallat al voltant de la unitat, que hi
  surt ressaltada amb el seu límit més gruixut.
Llegeix norma/ordino/fitxes.json (pàgines, plànol i el PDF d'on surt cada fitxa).
"""
import json, os, sys, io
import pymupdf
from PIL import Image

VOL, MOD = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else None)
NOMES_PLANOLS = '--nomes-planols' in sys.argv
OUT = 'static/ordino'
os.makedirs(f'{OUT}/fitxes', exist_ok=True); os.makedirs(f'{OUT}/planols', exist_ok=True)
docs = {'POUP': pymupdf.open(VOL)}
if MOD: docs['MOD'] = pymupdf.open(MOD)
# la unitat surt ressaltada amb el seu límit (vermell, taronja, blau o verd) més gruixut que la resta
RESSALT = {(1.0, 0.0, 0.0), (0.97, 0.34, 0.18), (0.0, 0.39, 0.9), (0.0, 0.38, 0.28)}

def retall(p):
    rs = [x['rect'] for x in p.get_drawings() if tuple(round(v, 2) for v in (x.get('color') or ())) in RESSALT and (x.get('width') or 0) > 2.5]
    if not rs: return None
    r = rs[0]
    for q in rs[1:]: r |= q
    m = max(r.width, r.height) * 0.6 + 60
    c = pymupdf.Rect(r.x0 - m, r.y0 - m, r.x1 + m, r.y1 + m) & p.rect
    return c

fitxes = json.load(open('norma/ordino/fitxes.json'))
for f in fitxes:
    d = docs['MOD'] if f['origen'].startswith('1a modificació') and MOD else docs['POUP']
    if f['planol']:
        p = d[f['planol'] - 1]
        c = retall(p) or p.rect
        zoom = min(2.5, 1600 / max(c.width, c.height))
        pix = p.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=c)
        Image.frombytes('RGB', (pix.width, pix.height), pix.samples).save(f'{OUT}/planols/{f["id"]}.webp', 'WEBP', quality=72)
    if NOMES_PLANOLS: continue
    o = pymupdf.open()
    for pg in f['pagines']: o.insert_pdf(d, from_page=pg - 1, to_page=pg - 1)
    if f['planol']:
        p = d[f['planol'] - 1]
        pix = p.get_pixmap(dpi=110)
        buf = io.BytesIO(); Image.frombytes('RGB', (pix.width, pix.height), pix.samples).save(buf, 'JPEG', quality=70)
        np_ = o.new_page(width=p.rect.width, height=p.rect.height)
        np_.insert_image(np_.rect, stream=buf.getvalue())
    o.save(f'{OUT}/fitxes/{f["id"]}.pdf', garbage=4, deflate=True)
print(len(fitxes), 'fitxes')
