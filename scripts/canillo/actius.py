# -*- coding: utf-8 -*-
"""Canillo: els fitxers que la web serveix tal qual, tallats del M05 (BOPA 33/2026).

  static/canillo/fitxes/<ID>.pdf    les pàgines de cada fitxa (amb el seu plànol)
  static/canillo/planols/<ID>.webp  el plànol de la fitxa, girat i en imatge (1600 px)
  static/canillo/normes.pdf         el volum II (normes urbanístiques), pàgines 6-129

    python scripts/canillo/actius.py M05.pdf norma/canillo/fitxes.json static/canillo

Cal  pip install pymupdf pillow
"""
import io, json, os, sys
import pymupdf
from PIL import Image

PDF, FITXES, DIR = sys.argv[1:4]
for d in ('fitxes', 'planols'): os.makedirs(os.path.join(DIR, d), exist_ok=True)
src = pymupdf.open(PDF)

def talla(pagines, sortida):
    d = pymupdf.open()
    for p in pagines: d.insert_pdf(src, from_page=p - 1, to_page=p - 1)
    d.save(sortida, garbage=4, deflate=True)

NOMES_PLANOLS = '--nomes-planols' in sys.argv
if not NOMES_PLANOLS: talla(range(6, 130), os.path.join(DIR, 'normes.pdf'))
for f in json.load(open(FITXES)):
    pgs = sorted(set(f['pagines'] + ([f['planol']] if f.get('planol') else [])))
    if not NOMES_PLANOLS: talla(pgs, os.path.join(DIR, 'fitxes', f['id'] + '.pdf'))
    # el plànol: la pàgina pròpia (SUNC, SUBLE), o bé, a les fitxes de PA i SUC, la imatge del plànol
    # que porta la primera pàgina (una o dues peces, a la part de baix): només aquest requadre
    p = src[(f.get('planol') or f['pagines'][0]) - 1]
    r = p.rect
    clip = pymupdf.Rect(r.x0 + 60, r.y0 + 95, r.x1 - 40, r.y1 - 40)          # sense la capçalera ni el peu del BOPA
    if not f.get('planol'):
        peces = [pymupdf.Rect(i['bbox']) for i in p.get_image_info() if i['width'] >= 500 and pymupdf.Rect(i['bbox']).y0 > r.height * 0.4]
        if peces:
            clip = peces[0]
            for q in peces[1:]: clip |= q
    pix = p.get_pixmap(dpi=300 if not f.get('planol') else 220, clip=clip)
    im = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB').rotate(-90, expand=True)
    if im.width > 1600: im = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)
    im.save(os.path.join(DIR, 'planols', f['id'] + '.webp'), 'WEBP', quality=78)
print('fet')
