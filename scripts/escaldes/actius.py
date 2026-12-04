# -*- coding: utf-8 -*-
"""Escaldes-Engordany: el plànol de cada fitxa en WebP, a static/escaldes/planols/<id>.webp.

Per a les fitxes que ha substituït una modificació amb plànol (camp `planol_font` de fitxes.json, «M03, m3a1.pdf»), el
plànol és el de l'annex; per a la resta, la pàgina `pagina_planol` del volum del 2018 (IIIa–IIId). Els PDF no es copien.

    python3 scripts/escaldes/actius.py DIRECTORI_VOLUMS DIRECTORI_ANNEXOS
"""
import io, json, os, re, sys
import pymupdf
from PIL import Image

VOL, AN = sys.argv[1:3]
FV = {'IIIa': '03a.pdf', 'IIIb': '03b.pdf', 'IIIc': '03c.pdf', 'IIId': '03d.pdf'}
ESCALA = re.compile(r'E\.\s*1\s*/\s*\d')
fitxes = json.load(open('norma/escaldes/fitxes.json', encoding='utf-8'))
os.makedirs('static/escaldes/planols', exist_ok=True)


def desa(p, sortida):
    pix = p.get_pixmap(dpi=100)
    im = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB')
    if im.width > 1300:
        im = im.resize((1300, round(im.height * 1300 / im.width)), Image.LANCZOS)
    im.save(sortida, 'WEBP', quality=58, method=6)


n = 0
for f in fitxes:
    sortida = f'static/escaldes/planols/{f["id"]}.webp'
    if f.get('planol_font'):
        annex = f['planol_font'].split(', ')[1]
        d = pymupdf.open(os.path.join(AN, annex))
        p = next((p for p in d if ESCALA.search(p.get_text()) or not p.get_text().strip()), d[0])
    elif f.get('pagina_planol'):
        p = pymupdf.open(os.path.join(VOL, FV[f['vol']]))[f['pagina_planol'] - 1]
    else:
        continue
    desa(p, sortida)
    n += 1
print(f'{n} plànols de fitxa a static/escaldes/planols/')
