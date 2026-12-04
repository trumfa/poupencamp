# -*- coding: utf-8 -*-
"""Encamp: neteja errors d'extracció (OCR) de les taules, sense tocar la redacció original (idempotent).

  - fitxes: «m7» → «m2» (el 2 volat llegit com a 7); «parcel lació/les/la» → «parcel·lació/les/la»; «Col.legis» →
    «Col·legis»; les xifres de l'escala del plànol colades just abans de «Veure plànols…» («80 100», «80100»).
  - proteccions: el text de l'índex del volum IX colat a l'adreça («Vila 8 31 2. BÉNS D'INTERÈS CULTURAL…» → «Vila 8»).
  - articles: títols mal extrets (art. 20, «parcel.la»; art. 84, tallat). L'art. 73 («Subzona 7(Clau 7)») és així a
    l'original i no es toca.

    python3 scripts/encamp/neteja_ocr.py
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from taules import llegeix, desa

REGLES = [(re.compile(r'(\d)\s?m7\b'), r'\1 m2'), (re.compile(r'\bparcel l(aci[óo]|es|a)\b'), r'parcel·l\1'),
          (re.compile(r'\bParcel l(aci[óo]|es|a)\b'), r'Parcel·l\1'), (re.compile(r'\bCol\.legi'), 'Col·legi'),
          (re.compile(r'\bcol\.lecti'), 'col·lecti')]
NOTEXT = {'pdf_drive_id', 'planol_drive_id', 'pdf_fitxer'}


def escala(t):
    """entre l'última frase de la descripció i «Veure plànols…» només hi pot haver text de la fitxa; el que hi ha sovint són
    les etiquetes i l'escala del plànol llegides per OCR («80 100», «C/ dels Cavallers», «SUBLE Nanta Alta», «East»…)"""
    m = re.search(r'\.\s+([^.]{1,600}?)\s+(Veure plànols)', t)
    if m and not re.match(r'(Limita|La superfície|Es situa|Unitat|Inclou|Comprèn)', m.group(1)):
        return t[:m.start(1)] + t[m.start(2):]
    return t


n = 0
fx = llegeix('fitxes')
for f in fx['files']:
    for k, v in list(f.items()):
        if not isinstance(v, str) or k.startswith('id_') or k in ('pdf_drive_id', 'planol_drive_id', 'pdf_fitxer'):
            continue
        w = v
        for p, r in REGLES:
            w = p.sub(r, w)
        if k == 'descripcio':
            w = escala(w)
        if w != v:
            f[k] = w; n += 1
desa('fitxes', fx)

pr = llegeix('proteccions')
for p in pr['files']:
    a = p.get('adreca', '')
    b = re.sub(r'\s+\d+\s+\d+\.\s+[A-ZÀ-Ú].*$', '', a)
    if b != a:
        p['adreca'] = b; n += 1
desa('proteccions', pr)

TITOLS = {'Article 20': 'Sòl de parcel·la lliure d’edificació',
          'Article 84': 'Protecció urbanística dels béns d’interès cultural, béns inventariats i espais de presumpció arqueològica i espais de presumpció paleontològica'}
ar = llegeix('articles')
for a in ar['files']:
    if a['article'] in TITOLS and a['titol'] != TITOLS[a['article']]:
        a['titol'] = TITOLS[a['article']]
        a['etiqueta_curta'] = f"{a['article']} — {TITOLS[a['article']]}"[:80]
        n += 1
desa('articles', ar)
print(f'{n} camps corregits')
