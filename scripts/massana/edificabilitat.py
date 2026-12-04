# -*- coding: utf-8 -*-
"""La Massana: l'Estudi d'edificabilitat global (document 06 de la 2a revisió) a norma/massana/edificabilitat.json.

El document 06 és text de veritat (no escanejat): és la referència per contrastar les fitxes, que es llegeixen per OCR.
Té quatre quadres girats (SUC, SUNC i dos de SUBLE): cada unitat és una columna i cada fila, una zona o un sistema.
Es llegeix per posició: el codi de la unitat dona la x de la columna i l'etiqueta de l'esquerra, la y de la fila.

Codis de les files (normes, art. del sistema de comunicació i quadres del 06):
  zones   ZR, ZR2, ZR3, ZRA…ZRE, ZE, ZI, ZC, ZU, ZM1, ZM2, ZS, ZS1, ZS2, ZT, Vp (verd privat)
  sistemes vial (CV), CA (aparcaments), CT (transport), CP (protecció viària), PJ (parcs i jardins), PC (places),
           E (equipaments), S (serveis tècnics), A (protecció d'aigües); Cessió (només en sòl urbanitzable i alguns SUC)

    python3 scripts/massana/edificabilitat.py 06_Estudi.pdf norma/massana/edificabilitat.json
"""
import json, re, sys
from collections import Counter
import pymupdf

PDF, SORTIDA = sys.argv[1], sys.argv[2]
doc = pymupdf.open(PDF)
num = lambda s: float(s.replace('.', '').replace(',', '.'))
CODI = re.compile(r'^(A|AE|AN|E|N)-\d{2,3}[a-z]?$')
# l'etiqueta que representa cada fila (la paraula que en marca la y) → nom de la fila
ETIQ = {'TOTAL': 'total', 'Cessió': 'cessio', 'sistemes': 'total_sistemes', 'zones': 'total_zones',
        'residencial': 'edif_residencial', 'Econòmica': 'edif_activitat', 'total': 'edif_total'}

taules = {}
for pn, p in enumerate(doc, 1):
    ws = p.get_text('words')
    vial = [w for w in ws if w[4] == 'vial']
    if not vial: continue                      # pàgines de correspondència de codis (vigent → revisió)
    x0 = vial[0][0]
    files = []
    for w in ws:
        if abs(w[0] - x0) > 8 or re.match(r'^[\d.,()%]+$', w[4]): continue
        nom = ETIQ.get(w[4]) or (w[4] if re.match(r'^(Z[A-Z0-9*]*|Vp|vial|PJ|PC|S|E|CT|CP|CA|A)$', w[4]) else None)
        if nom: files.append((w[1], w[3], nom))
    # «Edificabilitat total» de la pàgina del SUNC: «total» i «Edificabilitat» van separats; «Total» (majúscula) és d'un altre
    codis = [w for w in ws if CODI.match(w[4])]
    yc = Counter(round((w[1] + w[3]) / 2) for w in codis).most_common(1)[0][0]
    for c in (w for w in codis if abs((w[1] + w[3]) / 2 - yc) <= 3):
        cx = (c[0] + c[2]) / 2
        rec = {}
        for w in ws:
            if not re.match(r'^[\d.]+(,\d+)?$', w[4]) or abs((w[0] + w[2]) / 2 - cx) > 4: continue
            y = (w[1] + w[3]) / 2
            cand = [(abs((a + b) / 2 - y), n) for a, b, n in files if a - 4 <= y <= b + 4]
            if cand: rec[min(cand)[1]] = num(w[4])
        if rec: taules.setdefault(c[4], {'pagina': pn}).update(rec)

ZONES = lambda r: {k: v for k, v in r.items() if k.startswith('Z') or k == 'Vp'}
SIST = ['vial', 'CA', 'CT', 'CP', 'PJ', 'PC', 'E', 'S', 'A']
for k, r in taules.items():
    r['zones'] = ZONES(r)
    r['sistemes'] = {s: r[s] for s in SIST if s in r}
    for s in list(r):
        if s in SIST or s.startswith('Z') or s == 'Vp': del r[s]
json.dump(taules, open(SORTIDA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(taules), 'unitats al document 06')
# comprovació interna del 06: zones + sistemes = total
mal = [k for k, r in taules.items() if r.get('total') and abs(sum(r['zones'].values()) + sum(r['sistemes'].values()) + r.get('cessio', 0) - r['total']) > 2]
print('no quadren dins el 06:', len(mal), mal[:20])
