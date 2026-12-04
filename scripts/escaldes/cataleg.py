# -*- coding: utf-8 -*-
"""Escaldes-Engordany: el catàleg comunal del POUPEE (document 05, maig del 2018) consolidat amb la VIII modificació.

  - Capítol 2 (pàgines 16-33): les llistes de cada classe (Monument, Paisatge cultural, Zones arqueològiques i EPA,
    Conjunt arquitectònic, Béns i Edificis inventariats, Edifici d'interès, Itinerari d'interès, Element d'interès,
    Element documentable), amb el codi (ES-001, CA.01, EDi.12, ELi.19, Edoc.03…) i la denominació.
  - Capítol 3 (pàgines 34 i següents): les fitxes dels béns principals; se'n guarden els camps (localització, adreça,
    ús, estat, titularitat, altres règims de protecció, justificació, normativa específica i efectes sobre les unitats
    d'actuació). No es copia l'apartat «Dades d'interès» (història, autors i propietaris).
  - VIII modificació (decret del 20-3-2023): el Pont de la CG2 (ELi.19) passa a la classe Element documentable.

    python3 scripts/escaldes/cataleg.py CATALEG.pdf
"""
import json, re, sys
import pymupdf

d = pymupdf.open(sys.argv[1])
NN = lambda t: re.sub(r'\s+', ' ', t).strip()
CODI = re.compile(r'^((?:EN-AN-SJ-)?ES-\d+|ZA\.\d+|CA\.\d+|(?:EDi|Edin|ITi|ELi|Edoc)[.\-\s]?\d+)\*?\s*(.*)$')
canon = lambda c: re.sub(r'^(EDi|Edin|ITi|ELi|Edoc)[.\-\s]?(\d+)$', lambda m: f'{m.group(1)}.{int(m.group(2)):02d}', re.sub(r'\s', '', c))
CLASSES = {'2.1': 'Monument', '2.2': 'Paisatge cultural', '2.3.1': 'Zona arqueològica', '2.3.2': 'Espai de presumpció arqueològica (EPA)',
           '2.4': 'Conjunt arquitectònic', '2.5.1': 'Bé inventariat', '2.5.2': 'Edifici inventariat', '2.6': "Edifici d'interès",
           '2.7': "Itinerari d'interès", '2.8': "Element d'interès", '2.9': 'Element documentable'}

# ---- capítol 2: llistes
text = '\n'.join(d[i].get_text() for i in range(15, 33))
linies = [l.strip() for l in text.split('\n') if l.strip()]
elements, classe, pend = [], None, None
for l in linies:
    m = re.match(r'^(2\.\d(?:\.\d)?)\s+(?:Llista de la classe\s+)?(.+)$', l)
    if m and m.group(1) in CLASSES:
        classe = CLASSES[m.group(1)]; pend = None; continue
    if classe is None or re.match(r'^(Núm|Denominació|CATÀLEG|Pla d’Ordenació|Comú d|CC$|\d+$|Apartat)', l):
        continue
    m = CODI.match(l)
    if m:
        codi = canon(m.group(1))
        pend = {'codi': codi, 'classe': classe, 'denominacio': NN(m.group(2)).rstrip('*').strip(), 'cami_historic': l.rstrip().endswith('*') or None}
        elements.append(pend)
        if pend['denominacio']:
            pend = None
        continue
    if pend is not None and not pend['denominacio']:
        pend['denominacio'] = l.rstrip('*').strip()
        if l.endswith('*'):
            pend['cami_historic'] = True
        pend = None
for e in elements:
    if not e.get('cami_historic'):
        e.pop('cami_historic', None)

# ---- capítol 3: fitxes
CAMPS = [('localitzacio', 'LOCALITZACIÓ:'), ('adreca', 'ADREÇA:'), ('normativa', 'NORMATIVA ESPECÍFICA COMPLEMENTÀRIA:'),
         ('us_actual', 'ÚS ACTUAL:'), ('us_original', 'ÚS ORIGINAL:'), ('estat', 'ESTAT DE CONSERVACIÓ:'), ('titularitat', 'TITULARITAT:'),
         ('altres_regims', 'ALTRES RÈGIMS DE PROTECCIÓ:'), ('justificacio', 'JUSTIFICACIÓ DE LA CATALOGACIÓ:'),
         ('efectes_ua', 'EFECTES ESPECÍFICS SOBRE ALTRES UNITATS D’ACTUACIÓ:')]
FI = ['CC', 'Àmbit urbanístic POUPEE:', 'DADES D’INTERÈS:']
per_nom = {NN(e['denominacio']).lower(): e for e in elements}
fitxes = 0
for i in range(33, len(d)):
    t = d[i].get_text()
    m = re.search(r'BÉ CATALOGAT:\s*\n(.*)', t)
    if not m:
        continue
    nom = NN(m.group(1))
    f = {'pagina': i + 1}
    for k, (camp, et) in enumerate(CAMPS):
        j = t.find(et)
        if j < 0:
            continue
        fi = min([t.find(x, j + len(et)) for x, _ in [(c[1], 0) for c in CAMPS] + [(x, 0) for x in FI] if t.find(x, j + len(et)) > 0] or [len(t)])
        v = NN(t[j + len(et):fi])
        if camp == 'estat' and 'TITULARITAT' in v:
            v = v.split('TITULARITAT')[0].strip()
        if v:
            f[camp] = v
    mt = re.search(r'TITULARITAT:\s*([^\n]+)', t)
    if mt:
        f['titularitat'] = NN(mt.group(1))
    mc = re.search(r'Àmbit urbanístic POUPEE:\s*\n\s*\n?\s*([A-Z][\w.\-]+)', t)
    codi = mc.group(1) if mc and CODI.match(mc.group(1)) else None
    e = next((x for x in elements if codi and x['codi'] == codi), None) or per_nom.get(nom.lower()) or \
        next((x for x in elements if NN(x['denominacio']).lower().replace('esglèsia', 'església') == nom.lower()), None)
    if e is None:            # «EPA DE LES BORDES D'ENGOLATERS» ↔ «EPA Les Bordes d'Engolasters»
        import difflib
        nrm = lambda x: re.sub(r'\b(de|del|dels|les|la|el)\b', '', x.lower()).replace('’', '').replace("'", '')
        cands = [(difflib.SequenceMatcher(None, nrm(nom), nrm(x['denominacio'])).ratio(), k) for k, x in enumerate(elements) if 'fitxa' not in x]
        r, k = max(cands)
        e = elements[k] if r > 0.8 else None
    if e is None:
        e = {'codi': codi or '', 'classe': None, 'denominacio': nom.capitalize()}
        elements.append(e)
    e['fitxa'] = f
    fitxes += 1

# ---- VIII modificació
# el decret en diu «Eli 19» (el número de la fitxa tabular del capítol 3); a la llista del capítol 2 és l'ELi.22
for e in elements:
    if e['denominacio'].lower().startswith('pont de la cg2'):
        e['historial'] = [{'per': 'M08', 'data': '2023-03-20', 'tipus': 'canvi de classe', 'abans': {'classe': e['classe'], 'codi': e['codi']},
                           'nota': "VIII modificació: el Pont de la CG2 (al decret, «Eli 19») no reuneix les condicions d'element "
                                   "d'interès i passa a la llista d'Element documentable (annex 1 del decret)."}]
        e['classe'] = 'Element documentable'

out = {'_nota': "Catàleg comunal del POUPEE d'Escaldes-Engordany (document 05, maig del 2018), consolidat amb la VIII "
                "modificació. Generat per scripts/escaldes/cataleg.py.", 'elements': elements}
json.dump(out, open('norma/escaldes/cataleg.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# vista en markdown
from collections import Counter
md = ["# Catàleg comunal del POUPEE (Escaldes-Engordany)\n",
      "> Generat per `scripts/escaldes/cataleg.py` a partir de `cataleg.json`. No s'edita a mà.\n",
      "Catàleg d'edificis, espais o elements d'interès històric, monumental, cultural o ambiental (document 05 del POUPEE, "
      "maig del 2018), amb la VIII modificació aplicada.\n"]
for c in dict.fromkeys(e['classe'] for e in elements if e['classe']):
    md.append(f'\n## {c}\n')
    for e in [x for x in elements if x['classe'] == c]:
        h = ' · *' + e['historial'][0]['nota'] + '*' if e.get('historial') else ''
        md.append(f"- **{e['codi']}** {e['denominacio']}{' (camí històric)' if e.get('cami_historic') else ''}{h}")
        for k, v in (e.get('fitxa') or {}).items():
            if k != 'pagina':
                md.append(f"  - {k.replace('_', ' ').capitalize()}: {v}")
open('norma/escaldes/cataleg.md', 'w', encoding='utf-8').write('\n'.join(md) + '\n')
print(f'{len(elements)} elements; amb fitxa: {fitxes}; per classe: {dict(Counter(e["classe"] for e in elements))}')
