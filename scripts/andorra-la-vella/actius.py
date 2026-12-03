# -*- coding: utf-8 -*-
"""Andorra la Vella: el plànol de cada fitxa (la pàgina d'imatge que la segueix al volum 3b) en WebP, a
static/andorra-la-vella/planols/<id>.webp. El PDF sencer no es copia: la web enllaça el document del Drive.

    python3 scripts/andorra-la-vella/actius.py VOL3B.pdf
"""
import io, json, sys
import pymupdf
from PIL import Image

fitxes = json.load(open('norma/andorra-la-vella/fitxes.json', encoding='utf-8'))
d = pymupdf.open(sys.argv[1])
n = 0
for f in fitxes:
    if not f.get('pagina_planol'):
        continue
    p = d[f['pagina_planol'] - 1]
    pix = p.get_pixmap(dpi=110)
    im = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB')
    if im.width > 1400:
        im = im.resize((1400, round(im.height * 1400 / im.width)), Image.LANCZOS)
    im.save(f'static/andorra-la-vella/planols/{f["id"]}.webp', 'WEBP', quality=62, method=6)
    n += 1
print(f'{n} plànols a static/andorra-la-vella/planols/')
