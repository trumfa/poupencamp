# -*- coding: utf-8 -*-
"""Escaldes-Engordany: els croquis (gràfics annexos de les normes), consolidats amb les modificacions.

Els gràfics annexos del 2018 són a les pàgines 143-154 del PDF de les normes, dos per pàgina, dibuixats en vectors i amb
el text convertit en traços. La posició del rètol «Croquis NN» es troba amb OCR (tesseract) i cada croquis és la franja
que va del seu rètol al següent. Les modificacions en publiquen de nous o en substitueixen:
  - III (19-8-2019): croquis 10 bis (annex 2), 19 (annex 14), 23 (annex 15) i 24 (annex 16);
  - VI (vigent per indicació de l'usuari): croquis 11 i 13 (pàgina 11 de l'acord).
Escriu norma/escaldes/figures/croquis-NN.webp i figures.json (cada croquis, a l'article que el cita).

    python3 scripts/escaldes/croquis.py DIRECTORI_DOCS
"""
import io, json, os, re, subprocess, sys
import pymupdf
from PIL import Image

D = sys.argv[1]
DIR = 'norma/escaldes/figures'
os.makedirs(DIR, exist_ok=True)
for f in os.listdir(DIR):
    if f.startswith('croquis-'):
        os.remove(os.path.join(DIR, f))
A = json.load(open('norma/escaldes/articles.json', encoding='utf-8'))
DPI = 200


def imatge(p, dpi=DPI):
    return Image.open(io.BytesIO(p.get_pixmap(dpi=dpi).tobytes('png'))).convert('RGB')


def rètols(im):
    """[(número, y)] dels rètols «Croquis NN» de la imatge (OCR)"""
    tmp = '/tmp/_croq.png'
    im.save(tmp)
    tsv = subprocess.run(['tesseract', tmp, '-', '-l', 'cat', 'tsv'], capture_output=True, text=True).stdout.split('\n')
    files = [l.split('\t') for l in tsv[1:] if l.count('\t') >= 11]
    out = []
    for k, c in enumerate(files):
        if c[11].strip().lower() == 'croquis' and k + 1 < len(files):
            m = re.match(r'^(\d{1,2}[a-z]?)', files[k + 1][11].strip())
            if m:
                out.append((m.group(1).lstrip('0') or '0', int(c[7])))
    return sorted(out, key=lambda x: x[1])


def desa(im, num):
    if im.width > 1300:
        im = im.resize((1300, round(im.height * 1300 / im.width)), Image.LANCZOS)
    nom = f'croquis-{num}.webp'
    im.save(os.path.join(DIR, nom), 'WEBP', quality=70, method=6)
    return nom


def talla(im, ret):
    """cada rètol fins al següent (o fins a baix, sense el peu de pàgina)"""
    out = {}
    for k, (num, y) in enumerate(ret):
        y1 = ret[k + 1][1] - 15 if k + 1 < len(ret) else int(im.height * 0.97)
        out[num] = im.crop((0, max(0, y - 25), im.width, y1))
    return out


croquis = {}           # número → {fitxer, font, historial}
d = pymupdf.open('static/escaldes/normes.pdf')
for i in range(142, len(d)):
    im = imatge(d[i])
    for num, tros in talla(im, rètols(im)).items():
        croquis[num] = {'fitxer': desa(tros, num), 'font': 'REV1', 'pagina': i + 1, 'historial': []}

MODS = [('M03', '2019-08-19', '10 bis', os.path.join(D, 'm3a2.pdf'), 0, None, "III modificació, annex 2 (nou)"),
        ('M03', '2019-08-19', '19', os.path.join(D, 'mod', 'm3a14.pdf'), 0, None, 'III modificació, annex 14'),
        ('M03', '2019-08-19', '23', os.path.join(D, 'mod', 'm3a15.pdf'), 0, None, 'III modificació, annex 15'),
        ('M03', '2019-08-19', '24', os.path.join(D, 'mod', 'm3a16.pdf'), 0, None, 'III modificació, annex 16'),
        ('M06', '2021-01-25', '11', os.path.join(D, 'm6.pdf'), 10, 'dalt', 'VI modificació, acord (pàgina 11)'),
        ('M06', '2021-01-25', '13', os.path.join(D, 'm6.pdf'), 10, 'baix', 'VI modificació, acord (pàgina 11)')]
for mod, data, num, pdf, pag, part, nota in MODS:
    im = imatge(pymupdf.open(pdf)[pag])
    if part:
        ret = rètols(im)
        t = talla(im, ret)
        im = t.get(num) or (im.crop((0, 0, im.width, im.height // 2)) if part == 'dalt' else im.crop((0, im.height // 2, im.width, im.height)))
    nom = desa(im, num.replace(' ', ''))
    abans = croquis.get(num)
    croquis[num] = {'fitxer': nom, 'font': mod, 'pagina': abans['pagina'] if abans else None,
                    'historial': (abans['historial'] if abans else []) + [{'per': mod, 'data': data, 'nota': nota,
                                                                           'tipus': 'substituït' if abans else 'nou'}]}

# l'article que cita cada croquis: «croquis 2 i 3», «croquis 11, 11bis i 12», «croquis núm. 22»
cites = {}
for a in A:
    t = a['text'] + ' ' + ' '.join(n.get('nota', '') for n in a.get('notes', []))
    for m in re.finditer(r'croquis\s+((?:núm\.?\s*)?\d+[^.;)]{0,40})', t, re.I):
        for n in re.findall(r'(\d+)\s*(bis|b)?', re.sub(r'^núm\.?\s*', '', m.group(1))):
            num = n[0].lstrip('0') + (' bis' if n[1] == 'bis' else 'b' if n[1] == 'b' else '')
            cites.setdefault(num, [])
            if a['n'] not in cites[num]:
                cites[num].append(a['n'])
figs = []
for num, c in sorted(croquis.items(), key=lambda x: (int(re.match(r'\d+', x[0]).group()), x[0])):
    arts = cites.get(num, [])
    if not arts and figs and figs[-1]['article']:          # sense cita: amb el croquis anterior (mateix sistema)
        arts = [figs[-1]['article']]
    figs.append({'pagina': c['pagina'], 'fitxer': c['fitxer'], 'article': arts[0] if arts else None, 'croquis': num,
                 'titol': f'Croquis {num}' + (f' ({c["font"]})' if c['font'] != 'REV1' else ''), 'articles': arts,
                 **({'historial': c['historial']} if c['historial'] else {})})
json.dump(figs, open('norma/escaldes/figures.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'{len(figs)} croquis; sense article que els citi: {[f["croquis"] for f in figs if not f["article"]]}; modificats: {[f["croquis"] for f in figs if f.get("historial")]}')
