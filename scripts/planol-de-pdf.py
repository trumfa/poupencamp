# -*- coding: utf-8 -*-
"""Treu el plànol d'una fitxa del BOPA (PDF) i el desa com a WebP per a public/planols/.

Quan surt una modificació, el BOPA porta les fitxes en PDF i el plànol hi va dibuixat en
vectorial. Aquest guió renderitza la pàgina, troba el requadre del plànol (entre la
descripció i el «Veure plànols…») i el retalla amb l'escala gràfica inclosa, amb el mateix
format que la resta: com a màxim 1600 px d'amplada, WebP qualitat 80.

    python scripts/planol-de-pdf.py "Baronia 1_Vol_VI_M05_POUPE 2019.pdf" public/planols/BARONIA_1__VI__M05.webp

El nom de sortida ha de ser l'id de la fitxa (<ID_UA>__<VOLUM>__M<nn>.webp).
Cal tenir poppler (pdftoppm, pdftotext) i  pip install pillow numpy.
Si el PDF té més d'una pàgina, es fa servir la primera (o la que diguis amb --pagina).
Mira sempre el resultat: si la fitxa té una maqueta diferent, potser cal retallar-lo a mà.
"""
import argparse, re, subprocess, sys, tempfile, os
import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('pdf'); ap.add_argument('sortida')
ap.add_argument('--pagina', type=int, default=1)
ap.add_argument('--ample', type=int, default=1600)
a = ap.parse_args()

def run(m):
    """El tram continu més llarg d'una màscara booleana."""
    best, s0 = (0, 0), None
    for i, v in enumerate(list(m) + [False]):
        if v and s0 is None: s0 = i
        if not v and s0 is not None:
            if i - s0 > best[1] - best[0]: best = (s0, i)
            s0 = None
    return np.arange(*best)

with tempfile.TemporaryDirectory() as tmp:
    png = os.path.join(tmp, 'p')
    subprocess.run(['pdftoppm', '-r', '300', '-png', '-singlefile', '-f', str(a.pagina),
                    '-l', str(a.pagina), a.pdf, png], check=True)
    im = Image.open(png + '.png').convert('RGB')
bb = subprocess.run(['pdftotext', '-bbox', '-f', str(a.pagina), '-l', str(a.pagina), a.pdf, '-'],
                    capture_output=True, text=True).stdout
paraules = [(float(m[2]), float(m[4]), m[5]) for m in re.finditer(
    r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)<', bb)]
alt = float(re.search(r'<page width="[\d.]+" height="([\d.]+)"', bb)[1]) if bb else 842
k = im.height / alt

# Límits verticals aproximats: de la línia «Limita amb…» fins al «Veure plànols…»
dalt = min([p[0] for p in paraules if p[2] == 'Limita'] or [alt * .15])
baix = min([p[0] for p in paraules if p[2] == 'Veure' and p[0] > dalt] or [alt * .6])
y0, y1 = int(dalt * k), int(baix * k)
zona = im.crop((int(im.width * .15), y0, im.width, y1))

# Dins d'aquesta franja, el plànol és el bloc més gran de columnes i files plenes de tinta
g = np.array(zona.convert('L')) < 235
c = run(g.mean(0) > .6)
if not len(c): sys.exit("No s'ha trobat el plànol a la pàgina: retalla'l a mà.")
r = run(g[:, c.min():c.max()].mean(1) > .6)
plànol = zona.crop((c.min(), r.min(), c.max() + 1, zona.height))
# treu el marc de sota si n'hi ha (una línia plena a tot l'ample)
gg = np.array(plànol.convert('L')) < 128
plenes = np.where(gg.mean(1) > .9)[0]
if len(plenes) and plenes.max() > plànol.height * .9:
    plànol = plànol.crop((0, 0, plànol.width, plenes.max()))
if plànol.width > a.ample:
    plànol = plànol.resize((a.ample, round(plànol.height * a.ample / plànol.width)), Image.LANCZOS)
plànol.save(a.sortida, 'WEBP', quality=80, method=6)
print(f'{a.sortida}: {plànol.width}×{plànol.height} px · {os.path.getsize(a.sortida) // 1024} KB')
