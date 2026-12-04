# -*- coding: utf-8 -*-
"""Canillo: l'Ordinació del 26-3-2026 reguladora de les construccions provisionals en clau 7 (BOPA núm. 33/2026) a JSON.

Llegeix el PDF del BOPA (11 pàgines) i en fa:
  - articles.json: els articles 1 a 6 i les disposicions, partits en apartats;
  - figures/croquis-NN.webp i figures.json: els 11 croquis (dibuixos vectorials), retallats entre el darrer
    paràgraf de text i el peu «Croquis N. …», sense el peu (que va a «titol»).

    python3 scripts/canillo/ordinacio-clau-7.py ord7.pdf norma/canillo/ordinacio-clau-7

Cal  pip install pymupdf pillow
"""
import io, json, os, re, sys
import pymupdf
from PIL import Image, ImageChops

PDF, SORTIDA = sys.argv[1], sys.argv[2]
os.makedirs(os.path.join(SORTIDA, 'figures'), exist_ok=True)
doc = pymupdf.open(PDF)
CAP_Y = 84                                     # capçalera del BOPA (escut, data, número)
es_par = lambda t: t.startswith('(Veure') or len(re.findall(r"\b[a-zà-ú’']{3,}\b", t)) >= 3

linies, figures = [], []                       # linies: (pàgina, text) o ('CROQUIS', n, títol)
for np, p in enumerate(doc, 1):
    bl = [b for b in p.get_text('blocks') if b[1] >= CAP_Y and b[4].strip() not in ('POUP', 'Comú de Canillo') and not re.search(r'www\.bopa\.ad|Dipòsit legal', b[4])]
    caps = [b for b in bl if b[4].startswith('Croquis')]
    zones, prev = [], CAP_Y
    for c in caps:
        top = max([b[3] for b in bl if b[3] <= c[1] - 0.5 and b[1] >= prev - 1 and es_par(b[4]) and not b[4].startswith('Croquis')] + [prev])
        zones.append((top, c)); prev = c[3]
    # el croquis: es treu el text del peu i es retalla
    for w in p.get_text('words'):
        if any(w[5] == c[5] for c in caps): p.add_redact_annot(pymupdf.Rect(w[:4]) + (1, 1.5, -1, -1.5))
    p.apply_redactions(images=0, graphics=0)
    for top, c in zones:
        n = int(re.match(r'Croquis (\d+)', c[4]).group(1))
        titol = re.sub(r'\s+', ' ', c[4]).strip()
        pm = p.get_pixmap(clip=pymupdf.Rect(78, top + 1, 560, c[3] + 4), dpi=200)
        im = Image.open(io.BytesIO(pm.tobytes('png'))).convert('RGB')
        bb = ImageChops.difference(im, Image.new('RGB', im.size, 'white')).point(lambda v: 255 if v > 12 else 0).getbbox()
        if bb: im = im.crop((max(0, bb[0] - 12), max(0, bb[1] - 12), min(im.width, bb[2] + 12), min(im.height, bb[3] + 12)))
        if im.width > 1400: im = im.resize((1400, im.height * 1400 // im.width))
        fitxer = f'croquis-{n:02d}.webp'
        im.save(os.path.join(SORTIDA, 'figures', fitxer), 'WEBP', quality=80)
        figures.append({'pagina': np, 'fitxer': fitxer, 'titol': titol, 'n': n})
    # el text, sense les etiquetes dels croquis
    for b in bl:
        if any(top < b[1] and b[3] <= c[3] + 0.5 for top, c in zones):
            if b[4].startswith('Croquis'): linies.append(('CROQUIS', int(re.match(r'Croquis (\d+)', b[4]).group(1))))
            continue
        for l in b[4].split('\n'):
            if l.strip(): linies.append((np, l.rstrip()))

# s'ajunten les línies (guionet tou al final = paraula partida) i es parteix per articles
DISP = re.compile(r'^(Disposició (addicional primera|addicional segona|derogatòria|final primera))\.?\s*(.*)$')
NDISP = {'addicional primera': 'DA1', 'addicional segona': 'DA2', 'derogatòria': 'DD', 'final primera': 'DF1'}
articles, actual, inici = [], None, False
for l in linies:
    if l[0] == 'CROQUIS':
        for f in figures:
            if f['n'] == l[1]: f['article'] = actual['n']
        continue
    np, t = l
    m = re.match(r'^Article (\d+)\. (.+)$', t.strip())
    d = DISP.match(t.strip())
    ints = [a['n'] for a in articles if isinstance(a['n'], int)]
    if m and int(m.group(1)) == (ints[-1] + 1 if ints else 1) and not any(isinstance(a['n'], str) for a in articles):
        inici = True
        actual = {'n': int(m.group(1)), 'titol': m.group(2).strip(), 'pagina': np, 'cos': ''}; articles.append(actual); continue
    if d and inici:
        actual = {'n': NDISP[d.group(2)], 'titol': d.group(1), 'pagina': np, 'cos': d.group(3)}; articles.append(actual); continue
    if not inici: continue
    if re.match(r'^Canillo, \d', t.strip()): break
    c = actual['cos']
    actual['cos'] = c[:-1] + t.strip() if c.endswith('­') else (c + ('\n' if c else '') + t.strip())

# la línia de títol de les disposicions pot continuar a la línia següent
for a in articles:
    if isinstance(a['n'], str) and a['cos'] and not a['cos'].startswith('\n'):
        primera, _, resta = a['cos'].partition('\n')
        if a['n'] in ('DA1', 'DA2', 'DF1') and primera:
            a['titol'] += '. ' + primera.strip()
            # el títol de la DA2 ocupa dues línies
            if a['n'] == 'DA2' and resta.split('\n')[0].strip().startswith('consolidat'):
                l2, _, resta = resta.partition('\n'); a['titol'] += ' ' + l2.strip()
            a['cos'] = resta

ITEM = re.compile(r'^(\d+\.\d+\.|\d+\.|[a-i]\)|[ivx]+\))\s+')
for a in articles:
    ap, cur = [], None
    for l in a.pop('cos').split('\n'):
        l = l.strip()
        if not l: continue
        m = ITEM.match(l)
        if m or cur is None:
            cur = {'n': m.group(1) if m else '', 't': l[m.end():] if m else l}; ap.append(cur)
        else:
            sep = '' if cur['t'].endswith('­') else ('\n' if re.match(r'^[-–(]', l) else ' ')
            cur['t'] = cur['t'].rstrip('­') + sep + l
    for x in ap: x['t'] = re.sub(r'­', '', re.sub(r'[ \t]+', ' ', x['t'])).strip()
    a['apartats'] = ap
    a['text'] = '\n'.join((x['n'] + ' ' if x['n'] else '') + x['t'] for x in ap)

for a in articles: a['titol_doc'] = 'Ordinació'
json.dump(articles, open(os.path.join(SORTIDA, 'articles.json'), 'w'), ensure_ascii=False, indent=1)
json.dump([{k: f[k] for k in ('pagina', 'fitxer', 'article', 'titol') if k in f} for f in figures],
          open(os.path.join(SORTIDA, 'figures.json'), 'w'), ensure_ascii=False, indent=1)
print(len(articles), 'articles i disposicions ·', len(figures), 'croquis ·', [(a['n'], len(a['apartats'])) for a in articles])
print('croquis sense article:', [f['n'] for f in figures if 'article' not in f])
