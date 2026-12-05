# -*- coding: utf-8 -*-
"""Ordino: les claus de zona (Z1, Z2A, ZU1, ZR, ZP1a…) amb els seus paràmetres, a partir dels articles de
les normes (norma/ordino/articles.json, articles 105–121): cada article de zona té la definició, el tipus
d'edificació i els paràmetres (parcel·la mínima, ocupació, edificabilitat, alçada, separacions, usos…).

    python scripts/ordino/claus.py > norma/ordino/claus.json

Cada paràmetre porta el text de la norma («no») i una versió curta («pl»: les primeres frases).
"""
import json, re, sys

arts = {a['n']: a for a in json.load(open('norma/ordino/articles.json'))}
# títol de l'apartat → paràmetre de la web (els mateixos noms que Encamp i Canillo)
PARAM = [
    (r'^Tipus d.edificació', "Sistema d'ordenació"),
    (r'^Superfície mínima de (la|les) parcel', 'Parcel·la mínima'), (r'^Parcel·la mínima', 'Parcel·la mínima'),
    (r'^Densitat', 'Densitat màxima habitatges'),
    (r'^Ocupació màxima', 'Ocupació màxima de la parcel·la'),
    (r'^Dimensions màximes', 'Dimensió màxima en planta'),
    (r'^(Distància dels límits|Límits d.edificació|Separació entre edificacions)', 'Separacions a veïns'),
    (r'^Profunditat edificable', 'Profunditat edificable'),
    (r'^Aterrassament', 'Planta soterrani'),
    (r'^Índex d.edificabilitat', "Coeficient màxim d'edificabilitat"),
    (r'^Volums màxims', "Coeficient màxim d'edificabilitat"),
    (r'^Alçada màxima', 'Alçades reguladores'),
    (r'^Tractament de façanes', 'Composició i acabats de façanes'),
    (r'^Usos admesos', 'Usos'),
    (r'^Tractament de la superfície no ocupada', 'Acabats de la parcel·la lliure d’edificació'),
    (r'^Condicions d.ordenació', "Sistema d'ordenació"),
]
TITOLS = ['Tipus d’edificació i alineacions', 'Superfície mínima de la parcel·la', 'Superfície mínima de les parcel·les',
          'Parcel·la mínima i agrupació de volums', 'Densitat màxima d’habitatges', 'Densitat d’habitatges', 'Ocupació màxima de la parcel·la',
          'Dimensions màximes de l’edificació i límits', 'Dimensions màximes de l’edificació i agrupació', 'Dimensions màximes de l’edificació',
          'Distància dels límits d’edificació', 'Límits d’edificació', 'Separació entre edificacions', 'Profunditat edificable',
          'Aterrassament i plantes soterrani', 'Índex d’edificabilitat', 'Volums màxims per Unitat d’Actuació', 'Alçada màxima i nombre de plantes',
          'Alçada màxima', 'Tractament de façanes i cobertes', 'Usos admesos a la zona', 'Usos admesos en zona clau U1', 'Usos admesos',
          'Tractament de la superfície no ocupada per l’edificació', 'Tractament de la superfície no ocupada', 'Condicions d’ordenació']

def resum(t, maxim=320):
    frases = re.split(r'(?<=[.;])\s+(?=[A-ZÀ-Ú-])', t)
    out = ''
    for f in frases:
        if len(out) + len(f) > maxim and out: break
        out = (out + ' ' + f).strip()
    return out if len(out) <= maxim + 120 else out[:maxim].rsplit(' ', 1)[0] + '…'

claus = {}
for n in range(105, 122):
    a = arts.get(n)
    if not a: continue
    m = re.search(r'[Cc]lau\s+(Z[A-Za-z0-9]+)', a['titol']) or re.search(r'^[^\n]{0,120}?[Cc]lau\s+Z?([A-Za-z0-9]+)', a['text'])
    if not m: continue
    codi = m.group(1) if m.group(1).startswith('Z') else 'Z' + m.group(1)   # «Clau 2C» és la Z2C
    nom = re.split(r',?\s*[Cc]lau\s', a['titol'])[0].replace('Zona de ', '').replace('Zona ', '').strip().rstrip('.').strip()
    nom = nom[:1].upper() + nom[1:]
    valors, defin, ultim = [], '', None
    for ap in a['apartats']:
        t = ap['t']
        if re.match(r'^[a-z]\)$', ap['n']):          # els a), b)… que segueixen un paràmetre en formen part
            if ultim: ultim['no'] += ' ' + ap['n'] + ' ' + t; ultim['pl'] = resum(ultim['no'])
            continue
        ultim = None
        if re.match(r'^Definició', t):
            defin = re.sub(r'^Definició de la zona( urbana \d, clau ZU\d)?\s*', '', t); continue
        p = next((pn for rx, pn in PARAM if re.match(rx, t)), None)
        if not p: continue
        tit = next((x for x in TITOLS if t.startswith(x)), None)
        cos = t[len(tit):].strip(' :.-') if tit else t
        if not cos: continue
        ja = next((v for v in valors if v['p'] == p), None)
        if ja: ja['no'] += ' ' + cos; ja['pl'] = resum(ja['no']); ultim = ja; continue
        ultim = {'p': p, 'a': f'Article {n}', 'no': cos, 'pl': resum(cos)}
        valors.append(ultim)
    claus[codi] = {'n': nom, 't': 'subzona' if re.match(r'^Z2[ABC]$|^ZP1[ab]$', codi) else 'zona', 'a': f'Article {n}',
                   'f': resum(defin, 260), 'valors': valors}
    print(f'{codi:5s} {nom[:55]:55s} {len(valors)} paràmetres', file=sys.stderr)
json.dump({'descripcio': "Claus de zona del POUP d'Ordino (normes urbanístiques, 1a modificació, febrer 2026), articles 105–121.", 'claus': claus},
          sys.stdout, ensure_ascii=False, indent=1)
