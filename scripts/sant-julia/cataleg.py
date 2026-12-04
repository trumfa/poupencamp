# -*- coding: utf-8 -*-
"""Sant Julià de Lòria: el catàleg comunal del POUPSJL (document e) del POUP del 2015) amb l'ampliació del 2025.

El catàleg és a les pàgines 504-534 del BOPA núm. 83 del 9-12-2015, escanejat (OCR amb tesseract, TSV):
  - pàgines 505-509: els tres grups (A, béns d'interès cultural; B, béns amb entorn de prohibició; C, béns amb entorn
    d'avís), amb la llista d'elements, les zones arqueològiques i les proteccions de cada grup;
  - pàgines 510-534: una fitxa per element (adreça, lloc, accés, època, estil, estat de conservació). No es copia l'autor.
La modificació del 25-6-2025 (BOPA núm. 80) hi afegeix el conjunt de cal Rafeló i la fàbrica Reig, i la fàbrica CATSA.

    python3 scripts/sant-julia/cataleg.py DIRECTORI_OCR_CATALEG
"""
import collections, json, os, re, sys

OCR = sys.argv[1]
NN = lambda t: re.sub(r'\s+', ' ', t or '').strip()
GRUPS = {'A': "Béns d'interès cultural (Llei del patrimoni cultural)", 'B': 'Béns amb entorn de prohibició', 'C': "Béns amb entorn d'avís"}
PROT = {
    'A': "Entorn de protecció: mentre no es delimiti expressament, un radi de 20 m des del perímetre exterior del monument; "
         "mentre no es dictin els decrets de delimitació, no s'hi pot fer cap construcció nova ni cap ampliació de volum.",
    'B': "Es manté l'entorn de prohibició de qualsevol edificació a la zona grafiada a la fitxa. Les edificacions afectades conserven "
         "el volum actual i qualsevol obra requereix informe previ favorable del Ministeri de Cultura; els solars afectats no poden "
         "tenir edificació nova.",
    'C': "Han de conservar l'aparença exterior, però es poden rehabilitar per dins. Els edificis del voltant s'han de compondre "
         "tenint en compte les façanes del bé, i els projectes de l'entorn necessiten un informe favorable del Ministeri de Cultura.",
}


def linies(f, xmax=None):
    L = collections.OrderedDict()
    for l in open(f, encoding='utf-8').read().split('\n')[1:]:
        c = l.split('\t')
        if len(c) < 12 or not c[11].strip() or float(c[10]) < 0:
            continue
        x, y = int(c[6]), int(c[7])
        if xmax and x > xmax:
            continue
        L.setdefault((c[2], c[3], c[4]), []).append((x, y, c[11]))
    return [(min(w[1] for w in ws), ' '.join(w[2] for w in sorted(ws))) for ws in L.values()]


# ---- llistes (pàgines 505-509)
text = '\n'.join(t for p in range(505, 510) for _, t in linies(os.path.join(OCR, f'p{p}.tsv')))
elements = []
for m in re.finditer(r'^([ABC])-\s?([0-9S]{1,2})\.\s*(.+?)\.?$', text, re.M):
    g, n = m.group(1), int(m.group(2).replace('S', '5'))
    sub = 'Paisatge' if g == 'A' and n == 10 else 'Monument' if g in 'AB' else ('Edifici' if n <= 5 else 'Element urbà')
    elements.append({'codi': f'{g}-{n}', 'grup': GRUPS[g], 'tipus': sub, 'denominacio': NN(m.group(3)), 'proteccio': PROT[g]})
za = re.search(r'Zones arqueol.giques:(.*?)B\.-', text, re.S).group(1)
for m in re.finditer(r'^(\d{1,2})\.\s*(.+?)(?=^\d{1,2}\.|\Z)', za, re.M | re.S):
    elements.append({'codi': f'ZA-{int(m.group(1))}', 'grup': GRUPS['A'], 'tipus': 'Zona arqueològica',
                     'denominacio': NN(m.group(2)).rstrip('.').replace('Bixessarti', 'Bixessarri').replace('Cova for a', 'Cova Fora'),
                     'proteccio': PROT['A']})

# ---- fitxes (pàgines 510-534)
def caps(t):
    """les fitxes són en majúscules: el text es talla a la primera paraula que no ho és (brossa de la foto i el plànol)"""
    out = []
    for w in t.split():
        if re.fullmatch(r"[A-ZÀ-ÚÇÏÜ0-9'’().,:/\-–]+", w) and not (len(w) <= 2 and w.isalpha() and w not in ('DE', 'I', 'EL', 'LA', 'A', 'S.', 'D', 'BO') and not re.fullmatch(r'[IVXLC]+', w)):
            out.append(w)
        elif re.fullmatch(r"[A-ZÀ-ÚÇ]\.?", w) and out:
            out.append(w)
        else:
            break
    return ' '.join(out)

PAG = dict(zip(range(510, 535), ['A-%d' % i for i in range(1, 11)] + ['B-%d' % i for i in range(1, 7)] + ['C-%d' % i for i in range(1, 10)]))
per_codi = {e['codi']: e for e in elements}
COR = {'A-3': {'adreca': 'Ctra. Secundària'}, 'B-3': {'lloc': 'Juberri'}, 'C-2': {'epoca': 'S. xx'}, 'C-7': {'adreca': 'Ctra. General'},
       'A-1': {'estil': 'Romànic - barroc - arquitectura religiosa contemporània'}}   # restes de l'OCR
CAMPS = [('adreca', r'ADRE[ÇC]A'), ('lloc', r'POBLE/LLOC'), ('acces', r'ACC[ÉE]S'), ('epoca', r'[ÈE]POCA'), ('estil', r'ESTIL'),
         ('estat', r'GLOBAL')]
for p, codi in PAG.items():
    f = os.path.join(OCR, f'p{p}.tsv')
    if not os.path.exists(f) or codi not in per_codi:
        continue
    xs = [int(l.split('\t')[6]) for l in open(f, encoding='utf-8').read().split('\n')[1:] if l.count('\t') >= 11 and l.split('\t')[11].strip()]
    L = [(y, caps(t)) for y, t in linies(f, xmax=0.75 * max(xs))]
    fx, act = {}, None
    for _, t in L:
        if re.match(r'^(AUTOR|ESTAT DE CONSERVACI)', t):
            act = None; continue
        c = next((k for k, pat in CAMPS if re.match(pat, t)), None)
        if c:
            fx[c] = t.split(':', 1)[1] if ':' in t else ''
            act = c if c in ('estil', 'epoca', 'adreca') else None
        elif act and re.match(r'^[A-ZÀ-Ú\'’ ,.-]{3,}$', t):
            fx[act] += ' ' + t
            act = None
    fx = {k: re.sub(r'\s+[A-Za-zÀ-ú,./]$', '', NN(v)) for k, v in fx.items()}
    fx = {k: v[0] + v[1:].lower() for k, v in fx.items() if len(v) > 2}
    PETITES = {'de', 'del', 'dels', 'la', 'les', 'i', 'a', 'el', 'núm', 'núm.'}
    for k in ('adreca', 'lloc'):
        if k in fx:
            fx[k] = ' '.join(w if w in PETITES or j == 0 and False else (w[:2].upper() + w[2:] if re.match(r"[dl]'", w) and False else w.capitalize())
                             if w not in PETITES else w for j, w in enumerate(fx[k].split()))
            fx[k] = re.sub(r"\b([DL])'(\w)", lambda m: m.group(1).lower() + "'" + m.group(2).upper(), fx[k]).replace(' . ', '. ')
    if 'epoca' in fx:
        fx['epoca'] = re.sub(r'\b([xvi]+)\b', lambda m: m.group(1).upper(), fx['epoca'])
    fx.update(COR.get(codi, {}))
    fx = {k: v for k, v in fx.items() if v}
    if fx:
        per_codi[codi]['fitxa'] = {**fx, 'pagina': p}

# ---- ampliació del 2025
for codi, nom, adreca, epoca, prot in [
        ('D-1', "Conjunt de l'antiga fàbrica de cal Rafeló i de la nova fàbrica de Tabacs Reig", 'Plaça del Comú i avinguda Verge de Canòlic, 38',
         '1909-1911 i 1957', 'Cal conservar-ne la volumetria i les façanes.'),
        ('D-2', 'Fàbrica de tabacs de la Cooperativa Andorrana de Tabacs (CATSA)', 'Avinguda Rocafort, 39', '1962',
         "Cal conservar-ne la volumetria i les façanes, i l'espai diàfan de la planta baixa de la nau.")]:
    elements.append({'codi': codi, 'grup': 'Ampliació del catàleg (2025)', 'tipus': 'Edifici industrial', 'denominacio': nom,
                     'proteccio': prot, 'fitxa': {'adreca': adreca, 'epoca': epoca},
                     'historial': [{'per': 'M2025A', 'data': '2025-07-02', 'tipus': 'afegit',
                                    'nota': "Afegit al catàleg per la modificació del 25-6-2025 (BOPA núm. 80): patrimoni de la indústria del tabac."}]})
json.dump({'_nota': "Catàleg comunal del POUPSJL (document e del POUP del 2015, BOPA núm. 83) amb l'ampliació del 2025. "
                    "Generat per scripts/sant-julia/cataleg.py (OCR). Els codis D-1 i D-2 són interns: el decret no en dona.",
           'elements': elements}, open('norma/sant-julia/cataleg.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f"{len(elements)} elements; amb fitxa: {sum(1 for e in elements if e.get('fitxa'))}; {collections.Counter(e['tipus'] for e in elements)}")
