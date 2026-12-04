# -*- coding: utf-8 -*-
"""Canillo: repàs de les figures de les normes (norma/canillo/figures/ i figures.json) després de
`genera.py --figures canillo`.

  - Les pàgines 50 i 88 del BOPA tenen una taula dibuixada (límits de les activitats, art. 83; patis de
    parcel·la, art. 115): el retall automàtic agafava la pàgina sencera (la franja verda del marge). Es tornen a
    retallar només amb la taula.
  - Les figures 13 i 14 (pàgina 87) són de les alçades reguladores (art. 113, «segons les figures d'aquest
    mateix article»), no dels patis d'illa.
  - Cada figura porta un títol.

    python3 scripts/canillo/figures.py
"""
import io, json, os
import pymupdf
from PIL import Image

ARREL = os.path.join(os.path.dirname(__file__), '..', '..')
D = os.path.join(ARREL, 'norma', 'canillo')
pdf = pymupdf.open(os.path.join(ARREL, 'static', 'canillo', 'normes.pdf'))
DESF = 5                                                    # pàgina del BOPA = pàgina del PDF + 5

TITOLS = {
    'p050-1.webp': (83, "Límits de potència i de soroll de les activitats, per categoria"),
    'p057-1.webp': (98, "Quadre de limitació de soroll en decibels"),
    'p080-1.webp': (110, "Modificacions del terreny natural (figures 1 a 4)"),
    'p084-1.webp': (113, "Alçades reguladores: façana i planta (figures 5 i 6)"),
    'p085-1.webp': (113, "Alçades reguladores: façana i planta (figures 7 i 8)"),
    'p086-1.webp': (113, "Alçades reguladores en terreny descendent i ascendent (figures 9 a 12)"),
    'p087-1.webp': (113, "Alçades reguladores en terreny ascendent (figures 13 i 14)"),
    'p088-1.webp': (115, "Dimensions mínimes dels patis de parcel·la"),
    'p108-1.webp': (144, "Planta d'accés a l'edificació en terreny descendent (figures 15 i 16)"),
}
TAULES = {'p050-1.webp': (50, 'CATEGORIA'), 'p088-1.webp': (88, 'Nombre de')}   # pàgina i primer text de la taula


def retalla_taula(pg, ancora, fitxer):
    p = pdf[pg - DESF - 1]
    y = p.search_for(ancora)[0].y0 - 12
    rs = [x['rect'] for x in p.get_drawings()
          if x['rect'].x0 > 60 and x['rect'].width < p.rect.width - 150 and y < x['rect'].y0 < p.rect.height - 90]
    r = rs[0]
    for x in rs[1:]: r = r | x
    im = Image.open(io.BytesIO(p.get_pixmap(clip=(r + (-8, -8, 8, 3)) & p.rect, dpi=170).tobytes('png')))
    if im.width > 1400: im = im.resize((1400, round(im.height * 1400 / im.width)))
    im.save(os.path.join(D, 'figures', fitxer), 'WEBP', quality=80)


figs = json.load(open(os.path.join(D, 'figures.json'), encoding='utf-8'))
for f in figs:
    if f['fitxer'] in TAULES: retalla_taula(*TAULES[f['fitxer']], f['fitxer'])
    if f['fitxer'] in TITOLS: f['article'], f['titol'] = TITOLS[f['fitxer']]
json.dump(figs, open(os.path.join(D, 'figures.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(figs), 'figures ·', sum(1 for f in figs if f.get('titol')), 'amb títol')
