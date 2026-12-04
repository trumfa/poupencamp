# -*- coding: utf-8 -*-
"""Sant Julià de Lòria: les figures annexes de les normes («Normes urbanístiques. Gràfics annexes», figures 01 a 19b).

Són a les pàgines 99-112 del decret del 7-7-2021 (BOPA núm. 87), escanejades, una o dues per pàgina. La posició del rètol
«Figura NN» es troba amb OCR (tesseract) i cada figura és la franja que va del seu rètol al següent. Escriu
norma/sant-julia/figures/figura-NN.webp i figures.json (cada figura, a l'article que la cita).

    python3 scripts/sant-julia/figures.py PDF_DECRET_7-7-2021
"""
import io, json, os, re, subprocess, sys
import pymupdf
from PIL import Image

DIR = 'norma/sant-julia/figures'
os.makedirs(DIR, exist_ok=True)
A = json.load(open('norma/sant-julia/articles.json', encoding='utf-8'))
d = pymupdf.open(sys.argv[1])
TMP = '/tmp/_figsj.png'


def retols(im):
    im.save(TMP)
    tsv = subprocess.run(['tesseract', TMP, '-', '-l', 'cat', '--psm', '11', 'tsv'], capture_output=True, text=True,
                         env={**os.environ, 'OMP_THREAD_LIMIT': '1'}).stdout.split('\n')
    W = [l.split('\t') for l in tsv[1:] if l.count('\t') >= 11 and l.split('\t')[11].strip()]
    out = []
    for k, w in enumerate(W):
        if w[11] == 'Figura' and k + 1 < len(W):
            m = re.match(r'^(\d{1,2})([ab])?', W[k + 1][11].replace('O', '0'))
            if m:
                out.append((str(int(m.group(1))) + (m.group(2) or ''), int(w[7])))
    return sorted(out, key=lambda x: x[1])


figs = []
for i in range(98, 112):
    p = d[i]
    r = [x for x in p.get_image_info() if x['width'] > 500][0]['bbox']
    im = Image.open(io.BytesIO(p.get_pixmap(dpi=200, clip=r).tobytes('png'))).convert('L')
    ret = retols(im)
    for k, (num, y) in enumerate(ret):
        y1 = ret[k + 1][1] - 75 if k + 1 < len(ret) else im.height
        tros = im.crop((0, max(0, y - 60), im.width, y1))
        # retalla el blanc de sota
        px = tros.point(lambda v: 0 if v > 200 else 255).getbbox()
        if px:
            tros = tros.crop((0, 0, tros.width, min(tros.height, px[3] + 20)))
        if tros.width > 1300:
            tros = tros.resize((1300, round(tros.height * 1300 / tros.width)), Image.LANCZOS)
        nom = f'figura-{num}.webp'
        tros.save(os.path.join(DIR, nom), 'WEBP', quality=70, method=6)
        figs.append({'pagina': i + 1, 'fitxer': nom, 'figura': num, 'titol': f'Figura {num}'})

# l'article que cita cada figura: «figures núm. 13a, 13b, 14a…», «figura 4», «(veure figures núm. 6, 7 i 8)»
cites = {}
for a in A:
    for m in re.finditer(r'figur(?:a|es)\s+((?:núm\.?\s*)?\d+[ab]?(?:\s*(?:,|i)\s*\d+[ab]?)*)', a['text'], re.I):
        for n in re.findall(r'(\d+)([ab]?)', re.sub(r'^núm\.?\s*', '', m.group(1))):
            cites.setdefault(str(int(n[0])) + n[1], []).append(a['n'])
for f in figs:
    arts = list(dict.fromkeys(cites.get(f['figura'], []) or cites.get(re.sub(r'[ab]$', '', f['figura']), [])))
    f['articles'] = arts
    f['article'] = arts[0] if arts else None
json.dump(figs, open('norma/sant-julia/figures.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'{len(figs)} figures: {[f["figura"] for f in figs]}; sense article: {[f["figura"] for f in figs if not f["article"]]}')
