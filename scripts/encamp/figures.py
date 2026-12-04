# -*- coding: utf-8 -*-
"""Encamp: les figures dels annexos de les normes, en WebP, a norma/encamp/figures/ i figures.json.

  - Annex 01 (figures dels paràmetres: alçades, cossos volats…) i Annex 03 (carta de colors): Volum II de la M04
    (BOPA núm. 135), una imatge per pàgina.
  - Annex 04 (subzona 1-1, conjunt de les Bons): les làmines de les illes, també de la M04. Les illes E i F, les de la M05
    (BOPA núm. 111), que les substitueixen.

    python3 scripts/encamp/figures.py PDF_M04 PDF_M05
"""
import io, json, os, re, sys
import pymupdf
from PIL import Image

M4, M5 = pymupdf.open(sys.argv[1]), pymupdf.open(sys.argv[2])
DIR = 'norma/encamp/figures'
os.makedirs(DIR, exist_ok=True)
for f in os.listdir(DIR):
    if f.endswith('.webp'):
        os.remove(os.path.join(DIR, f))


def desa(doc, i, nom, clip=None):
    p = doc[i]
    r = clip or pymupdf.Rect(70, 110, p.rect.width - 40, p.rect.height - 70)     # sense la capçalera ni el peu del BOPA
    im = Image.open(io.BytesIO(p.get_pixmap(dpi=150, clip=r).tobytes('png'))).convert('RGB')
    bb = Image.eval(im.convert('L'), lambda v: 255 if v < 235 else 0).getbbox()   # retalla el blanc
    if bb:
        im = im.crop((max(0, bb[0] - 10), max(0, bb[1] - 10), min(im.width, bb[2] + 10), min(im.height, bb[3] + 10)))
    if im.width > 1300:
        im = im.resize((1300, round(im.height * 1300 / im.width)), Image.LANCZOS)
    im.save(os.path.join(DIR, nom), 'WEBP', quality=70, method=6)
    return nom


figs = []
# Annex 01: pàgines 66-74 del BOPA núm. 135 (la 66 és la portada de l'annex amb la primera figura)
for i in range(65, 74):
    figs.append({'pagina': i + 1, 'fitxer': desa(M4, i, f'annex01-p{i + 1}.webp'), 'article': 'Annex 01',
                 'titol': f'Annex 01 · Figures (BOPA núm. 135, p. {i + 1})', 'font': 'M04'})
figs.append({'pagina': 97, 'fitxer': desa(M4, 96, 'annex03-carta-colors.webp'), 'article': 'Annex 03',
             'titol': 'Annex 03 · Carta de colors (BOPA núm. 135, p. 97)', 'font': 'M04'})
# Annex 04: les illes (pàgines 107-119 de la M04); la E i la F, de la M05 (pàgines 9 i 10)
for i in range(106, 119):
    t = ' '.join(w[4] for w in M4[i].get_text('words'))
    im_t = re.search(r'ILLA ([A-H])', t)
    figs.append({'pagina': i + 1, 'fitxer': desa(M4, i, f'annex04-p{i + 1}.webp'), 'article': 'Annex 04',
                 'titol': f'Annex 04 · Conjunt de les Bons (BOPA núm. 135, p. {i + 1})', 'font': 'M04'})
for i, illa in ((8, 'E'), (9, 'F')):
    figs.append({'pagina': i + 1, 'fitxer': desa(M5, i, f'annex04-illa-{illa}-m05.webp'), 'article': 'Annex 04',
                 'titol': f'Annex 04 · Illa {illa} (modificació 5, BOPA núm. 111, p. {i + 1}; substitueix la de la M04)', 'font': 'M05'})
json.dump(figs, open('norma/encamp/figures.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(figs), 'figures')
