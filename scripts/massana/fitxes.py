# -*- coding: utf-8 -*-
"""La Massana: les fitxes de les unitats d'actuació (2a revisió) a norma/massana/fitxes.json.

Els PDF (05a SUC, 05b SUNC, 05c SUBLE) són pàgines escanejades: una imatge A4 per fitxa, sense text. Es llegeixen
amb OCR (tesseract, català) per zones fixes de la pàgina:
  - el codi (N-01, C-…, U-…), a dalt a l'esquerra, i el quart, a sota;
  - la taula de sota el plànol: urbanització, conveni, desenvolupament, proximitat BIC/EPA, consideracions
    mediambientals, percentatge de cessió i la superfície de sòl per sistemes i per zones.
El percentatge de cessió es torna a llegir sol, només amb xifres i «%» (a la taula sencera surt «154» per «15%»).
Les pàgines en blanc (només amb la capçalera) es descarten i es diuen.

    python3 scripts/massana/fitxes.py SUC.pdf SUNC.pdf SUBLE.pdf > norma/massana/fitxes.json
"""
import io, json, re, subprocess, sys, tempfile, os
import pymupdf
from PIL import Image

SISTEMES = ['Comunicacions', 'Espais lliures', 'Equipaments comunitaris', 'Serveis tècnics', "Protecció d'aigües",
            'Verd privat', 'Cessió', 'Total']
ZONES = ['Casc antic', 'Urbana', 'Eixample urbà', 'Intermitja', 'Residencial', 'Serveis', 'Telecabina', 'Total']
CLS = {'SÒL URBÀ CONSOLIDAT': 'SUC', 'SÒL URBÀ NO CONSOLIDAT': 'SUNC', 'SÒL URBANITZABLE': 'SUBLE'}
TMP = tempfile.mkdtemp()


def ocr(im, psm=6, extra=()):
    f = os.path.join(TMP, 'x.png'); im.save(f)
    return subprocess.run(['tesseract', f, '-', '-l', 'cat', '--psm', str(psm), *extra], capture_output=True, text=True).stdout


def m2(t):
    m = re.search(r'([\d.]+(?:,\d+)?)\s*m', t or '')
    return float(m.group(1).replace('.', '').replace(',', '.')) if m else None


def aprox(etiq, text):
    """la posició d'una etiqueta a la línia, tolerant errors d'OCR (accents, apòstrofs)"""
    norm = lambda s: re.sub(r'[^a-z]', '', s.lower().replace('à', 'a').replace('è', 'e').replace('é', 'e').replace('í', 'i').replace('ò', 'o').replace('ó', 'o').replace('ú', 'u').replace('ü', 'u'))
    e = norm(etiq)
    paraules = text.split()
    for i in range(len(paraules)):
        for j in range(i + 1, min(len(paraules), i + 4) + 1):
            if norm(' '.join(paraules[i:j])) in (e, e.replace('aigues', 'aiges'), e.replace('aigues', 'aigies')):
                return i, j
    return None


ESQ_SUBLE = [('superficie_m2', "Superfície de la unitat d'actuació"), ('index_edificabilitat_net', 'Índex edificabilitat net'),
             ('sostre_maxim_residencial', 'Sostre màxim residencial'), ('sostre_maxim_activitat', "Sostre màxim d'activitat"),
             ('idoneitat_territorial', 'Idoneïtat territorial'), ('cessio_obligatoria', 'Cessió obligatòria')]
DRE_SUBLE = [('riscos_geologics', 'Afectació riscos geològics (Nivell)'), ('riscos_allaus', 'Afectació riscos allaus (Nivell)'),
             ('consideracions_mediambientals', 'Consideracions medioambientals'), ('proximitat_bic_epa', 'Proximitat BIC / EPA'),
             ('conveni', 'Conveni amb el Comú de La Massana'), ('zonificacions', 'Zonificacions')]


def fitxa_suble(im, taula, codi, quart, tit, font, pagina):
    """la taula de les fitxes de sòl urbanitzable: dues columnes d'etiqueta i valor, que es llegeixen per separat"""
    f = {'id': re.sub(r'[^A-Za-z0-9]+', '_', codi).strip('_'), 'nom': codi, 'quart': quart, 'cls': 'SUBLE', 'pagina': pagina, 'font': 'REV2-PRO-05c'}
    W, H = im.size
    norm = lambda x: re.sub(r'[^a-z]', '', x.lower().replace('ï', 'i').replace('í', 'i').replace('ò', 'o').replace('ó', 'o').replace('è', 'e').replace('é', 'e').replace('à', 'a').replace('ú', 'u'))
    for (x0, x1), etiqs in (((0, .445), ESQ_SUBLE), ((.452, 1), DRE_SUBLE)):
        col = ocr(im.crop((int(W * x0) + 10, int(H * .755), int(W * x1) - 10, int(H * .965))), 6)
        act = None
        for l in [l.strip() for l in col.split('\n') if l.strip()]:
            paraules = l.split()
            # l'etiqueta que hi coincideix en més paraules del començament (com a mínim dues; tolera errors d'OCR)
            millor = (0, None)
            for k, e in etiqs:
                ep = e.split()
                n = 0
                while n < min(len(ep), len(paraules)) and norm(paraules[n]) == norm(ep[n]):
                    n += 1
                if n >= min(2, len(ep)) and n > millor[0]:
                    millor = (n, k)
            if millor[1]:
                act = millor[1]
                f[act] = ' '.join(paraules[millor[0]:]).strip(' .:')
            else:
                if act and not re.match(r'^(DIN|E\s*1:)', l):
                    f[act] = (f.get(act, '') + ' ' + l).strip()
    if f.get('conveni'):
        f['conveni'] = re.sub(r'\bMassana\b', '', re.sub(r'^(de )?La\b', '', f['conveni'])).strip()   # l'etiqueta fa dues línies
    if f.get('superficie_m2') is not None:
        f['superficie_m2'] = m2(f['superficie_m2'])
    for k in ('sostre_maxim_residencial', 'sostre_maxim_activitat'):
        if isinstance(f.get(k), str) and m2(f[k]) is not None:
            f[k] = m2(f[k])
    c = f.get('cessio_obligatoria')
    if c and '%' not in c and (m := re.match(r'^(\d{1,2})[34]\b(.*)$', c)):
        f['cessio_obligatoria'] = m.group(1) + '%' + m.group(2)
        f['_revisar'] = 'percentatge de cessió deduït'
    return f


def fitxa(im, font, pagina):
    W, H = im.size
    codi = ocr(im.crop((20, 20, int(W * .2), int(H * .062))), 7).strip()
    q = ocr(im.crop((20, int(H * .04), int(W * .2), int(H * .11))), 6)
    q = [l.strip() for l in q.split('\n') if l.strip()]
    quart = next((q[k + 1] for k, l in enumerate(q[:-1]) if l.lower().startswith('quart')), q[-1] if q else '')
    tit = ocr(im.crop((int(W * .33), 20, int(W * .62), int(H * .075))), 6)
    taula = ocr(im.crop((0, int(H * .755), W, int(H * .965))), 6)
    if re.search(r'Superf.cie de la unitat', taula):
        return fitxa_suble(im, taula, codi, quart, tit, font, pagina)
    if not re.search(r'Urbanitzaci', taula):
        return None                      # pàgina en blanc: només la capçalera
    linies = [l.strip() for l in taula.split('\n') if l.strip()]
    f = {'id': re.sub(r'[^A-Za-z0-9]+', '_', codi).strip('_'), 'nom': codi, 'quart': quart.split('\n')[0].strip(),
         'cls': next((v for k, v in CLS.items() if k in tit.upper()), font), 'pagina': pagina, 'font': f'REV2-PRO-05{ {"SUC": "a", "SUNC": "b", "SUBLE": "c"}[font] }'}
    camps = [('urbanitzacio', 'Urbanització', 'Proximitat BIC/EPA', 'proximitat_bic_epa'),
             ('conveni', 'Conveni amb el Comú de La Massana', 'Consideracions mediambientals', 'consideracions_mediambientals'),
             ('desenvolupament', 'Desenvolupament', 'Percentatge de cessió obligatòria', 'cessio_obligatoria')]
    for l in linies:
        for k1, e1, e2, k2 in camps:
            if l.startswith(e1.split()[0]) and e2.split()[0] in l:
                a, b = l.split(e2.split()[0], 1)
                f[k1] = a[len(e1):].strip() if a.startswith(e1) else a.split(None, 1)[-1].strip()
                f[k2] = re.sub(r'^' + re.escape(' '.join(e2.split()[1:])), '', b.strip()).strip()
    # el percentatge de cessió, llegit sol: la paraula que hi ha a la dreta d'«obligatòria», ampliada
    if 'cessio_obligatoria' in f:
        y0 = int(H * .755)
        im.crop((0, y0, W, int(H * .965))).save(os.path.join(TMP, 't.png'))
        tsv = subprocess.run(['tesseract', os.path.join(TMP, 't.png'), '-', '-l', 'cat', '--psm', '6', 'tsv'], capture_output=True, text=True).stdout
        fila = [l.split('\t') for l in tsv.split('\n') if l.count('\t') >= 11]
        ob = next((c for c in fila if c[11].startswith('obligat')), None)
        if ob:
            top, alt = int(ob[7]), int(ob[9])
            cel = im.crop((int(W * .8), y0 + top - 12, W - 15, y0 + top + alt + 12))
            cel = cel.resize((cel.width * 3, cel.height * 3))
            t = ocr(cel, 7, ('-c', 'tessedit_char_whitelist=0123456789%,'))
            m = re.search(r'(\d{1,2}(?:,\d+)?)\s*%', t)
            if m:
                f['cessio_obligatoria'] = m.group(1) + '%'
            elif re.fullmatch(r'\s*(\d{1,2})4\s*', f['cessio_obligatoria']):
                f['cessio_obligatoria'] = f['cessio_obligatoria'].strip()[:-1] + '%'   # «%» llegit com a «4»
                f['_revisar'] = 'percentatge de cessió deduït'
    sis, zon = {}, {}
    zona = False
    for l in linies:
        if l.startswith('Total unitat'):
            f['superficie_m2'] = m2(l); continue
        if l.startswith('Sistemes'):
            l = l[len('Sistemes'):].strip()
        pz = aprox('Zones', l)
        if pz:
            w = l.split(); l = ' '.join(w[:pz[0]] + w[pz[1]:])
        # [sistema [valor]] [zona [valor]]
        w = l.split()
        ps = next(((s, aprox(s, ' '.join(w[:4]))) for s in SISTEMES if aprox(s, ' '.join(w[:4])) and aprox(s, ' '.join(w[:4]))[0] == 0), None)
        resta = l
        if ps:
            s, (i, j) = ps
            resta = ' '.join(w[j:])
            zz = next(((z, aprox(z, resta)) for z in ZONES if aprox(z, resta)), None)
            val = ' '.join(resta.split()[:zz[1][0]]) if zz else resta
            if m2(val) is not None:
                sis[s] = m2(val)
            if zz:
                z, (i2, j2) = zz
                v2 = ' '.join(resta.split()[j2:])
                if m2(v2) is not None:
                    zon[z] = m2(v2)
    f['sistemes_m2'] = {k: v for k, v in sis.items() if k != 'Total'}
    f['zones_m2'] = {k: v for k, v in zon.items() if k != 'Total'}
    f['total_sistemes_m2'] = sis.get('Total')
    f['total_zones_m2'] = zon.get('Total')
    # comprovació: sistemes + zones = total de la unitat
    if f.get('superficie_m2') and f['total_sistemes_m2'] is not None and f['total_zones_m2'] is not None:
        tot = f['total_sistemes_m2'] + f['total_zones_m2']
        f['quadra'] = abs(tot - f['superficie_m2']) < 2 or abs(tot + (sis.get('Cessió') or 0) - f['superficie_m2']) < 2
    elif f.get('superficie_m2') is None and f['total_sistemes_m2'] is not None and f['total_zones_m2'] is not None:
        f['superficie_m2'] = f['total_sistemes_m2'] + f['total_zones_m2']
        f['_revisar'] = 'superfície total no llegida: suma de sistemes i zones'
    if f.get('quadra') is False:
        f['_revisar'] = 'els totals llegits no sumen la superfície de la unitat'
    return f


def text_fitxa(p):
    """la segona pàgina d'una fitxa (text real): àmbit, determinacions fonamentals i altres prescripcions"""
    t = p.get_text().replace('\u00ad', '').replace('\t', ' ')
    seccions, act = {}, None
    for l in t.split('\n'):
        l = l.strip()
        cap = re.sub(r'\s+', ' ', l).upper()
        if cap in ('ÀMBIT', 'DETERMINACIONS FONAMENTALS DE L’ORDENACIÓ', "DETERMINACIONS FONAMENTALS DE L'ORDENACIÓ",
                   'ALTRES PRESCRIPCIONS', 'IDONEÏTAT TERRITORIAL', 'PROTECCIONS I RISCOS', 'OBJECTIUS', 'CONDICIONS DE GESTIÓ'):
            act = cap.capitalize().replace('’', "'"); seccions.setdefault(act, ''); continue
        if act and l and l.upper() == l and re.search(r'[A-ZÀ-Ú]{3}', l) and len(l) < 70:
            seccions[act] = (seccions[act] + f'\n\n**{l.capitalize()}**\n').lstrip(); continue     # subapartat («SISTEMA VIARI», «CESSIÓ 15%»)
        if act and l:
            seccions[act] = (seccions[act] + (' ' if seccions[act] and not seccions[act].endswith('\n') else '') + l).strip()
    seccions.pop('Àmbit', None)
    seccions = {k: re.sub(r'\n{3,}', '\n\n', v).strip() for k, v in seccions.items()}
    return {k: (v if v not in ('-', '–') else '') for k, v in seccions.items()}


fitxes, blanques = [], []
for pdf in sys.argv[1:]:
    font = 'SUBLE' if 'suble' in pdf.lower() else 'SUNC' if 'sunc' in pdf.lower() else 'SUC'
    doc = pymupdf.open(pdf)
    for i, p in enumerate(doc):
        ims = p.get_images(full=True)
        if i == 0 or not ims:          # la portada (amb la signatura digital, que no es copia)
            continue
        if len(p.get_text().strip()) > 50:
            # segona pàgina d'una fitxa: el codi és a la capçalera (imatge)
            im = Image.open(io.BytesIO(p.get_pixmap(dpi=200).tobytes('png'))).convert('L')
            W, H = im.size
            codi = ocr(im.crop((15, 15, int(W * .2), int(H * .062))), 7).strip()
            dest = next((f for f in reversed(fitxes) if f['nom'] == codi), fitxes[-1] if fitxes else None)
            if dest is not None:
                dest.setdefault('text', {}).update(text_fitxa(p))
                dest.setdefault('pagines', [dest['pagina']]).append(i + 1)
                if dest['nom'] != codi:
                    dest['_revisar'] = f'pàgina {i + 1} amb codi {codi}'
            continue
        im = Image.open(io.BytesIO(pymupdf.Pixmap(doc, ims[0][0]).tobytes('png'))).convert('L')
        f = fitxa(im, font, i + 1)
        if f is None:
            blanques.append(f'{font} p.{i + 1}')
            continue
        fitxes.append(f)
        print(f'{font} p.{i + 1}: {f["nom"]} · {f.get("superficie_m2")} m² · quadra={f.get("quadra")}', file=sys.stderr)

ids = [f['id'] for f in fitxes]
for k in {x for x in ids if ids.count(x) > 1}:
    n = 0
    for f in fitxes:
        if f['id'] == k:
            n += 1
            if n > 1:
                f['id'] = f'{k}_{n}'
print(json.dumps(fitxes, ensure_ascii=False, indent=1))
print(f'{len(fitxes)} fitxes; pàgines en blanc: {", ".join(blanques)}', file=sys.stderr)
