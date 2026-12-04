# -*- coding: utf-8 -*-
"""Sant Julià de Lòria: les fitxes de les unitats i polígons d'actuació del POUPSJL, llegides per OCR.

Les fitxes («Regulació dels polígons d'actuació») són escanejades. La base són les del decret del 7-7-2021 (BOPA núm. 87,
pàgines 113-382: SUCS-N, SUNC, SUNC-N, SUCS-U i SURB); les modificacions posteriors en substitueixen o n'afegeixen:
  - M2022 (decret del 2-11-2022): SUNC-01 i les SURB de la Peguera (usos);
  - M2023B (decret del 22-11-2023): fitxes de SURB (pàgines 19-39);
  - M2024 (decret del 20-6-2024): SURB-141, nova.

Per a cada pàgina: OCR amb tesseract (TSV, 300 ppp, en gris) i, per al codi de la fitxa, un segon OCR del rètol a 600 ppp
amb només lletres i xifres de codi. De la part de dalt només es llegeix la columna esquerra (la dreta és el mapa de
situació). Es llegeixen els camps «Aspectes generals», «Observacions» i «Ordinacions de normativa subsidiària».
La imatge de cada pàgina es desa reduïda (WebP) a static/sant-julia/fitxes/: és l'original que es mostra a la web.

L'OCR pot tenir errors: les correccions manuals es posen a scripts/sant-julia/fitxes-correccions.json ({id: {camp: valor}}).

    python3 scripts/sant-julia/fitxes.py DIRECTORI_DOCS DIRECTORI_OCR
      DIRECTORI_OCR/t21/pNNN.tsv (decret 2021), tm/p22, tm/n23, tm/s24 (modificacions)
"""
import io, json, os, re, subprocess, sys, collections
import pymupdf
from PIL import Image

DOCS, OCR = sys.argv[1], sys.argv[2]
IMG = 'static/sant-julia/planols'
os.makedirs(IMG, exist_ok=True)
for _f in os.listdir(IMG):
    if _f.endswith('.webp'):
        os.remove(os.path.join(IMG, _f))
NN = lambda t: re.sub(r'\s+', ' ', t or '').strip()
TMP = '/tmp/_codisj'
ENV = {**os.environ, 'OMP_THREAD_LIMIT': '1'}

FONTS = [  # (id de font, pdf, directori OCR, pàgines 1-indexades, data)
    ('M2021', '2021-07-07_mod_definitiva.pdf', 't21', range(113, 383), '2021-08-04'),
    ('M2022', '2022-11-02_mod_definitiva_puntual.pdf', 'tm/p22', range(2, 8), '2022-11-09'),
    ('M2023B', '2023-11-22_mod_definitiva.pdf', 'tm/n23', range(19, 40), '2023-11-29'),
    ('M2024', '2024-06-20_adaptacio_definitiva_SURB-141.pdf', 'tm/s24', range(3, 4), '2024-06-26'),
]


def paraules(f):
    W = []
    for l in open(f, encoding='utf-8').read().split('\n')[1:]:
        c = l.split('\t')
        if len(c) < 12 or not c[11].strip() or float(c[10]) < 0:
            continue
        x, y, w, h = map(int, c[6:10])
        W.append({'k': (c[2], c[3], c[4]), 'x': x, 'y': y, 'w': w, 'h': h, 't': c[11]})
    return W


def linies(W, f=lambda w: True):
    L = collections.OrderedDict()
    for w in W:
        if f(w):
            L.setdefault(w['k'], []).append(w)
    out = [(min(w['y'] for w in ws), min(w['x'] for w in ws), ' '.join(w['t'] for w in sorted(ws, key=lambda w: w['x']))) for ws in L.values()]
    return sorted(out)


def codi_ocr(p, W, clip):
    """el rètol de la fitxa (a la dreta de «…D'ACTUACIÓ»), llegit de nou a 600 ppp"""
    k = next((w for w in W if re.search(r"ACTUACI", w['t']) and w['y'] < 600), None)
    if k is None:
        return None, None
    rest = [w for w in W if w['k'] == k['k'] and w['x'] > k['x']]
    if not rest:
        return None, None
    s = 300 / 72
    x0, x1 = min(w['x'] for w in rest) - 10, max(w['x'] + w['w'] for w in rest) + 10
    y0, y1 = min(w['y'] for w in rest) - 10, max(w['y'] + w['h'] for w in rest) + 10
    r = pymupdf.Rect(clip.x0 + x0 / s, clip.y0 + y0 / s, clip.x0 + x1 / s, clip.y0 + y1 / s)
    p.get_pixmap(dpi=600, colorspace=pymupdf.csGRAY, clip=r).save(TMP + '.png')
    t = subprocess.run(['tesseract', TMP + '.png', '-', '--psm', '7', '-c', 'tessedit_char_whitelist=SUCRBNAPEOTDI-0123456789'],
                       capture_output=True, text=True, env=ENV).stdout.strip()
    return t, ' '.join(w['t'] for w in rest)


def normalitza(c):
    """«SUCS-U-O7-B1» → SUCS-U-07-B1; «SURB-O03» → SURB-003; «SUNC-N-I12» → SUNC-N-12"""
    if not c:
        return None
    c = c.upper().replace('—', '-').replace('–', '-').replace(' ', '')
    m = re.match(r'^(SUCS-N|SUCS-U|SUNC-N|SUNC|SURB|SUCS|SUC)-?(.*)$', c)
    if not m:
        return None
    pre, resta = m.group(1), m.group(2).strip('-')
    resta = re.sub(r'(?<![A-Z])O(?=\d|$|-)', '0', resta)          # O en lloc de 0
    resta = re.sub(r'^[IT](?=\d)', '', resta)                         # «I12», «T12»
    resta = resta.replace('O', '0')
    m2 = re.match(r'^(\d+)(?:-?([A-F])(\d?))?(?:-([A-F]\d?))?$', resta)
    if not m2:
        return f'{pre}-{resta}?'
    num, lt, ln, suf = m2.groups()
    num = num.lstrip('0') or '0'
    amp = 3 if pre == 'SURB' else 2
    out = f'{pre}-{int(num):0{amp}d}' + (lt or '') + (ln or '')
    if suf:
        out += '-' + suf
    return out


def m2(t):
    m = re.search(r'([\d][\d.]*\d|\d)', t or '')
    return float(m.group(1).replace('.', '')) if m else None


def neteja(t):
    t = NN(t)
    t = re.sub(r"\bm['\"’?²2]?\s*st\s*/\s*m['\"’?²2íi]?\s*s\b", 'm²st/m²s', t)
    t = re.sub(r"(\d)\s*m['\"’?]", r'\1 m²', t)
    t = re.sub(r'\bdel (10|15|20)[23Z%]\b', r'del \1 %', t)
    t = re.sub(r'\bparce\.?la\b', 'parcel·la', t, flags=re.I)
    t = t.replace('col.lectius', 'col·lectius').replace('parcel.lació', 'parcel·lació').replace('col.lectiu', 'col·lectiu')
    t = re.sub(r'\s+[|IJl]\s*$', '', t)
    return t


ETIQ = [('execucio', r'^Execuci[óo]'), ('sistema', r'^Sistema d.Ordenaci'), ('usos', r'^Usos autoritzats'),
        ('usos_provisionals', r'^Usos provisionals'), ('parcela_minima', r'^Parce\.?l?\.?la m[íi]nima'), ('facana_minima', r'^Fa[çc]ana m[íi]nima'),
        ('separacions', r'^Separaci[óo] a l[íi]mits'), ('densitat', r'^Densitat m[àa]xima'), ('ocupacio', r'^Ocupaci[óo]'),
        ('dimensio_maxima', r'^Dimensi[óo] m[àa]xima'), ('alcada', r'^Al[çc]ada'), ('edificabilitat', r'^Edificabilitat|^[ÍI]ndex')]


_DOCS = {}
CFILE = os.path.join(OCR, 'codis-cache.json')
CACHE = json.load(open(CFILE)) if os.path.exists(CFILE) else {}


def llegeix(pdf, pg, tsv):
    d = _DOCS.get(pdf) or _DOCS.setdefault(pdf, pymupdf.open(pdf))
    p = d[pg - 1]
    ims = [x for x in p.get_image_info() if x['width'] > 500]
    clip = pymupdf.Rect(ims[0]['bbox']) if ims else p.rect
    W = paraules(tsv)
    tot = ' '.join(w['t'] for w in W)
    if not re.search(r'REGULACI', tot):
        return None
    mp = re.search(r'P[àa]gina\s+(\d)\s+de\s+(\d)', tot)
    pag = (int(mp.group(1)), int(mp.group(2))) if mp else (1, 1)
    sit = next((w for w in W if w['t'].startswith('Situaci')), None)
    xs = sit['x'] - 15 if sit else 10 ** 6
    emp = next((w for w in W if w['t'].startswith('Empla')), None)
    ye = emp['y'] if emp else 10 ** 6
    ordw = next((w for w in W if w['t'].startswith('Ordinacions')), None)
    yo = ordw['y'] if ordw else (0 if pag[0] > 1 else 10 ** 6)
    peu = next((w for w in W if w['t'] == 'Pàgina' or w['t'] == 'Pagina'), None)
    yp = peu['y'] - 10 if peu else 10 ** 6
    dalt = linies(W, lambda w: w['x'] < xs and w['y'] < ye)
    baix = linies(W, lambda w: yo - 5 <= w['y'] < yp and not (pag[0] == 1 and w['y'] < yo))
    if pag[0] > 1:     # segona pàgina: tot el que hi ha entre el rètol i el peu
        tit = next((w for w in W if re.search(r'ACTUACI', w['t'])), None)
        baix = linies(W, lambda w: (tit['y'] + 40 if tit else 0) < w['y'] < yp)
    ck = f'{os.path.basename(pdf)}:{pg}'
    if ck not in CACHE:
        CACHE[ck] = codi_ocr(p, W, clip)
    c_ocr, c_brut = CACHE[ck]
    tk = 'dalt:' + ck
    if tk not in CACHE and pag[0] == 1:     # el bloc «Aspectes generals», a 400 ppp: les xifres hi surten més netes
        c = pymupdf.Rect(clip.x0, clip.y0 + clip.height * 0.08, clip.x0 + clip.width * 0.58, clip.y0 + clip.height * 0.30)
        p.get_pixmap(dpi=400, colorspace=pymupdf.csGRAY, clip=c).save(TMP + 'd.png')
        CACHE[tk] = subprocess.run(['tesseract', TMP + 'd.png', '-', '-l', 'cat', '--psm', '6'], capture_output=True, text=True, env=ENV).stdout
    D2 = CACHE.get(tk, '')
    f = {'pagina': pg, 'pagines_de': pag, 'codi_ocr': c_ocr, 'codi_brut': c_brut}
    D = '\n'.join(t for _, _, t in dalt)
    f['classe'] = next((neteja(t) for _, _, t in dalt if re.match(r'^S[òo]l\s', t)), None)
    for camp, pat in [('nucli', r'Nucli:\s*(.+)'), ('urbanitzacio', r'Nom de la Urbanitzaci[óo]:\s*(.+)'), ('classificacio', r'Classificaci[óo] del s.l:\s*(.+)'),
                      ('resolucio', r'N[úu]mero de resoluci[óo]:\s*(.+)'), ('decret', r'Decret d.aprovaci[óo][^:]*:\s*[—-]?\s*(.+)'), ('bopa', r'^BOPA\s*:\s*(.+)')]:
        m = re.search(pat, D, re.M)
        if m:
            f[camp] = neteja(m.group(1))
    def xifra(pat):
        for txt in (D2, D):
            m = re.search(pat + r'\s*:?\s*[—-]*\s*(\d[\d.,]*\d|\d)', txt or '')
            if m:
                return m.group(1)
        return None
    v = xifra(r'Superf[íi]cie de (?:la|\w) unitat d.actuaci[óo]')
    f['superficie_m2'] = m2(re.sub(r'[,.](?=\d{3}\b)', '', v)) if v else None
    v = xifra(r'Coeficient brut d.edificabilitat')
    f['coeficient'] = v.replace('.', ',') if v else None
    v = xifra(r'Sostre \S+ m[àaòo]xim')
    f['sostre_m2'] = m2(re.sub(r'[,.](?=\d{3}\b)', '', v)) if v else None
    try:
        cc = float(f['coeficient'].replace(',', '.'))
        if f['superficie_m2'] and f['sostre_m2'] and abs(f['superficie_m2'] * cc / f['sostre_m2'] - 1) > 0.05:
            f['revisar'] = 'superfície × coeficient no dona el sostre: cal revisar les xifres amb la fitxa original'
    except (AttributeError, ValueError):
        pass
    mo = re.search(r'Observacions\s*\n(.*)', D, re.S)
    f['observacions'] = neteja(mo.group(1)) if mo else ''
    # ordinacions: «Etiqueta: valor» i les línies de continuació
    camps, lliure, act = {}, [], None
    for _, x, t in baix:
        t = re.sub(r'^Ordinacions de normativa subsidi.ria\s*', '', t)
        t = re.sub(r'^[^A-Za-zÀ-ú(]{1,4}\s*(?=[A-ZÀ-Ú])', '', t)          # «— Execució», «a) Sistema»: brossa de l'OCR al marge
        t = re.sub(r'^[a-z]\)\s*(?=[A-Z])', '', t)
        t = re.sub(r'\s+[—\-|]+\s*$', '', t)
        if not t.strip() or re.match(r'^[—\-_ ]+$', t):
            continue
        e = next((k for k, pat in ETIQ if re.match(pat, t)), None)
        if e:
            v = t.split(':', 1)[1] if ':' in t else re.sub(ETIQ[[k for k, _ in ETIQ].index(e)][1], '', t)
            if e in camps:
                camps[e] += ' ' + v
            else:
                camps[e] = v
            act = e
        elif act and x > 600 and not re.match(r"^(El percentatge|Es permet|No es permet|En aquest|La cessi|Les |Aquest)", t):
            camps[act] += ' ' + t
        else:
            act = None
            lliure.append(t)
    f['ordinacions'] = {k: neteja(v) for k, v in camps.items()}
    f['altres'] = neteja(' '.join(lliure))
    # la imatge
    im = Image.open(io.BytesIO(p.get_pixmap(dpi=150, clip=clip, colorspace=pymupdf.csGRAY).tobytes('png')))
    f['_im'] = im
    return f


fitxes, ordre = {}, []
for font, pdf, dr, pags, data in FONTS:
    ant = None
    for pg in pags:
        tsv = os.path.join(OCR, dr, f'p{pg:03d}.tsv')
        if not os.path.exists(tsv):
            print('falta OCR', tsv); continue
        f = llegeix(os.path.join(DOCS, pdf), pg, tsv)
        if f is None:
            continue
        if f['pagines_de'][0] > 1 and ant:          # continuació de la fitxa anterior
            ant['pagines'].append(pg)
            ant['_ims'].append(f['_im'])
            for k, v in f['ordinacions'].items():
                ant['ordinacions'][k] = (ant['ordinacions'].get(k, '') + ' ' + v).strip()
            ant['altres'] = (ant['altres'] + ' ' + f['altres']).strip()
            continue
        codi = normalitza(f['codi_ocr']) or normalitza(f['codi_brut']) or f"?{font}:{pg}"
        f.update(font=font, data=data, pdf=pdf, pagines=[pg], _ims=[f.pop('_im')], codi=codi)
        ant = f
        fitxes.setdefault(codi, []).append(f)
        ordre.append(codi)

json.dump(CACHE, open(CFILE, 'w'), ensure_ascii=False)
# correccions manuals i consolidació (la darrera font guanya; l'anterior queda a l'historial)
COR = json.load(open('scripts/sant-julia/fitxes-correccions.json', encoding='utf-8')) if os.path.exists('scripts/sant-julia/fitxes-correccions.json') else {}
REN = COR.pop('_codis', {})        # «font:pàgina» → codi correcte
out = {}
for codi, fs in fitxes.items():
    for f in fs:
        c = REN.get(f"{f['font']}:{f['pagina']}", codi)
        out.setdefault(c, []).append(f)
NOM = {'M2022': 'modificació puntual del 2-11-2022 (BOPA núm. 132)', 'M2023B': 'modificació del 22-11-2023 (BOPA núm. 146)',
       'M2024': 'adaptació del 20-6-2024 (BOPA núm. 72)'}
res = []
for codi, fs in out.items():
    fs.sort(key=lambda f: f['data'])
    uniq = []
    for f in fs:          # la mateixa fitxa publicada dues vegades al mateix BOPA: es queda la primera
        if uniq and uniq[-1]['font'] == f['font']:
            uniq[-1].setdefault('duplicada', []).append(f['pagina']); continue
        uniq.append(f)
    fs = uniq
    v = fs[-1]
    id_ = re.sub(r'[^A-Za-z0-9]+', '_', codi).strip('_')
    for k, im in enumerate(v['_ims']):
        if im.width > 1000:
            im = im.resize((1000, round(im.height * 1000 / im.width)), Image.LANCZOS)
        im.save(os.path.join(IMG, f'{id_}{"" if k == 0 else "-" + str(k + 1)}.webp'), 'WEBP', quality=55, method=6)
    cls = re.match(r'^(SUCS-N|SUCS-U|SUNC-N|SUNC|SURB|SUCS|SUC)', codi or '')
    r = {'id': id_, 'nom': codi, 'cls': cls.group(1) if cls else None, 'classe': v['classe'], 'font': v['font'],
         'pagines': v['pagines'], 'pdf': v['pdf'], 'imatges': [f'{id_}{"" if k == 0 else "-" + str(k + 1)}.webp' for k in range(len(v['_ims']))],
         **{k: v.get(k) for k in ('nucli', 'urbanitzacio', 'classificacio', 'resolucio', 'decret', 'bopa', 'superficie_m2', 'coeficient', 'sostre_m2', 'revisar')
            if v.get(k) is not None},
         'observacions': v['observacions'], 'ordinacions': v['ordinacions'], 'altres': v['altres']}
    if len(fs) > 1:
        r['historial'] = [{'per': f2['font'], 'data': f2['data'], 'tipus': 'substituïda',
                           'nota': f"Fitxa substituïda per la {NOM.get(v['font'], v['font'])}."} for f2 in fs[1:]]
        r['abans'] = [{k: f2.get(k) for k in ('font', 'pagines', 'superficie_m2', 'coeficient', 'sostre_m2', 'ordinacions', 'altres', 'observacions')} for f2 in fs[:-1]]
    elif v['font'] != 'M2021':
        r['historial'] = [{'per': v['font'], 'data': v['data'], 'tipus': 'nova', 'nota': f"Fitxa nova de la {NOM.get(v['font'], v['font'])}."}]
    for k, val in (COR.get(id_) or {}).items():
        if isinstance(val, dict) and isinstance(r.get(k), dict):
            r[k].update(val)
        else:
            r[k] = val
    res.append(r)
res.sort(key=lambda r: (r['nom'] or '~'))
json.dump(res, open('norma/sant-julia/fitxes.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
dub = [r['nom'] for r in res if not r['nom'] or r['nom'].endswith('?')]
print(f"{len(res)} fitxes; per classe: {dict(collections.Counter(r['cls'] for r in res))}; codis dubtosos: {dub}")
print('modificades:', [r['nom'] for r in res if r.get('historial')])
print('sense superfície:', [r['nom'] for r in res if not r.get('superficie_m2')])
