# -*- coding: utf-8 -*-
"""La Massana: el plànol de cada fitxa (el requadre del plànol de la pàgina escanejada), en WebP, a
static/massana/planols/<id>.webp. Els PDF sencers no es copien (vegeu norma/INSTRUCCIONS.md, principi 4): la web
enllaça el document original del Drive.

    python3 scripts/massana/actius.py SUC.pdf SUNC.pdf SUBLE.pdf
"""
import io, json, sys
import pymupdf
from PIL import Image

fitxes = json.load(open('norma/massana/fitxes.json', encoding='utf-8'))
docs = {('SUBLE' if 'suble' in p.lower() else 'SUNC' if 'sunc' in p.lower() else 'SUC'): pymupdf.open(p) for p in sys.argv[1:]}
n = 0
for f in fitxes:
    d = docs[f['cls']]
    x = d[f['pagina'] - 1].get_images(full=True)[0][0]
    im = Image.open(io.BytesIO(pymupdf.Pixmap(d, x).tobytes('png'))).convert('RGB')
    W, H = im.size
    pl = im.crop((int(W * .025), int(H * .1135), int(W * .975), int(H * .745)))   # el requadre del plànol
    pl = pl.resize((1000, round(pl.height * 1000 / pl.width)), Image.LANCZOS)
    pl.save(f'static/massana/planols/{f["id"]}.webp', 'WEBP', quality=60, method=6)
    n += 1
print(f'{n} plànols a static/massana/planols/')
