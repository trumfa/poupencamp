# -*- coding: utf-8 -*-
"""Canillo: les fitxes urbanístiques del POUPC, de la modificació 5 (text refós, BOPA 33/2026) a JSON.

La modificació 5 publica tot el pla en un sol document de 714 pàgines: normes (vol. II), fitxes del
sòl urbà (IIIa polígons d'actuació, IIIb unitats SUC i SUNC), fitxes del sòl urbanitzable (IVa, IVb)
i plànols d'ordenació (vol. V). Cada fitxa comença en una pàgina de text que acaba amb el títol
(«PA- 21», «UA- SUC 137-PP», «UA- SUNC - 54», «UA- SUBLE – 4.1»…); les SUNC i SUBLE porten el
plànol en una pàgina a part, just abans. Aquest guió:

  - parteix el document en fitxes i en treu el títol, la classificació i les pàgines;
  - separa cada fitxa en apartats (Àmbit, Objectius, Condicions d'ordenació…, Gestió, Riscos…);
  - n'extreu la superfície, les subunitats, les claus (5.2, 6.1…) i els béns protegits.

    python scripts/canillo-fitxes.py M05.pdf norma/canillo/fitxes.json

Cal  pip install pymupdf
"""
import json, re, sys, unicodedata
import pymupdf

PDF, SORTIDA = sys.argv[1], sys.argv[2]
BOPA = {'num': '33', 'data': "1 d'abril del 2026", 'mod': 'M05'}
VOLUMS = [(130, 229, 'IIIa'), (230, 330, 'IIIb'), (331, 510, 'IVa'), (511, 680, 'IVb')]

# errades de l'original revisades a mà: {fitxa: (superfície bona, nota)}
CORR_SUP = {'PA-21': (882.43, "La taula de la fitxa original diu 82,43 m², però el text de l'àmbit diu 882,43 m². Aquí es fa servir la xifra del text; en cas de dubte, consulteu el Comú.")}

doc = pymupdf.open(PDF)
CAP = re.compile(r'^\s*COMÚ DE CANILLO\s*\n\s*\d+/\d+\s*\n\s*www\.bopa\.ad\s*\n.*?\n\s*Núm\.\s*\d+\s*\n.*?Dipòsit legal: AND\.2-2015\s*\n', re.S)
MOD = re.compile(r"^\s*Modificació nº \d del Pla d.[Oo]rdenació i urbanisme de la parròquia de Canillo\s*\n")
def text(i):
    t = CAP.sub('', doc[i - 1].get_text())
    return MOD.sub('', t)

TITOL = re.compile(r'^(PA-?\s*[A-Z]?\d+(?:\.\d+)?[a-z]?|UA-?\s*SUC\b.*|SUC\b.*|UA-?\s*SUNC\b.*|SUNC\b.*|UA-?\s*SUBLE\b.*|SUBLE\b.*)$')
ESCALA = re.compile(r'^E\.\s*1/\d+')
def linies(t): return [l.strip() for l in t.split('\n') if l.strip()]
def es_planol(ls): return bool(ls) and any(ESCALA.match(l) for l in ls[-3:])

def norm_titol(t):
    t = t.replace('–', '-').replace('—', '-').replace('’', "'")
    t = re.sub(r'\s+', ' ', t).strip().rstrip('.')
    m = re.match(r'^PA-?\s*(.+)$', t)
    if m: return 'PA', 'PA-' + m.group(1).replace(' ', '')
    m = re.match(r'^(?:UA-?\s*)?(SUC|SUNC|SUBLE)\s*-?\s*(.*)$', t, re.I)
    if m:
        cls, resta = m.group(1).upper(), m.group(2).strip(' -')
        return cls, (cls + ' ' + resta).strip()
    return '?', t

def ident(nom):
    s = unicodedata.normalize('NFD', nom)
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn').upper()
    return re.sub(r'[^A-Z0-9]+', '_', s).strip('_')

APARTATS = ['PARÀMETRES REGULADORS', 'PARÀMETRES PER AL DESENVOLUPAMENT DE L’ÀMBIT', 'ÀMBIT', 'OBJECTIUS',
            'CONDICIONS D’ORDENACIÓ, EDIFICACIÓ I ÚS', 'CONDICIONS DE GESTIÓ', 'FACTORS AMBIENTALS, RISCOS I HIDROLOGIA',
            'FACTORS AMBIENTALS', 'RISCOS', 'HIDROGRAFIA', 'PATRIMONI CULTURAL', 'ALTRES DETERMINACIONS', 'OBSERVACIONS']
SUBAP = ['Sistema viari', 'Cessió', 'Cessions', 'Condicions d’ordenació i de l’edificació', 'Condicions d’ordenació i edificació',
         'Condicions d’ús', 'Altres condicions', 'Pla sectorial d\'infraestructures energètiques d\'Andorra', 'Aprofitament',
         'Condicions d’edificació', 'Sistema d’ordenació']

def parteix(cos):
    """el text de la fitxa, en apartats {títol: text}"""
    pat = re.compile(r'^\s*(' + '|'.join(re.escape(a) for a in APARTATS) + r')\s*:?\s*$', re.M)
    trossos = pat.split(cos)
    ap = {'_inici': trossos[0].strip()}
    for k in range(1, len(trossos), 2):
        nom = trossos[k].strip()
        ap[nom] = (ap.get(nom, '') + '\n' + trossos[k + 1]).strip()
    return ap

def subparteix(t):
    pat = re.compile(r'^\s*(' + '|'.join(re.escape(a) for a in SUBAP) + r')\s*:\s*', re.M)
    trossos = pat.split(t)
    out = {}
    if trossos[0].strip(): out['_'] = trossos[0].strip()
    for k in range(1, len(trossos), 2): out[trossos[k].strip()] = trossos[k + 1].strip()
    return out

def net(t): return re.sub(r'\s+', ' ', t.replace('­ ', '').replace('­', '')).strip()
def num(s):
    s = s.strip().replace(' ', '')
    if re.match(r'^\d{1,3}(\.\d{3})+(,\d+)?$', s): s = s.replace('.', '').replace(',', '.')
    elif re.match(r'^\d{1,3}(\.\d{3})+\.\d{2}$', s): s = s.replace('.', '', s.count('.') - 1)     # 2.787.92
    else: s = s.replace(',', '.')
    try: return float(s)
    except ValueError: return None

fitxes = []
for p0, p1, vol in VOLUMS:
    actual, planol_pendent = None, None
    for i in range(p0, p1 + 1):
        t = text(i); ls = linies(t)
        if not ls: continue
        if es_planol(ls):
            planol_pendent = i
            continue
        darrera = ls[-1]
        if TITOL.match(darrera) and ('PARÀMETRES' in t or 'Superfície' in t or 'Subunitats' in t or 'Subàmbits' in t):
            cls, nom = norm_titol(darrera)
            actual = {'nom': nom, 'cls': cls, 'vol': vol, 'pagines': [i], 'planol': planol_pendent,
                      'titol_original': darrera, 'cos': '\n'.join(t.split('\n'))}
            planol_pendent = None
            fitxes.append(actual)
        elif actual and planol_pendent is None and not re.match(r'^(Volum|LLEGENDA)', ls[0]) and 'Fitxes urbanístiques' not in t:
            actual['pagines'].append(i)
            actual['cos'] += '\n' + t

for f in fitxes:
    cos = f.pop('cos')
    cos = re.sub(r'\n\s*' + re.escape(f['titol_original']) + r'\s*(\n|$)', '\n', cos)
    ap = parteix(cos)
    f['id'] = ident(f['nom'])
    if f['cls'] == 'PA': f['classificacio'] = 'SUC'          # els polígons d'actuació són dins del sòl urbà consolidat
    elif f['cls'] == 'SUBLE' and re.search(r'condicionad', cos, re.I) and 'SUBLEc' in cos: f['classificacio'] = 'SUBLEc'
    else: f['classificacio'] = f['cls']
    params = ap.get('PARÀMETRES REGULADORS', '') + '\n' + ap.get('_inici', '')
    m = re.search(r'Superfície (?:bruta )?de la unitat d.actuació\s*([\d.,\s]+)\s*m', params)
    if not m: m = re.search(r'superfície (?:total )?de l.àmbit és de\s*([\d.,]+)\s*m', cos)
    f['superficie_m2'] = num(m.group(1)) if m else None
    # contrast amb el text de l'àmbit: si l'original es contradiu, val la correcció revisada a mà
    if f['nom'] in CORR_SUP:
        f['superficie_nota'] = CORR_SUP[f['nom']][1]; f['superficie_m2'] = CORR_SUP[f['nom']][0]
    subs = re.findall(r'^\s*([a-z])\s*\n\s*([\d.,]+)\s*m2', params, re.M)
    if subs: f['subunitats'] = [{'id': s, 'superficie_m2': num(v)} for s, v in subs]
    cond = subparteix(ap.get('CONDICIONS D’ORDENACIÓ, EDIFICACIÓ I ÚS', ''))
    f['apartats'] = {}
    for k in ['ÀMBIT', 'OBJECTIUS', 'CONDICIONS DE GESTIÓ', 'FACTORS AMBIENTALS', 'RISCOS', 'HIDROGRAFIA',
              'FACTORS AMBIENTALS, RISCOS I HIDROLOGIA', 'PATRIMONI CULTURAL', 'ALTRES DETERMINACIONS', 'OBSERVACIONS']:
        if ap.get(k): f['apartats'][k] = net(ap[k])
    f['condicions'] = {k: net(v) for k, v in cond.items()}
    tot = net(cos)
    f['claus'] = sorted(set(re.findall(r'\bclau\s+(\d+(?:\.\d+)?(?:-[A-Z])?)', tot, re.I)), key=lambda c: [float(x) if x.replace('.', '').isdigit() else 0 for x in c.split('.')])
    f['zona_text'] = (re.search(r'es regularà segons ([^.]*?)\. S.identifica', tot) or [None, ''])[1]
    f['pla_parcial'] = bool(re.search(r'compta amb Pla Parcial aprovat|Pla Parcial aprovat amb anterioritat', tot))
    f['proteccio'] = sorted(set(re.findall(r'\b([A-Z]{1,3}-\d{1,3})\b', ap.get('PATRIMONI CULTURAL', ''))))
    f['bopa'] = BOPA

# el mateix nom dues vegades (subunitats amb fitxa pròpia): es distingeixen per l'ordre
vistos = {}
for f in fitxes:
    vistos[f['id']] = vistos.get(f['id'], 0) + 1
    if vistos[f['id']] > 1: f['id'] += f"_{vistos[f['id']]}"

json.dump(fitxes, open(SORTIDA, 'w'), ensure_ascii=False, indent=1)
from collections import Counter
print(len(fitxes), 'fitxes ·', dict(Counter(f['cls'] for f in fitxes)))
print('sense superfície:', [f['nom'] for f in fitxes if not f['superficie_m2']])
print('sense clau:', [f['nom'] for f in fitxes if not f['claus']][:40])
