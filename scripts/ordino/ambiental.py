# -*- coding: utf-8 -*-
"""Ordino: la part de l'Estudi ambiental estratègic (EAE, BOPA núm. 130 del 3-11-2025) útil per a cada unitat d'actuació,
a norma/ordino/ambiental.json.

L'EAE no és norma (diagnosi, alternatives, impactes, resum; unes 400 pàgines) i no es copia sencer. Se'n guarden dues
coses (norma/INSTRUCCIONS.md, secció 1 bis):
  - el diccionari d'hàbitats: les fitxes de les unitats (apartat «Factors ambientals i de paisatge») citen els hàbitats
    pel codi («hàbitats altament prioritaris amb codis 50 i 30»); el nom de cada codi és a les taules 1 i 2 de l'annex
    VII de l'EAE. La web en posa el nom al costat.
  - l'apartat 7, «Integració ambiental»: les propostes i recomanacions que, segons les fitxes, l'estudi d'impacte
    ambiental de cada pla parcial ha de recollir. Text literal, per subapartats.

L'afectació de cada unitat (hàbitats, arbres singulars, molleres, ZEIF, flora amenaçada…) ja és a la fitxa: les taules de
l'annex VII de l'EAE no es tornen a extreure.

    python3 scripts/ordino/ambiental.py BOPA130.pdf
"""
import json, os, re, sys, collections
import pymupdf

PDF = sys.argv[1]
ARREL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SORTIDA = os.path.join(ARREL, 'norma', 'ordino', 'ambiental.json')
doc = pymupdf.open(PDF)
ordre = list(range(1500, doc.page_count)) + list(range(0, 1500))
CAP = re.compile(r'^.*?Dipòsit legal: AND\.2-2015\s*', re.S)
CAP_EAE = re.compile(r'^\s*Estudi Ambiental Estratègic del Pla[^\n]*\n(\s*\n)*\s*[ivx\d]+\s*\n')
text = lambda i: CAP_EAE.sub('', CAP.sub('', doc[i].get_text()))

# ------------------------------------------------------------------ diccionari d'hàbitats (annex VII, taules 1 i 2)
t1 = next(i for i in ordre if i < doc.page_count and 'TAULA 1' in doc[i].get_text() and 'HÀBITATS ALTAMENT' in doc[i].get_text())
t3 = next(i for i in range(t1, t1 + 30) if 'TAULA 3' in doc[i].get_text())
noms = collections.defaultdict(collections.Counter)
for i in range(t1, t3):
    ls = [l.strip() for l in doc[i].get_text().split('\n') if l.strip()]
    k = 0
    while k < len(ls):
        if re.fullmatch(r'\d{1,3}', ls[k]) and k + 1 < len(ls) and re.match(r'^[A-ZÀ-Ú][a-zà-ú]', ls[k + 1]) \
                and not re.match(r'^(SUBLE|SUNC|SUC|PAU|Reserves|Hàbitat|Codi)', ls[k + 1]):
            nom, j = ls[k + 1], k + 2
            # el nom pot continuar en línies que comencen en minúscula o amb noms d'espècies
            while j < len(ls) and (ls[j][:1].islower() or ls[j].startswith(('(', 'S. ', 'Festuca', 'Anthoxanthum', 'Bromus', 'Agrostis',
                                                                              'Galium', 'Plantago', 'Cirsium'))) and not re.fullmatch(r'[\d,]+', ls[j]):
                nom += ' ' + ls[j]; j += 1
            noms[int(ls[k])][re.sub(r'\s+', ' ', nom).replace(' ,', ',').rstrip(',').strip()] += 1
            k = j; continue
        k += 1
habitats = {str(c): v.most_common(1)[0][0] for c, v in sorted(noms.items())}

# ------------------------------------------------------------------ apartat 7: integració ambiental
i7 = next(i for i in ordre if i < doc.page_count and re.search(r'^\s*7\. INTEGRACIÓ AMBIENTAL\s*$', text(i), re.M) and '.....' not in text(i))
i8 = next(i for i in range(i7, i7 + 30) if re.search(r'^\s*8\. SEGUIMENT I SUPERVISIÓ AMBIENTAL', text(i), re.M))
linies = []
for i in range(i7, i8 + 1):
    t = text(i)
    if i == i8: t = t[:re.search(r'^\s*8\. SEGUIMENT', t, re.M).start()]
    linies += [l.strip() for l in t.split('\n') if l.strip()]
apartats, cur = [], None
for l in linies:
    m = re.match(r'^(7\.\d+(?:\.\d+)?)\.\s*(.*)$', l)
    if m:
        cur = {'n': m.group(1), 'titol': m.group(2), 'linies': []}; apartats.append(cur); continue
    if l == '7. INTEGRACIÓ AMBIENTAL' or cur is None: continue
    if not cur['linies'] and (l[:1].islower() or re.search(r'\b(de la|del|de les|dels)$', cur['titol'])) and not l.endswith('.'):
        cur['titol'] += ' ' + l; continue
    cur['linies'].append(l)
for a in apartats:
    t = '\n'.join(a.pop('linies'))
    t = re.sub(r'\n([•\-o]|\d{1,2}\.)\n', r'\n\1 ', t)                                # vinyetes i números solts
    t = re.sub(r'([a-zà-ú,’;\)])\n(?=[a-zà-ú(])', r'\1 ', t)                         # línies partides
    a['text'] = re.sub(r'[ \t]+', ' ', t).strip()

json.dump({'_nota': "Estudi ambiental estratègic del POUP d'Ordino (BOPA núm. 130 del 3-11-2025): diccionari dels codis "
           "d'hàbitat que citen les fitxes (annex VII, taules 1 i 2) i apartat 7, «Integració ambiental» (propostes i "
           "recomanacions per als plans parcials). No és norma. Generat per scripts/ordino/ambiental.py.",
           'font': {'bopa': {'num': '130', 'data': '2025-11-03'}, 'url': 'https://www.bopa.ad/Documents/Detall?doc=QOU_2025_10_22_10_54_34',
                    'pagines': {'apartat_7': [i7 + 1, i8 + 1], 'annex_VII': [t1 + 1, t3]}},
           'habitats': habitats, 'integracio_ambiental': apartats},
          open(SORTIDA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(habitats), 'hàbitats ·', len(apartats), "subapartats de l'apartat 7:", [a['n'] + ' ' + a['titol'][:40] for a in apartats])
