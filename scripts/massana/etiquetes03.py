# -*- coding: utf-8 -*-
"""La Massana: les etiquetes de les unitats d'actuació («E-040», «A-04», «N-12») dels 30 fulls del plànol 03 (qualificació
del sòl, 1:2.000) de la 2a revisió (document 07, pàgines 9 a 38), situades al mapa amb data/massana/georef.json.

Els fulls són escanejats. Els codis hi són escrits amb el color del límit de la unitat (llegenda del plànol): vermell en
sòl urbanitzable, blau en sòl urbà consolidat i verd blavós en sòl urbà no consolidat. Es llegeixen per OCR (tesseract,
només lletres i xifres de codi) i es comproven contra la llista de fitxes. Serveixen per saber on és, aproximadament,
cada unitat (scripts/massana/perimetres-fitxa.py en treu el perímetre del plànol de la seva fitxa).

    python3 scripts/massana/etiquetes03.py 07_PLANOLS.pdf data/massana/etiquetes03.json

(Al plànol 03 no tots els límits entre unitats veïnes hi són dibuixats, i per això el perímetre no se'n pot treure
omplint: es fa servir el plànol de cada fitxa.)
"""
import json, os, re, subprocess, sys, tempfile
import numpy as np, cv2, pymupdf

PDF, SORTIDA = sys.argv[1], sys.argv[2]
ARREL = os.path.join(os.path.dirname(__file__), '..', '..')
G = json.load(open(os.path.join(ARREL, 'data', 'massana', 'georef.json')))['fulls']
FULLS = [a for a in sys.argv[sys.argv.index('--fulls') + 1:] if not a.startswith('--')] if '--fulls' in sys.argv else sorted(G, key=int)
fitxes = json.load(open(os.path.join(ARREL, 'norma', 'massana', 'fitxes.json'), encoding='utf-8'))
NOMS = {f['nom'] for f in fitxes}
TMP = tempfile.mkdtemp()


def normalitza(t):
    """el codi llegit → el nom d'una fitxa (o None)"""
    t = t.replace('—', '-').replace('–', '-')
    m = re.match(r'^(AE|AN|A|E|N)-?0*(\d{1,3})([a-dA-D]?)$', t)
    if not m: return None
    pre, n, suf = m.groups()
    for cand in (f'{pre}-{int(n):02d}{suf.lower()}', f'{pre}-{int(n):03d}{suf.lower()}', f'{pre}-{int(n):03d}{suf.upper()}',
                 f'{pre}-{int(n):02d}', f'{pre}-{int(n):03d}', f'{pre}-{n}{suf}'):
        if cand in NOMS: return cand
    return None


def etiquetes(mask):
    """OCR de les etiquetes d'un color: [(nom, x, y, w, h)] en píxels del full"""
    im = np.where(mask, 0, 255).astype(np.uint8)
    H, W = im.shape; T = 2500; res = []
    for y in range(0, H, T - 300):
        for x0 in range(0, W, T - 300):
            t = im[y:y + T, x0:x0 + T]
            if (t < 128).mean() < 0.0004: continue
            f = os.path.join(TMP, 't.png'); cv2.imwrite(f, t)
            o = subprocess.run(['tesseract', f, '-', '--psm', '11', 'tsv', '-c', 'tessedit_char_whitelist=AEN0123456789-abcd'],
                               capture_output=True, text=True, env={**os.environ, 'OMP_THREAD_LIMIT': '1'}).stdout
            for l in o.splitlines()[1:]:
                c = l.split('\t')
                if len(c) == 12 and (n := normalitza(c[11].strip())):
                    res.append((n, x0 + int(c[6]), y + int(c[7]), int(c[8]), int(c[9])))
    # la mateixa etiqueta llegida en dues rajoles que se solapen
    uniq = []
    for r in res:
        if not any(u[0] == r[0] and abs(u[1] - r[1]) < 40 and abs(u[2] - r[2]) < 40 for u in uniq): uniq.append(r)
    return uniq


out = []
d = pymupdf.open(PDF)
for pg in FULLS:
    p = d[int(pg) - 1]; pm = pymupdf.Pixmap(d, p.get_images(full=True)[0][0])
    a = np.frombuffer(pm.samples, np.uint8).reshape(pm.h, pm.w, pm.n)[..., :3]
    r, g, b = (a[..., i].astype(np.int16) for i in range(3))
    colors = {'verm': (r - g > 90) & (r - b > 90), 'blau': (b - r > 80) & (b - g > 60) & (b > 150),
              'verd': (g - r > 60) & (b - r > 60) & (abs(g - b) < 70)}
    Hh = int(a.shape[0] * 0.865)                       # sense el caixetí
    M, t = np.array(G[pg]['M']), np.array(G[pg]['t'])
    for c, m in colors.items():
        m = m.copy(); m[Hh:] = False
        for n, x, y, w, h in etiquetes(m):
            u = M @ np.array([x + w / 2, -(y + h / 2)]) + t
            out.append({'nom': n, 'color': c, 'pg': int(pg), 'x': round(float(u[0]), 1), 'y': round(float(u[1]), 1)})
    print(f'full {int(pg) - 8} (pàg. {pg}): {len(out)} etiquetes fins ara', flush=True)
json.dump(out, open(SORTIDA, 'w'), ensure_ascii=False)
noms = {o['nom'] for o in out}
print(len(noms), 'unitats amb etiqueta; sense:', sorted(NOMS - noms))
