# -*- coding: utf-8 -*-
"""La Massana: les claus de zona del POUP (2a revisió) a norma/massana/claus.json, a partir dels articles.

Les zones són als capítols 6 (sòl urbà i urbanitzable) i 9 (sòl no urbanitzable). Cada zona té articles
«Definició», «Condicions d'edificació» (amb apartats «a. Etiqueta. Text») i «Condicions d'ús». Aquí:
  - la clau surt de l'encapçalament de la secció o subsecció: «(clau ZR1)», «(ZRA)»;
  - cada apartat amb etiqueta és un paràmetre: «p» (nom del vocabulari comú de norma/INSTRUCCIONS.md, §7),
    «no» (el text literal) i «a» (l'article);
  - «Condicions d'ús» és el paràmetre «Usos»; «Definició», la descripció de la clau.
La versió planera («pl») es fa a mà després i no la toca aquest guió: si el claus.json ja en té, es conserva.

    python3 scripts/massana/claus.py
"""
import json, os, re

A = json.load(open('norma/massana/articles.json', encoding='utf-8'))
SORT = 'norma/massana/claus.json'
vell = json.load(open(SORT, encoding='utf-8'))['claus'] if os.path.exists(SORT) else {}

VOCAB = [  # (patró de l'etiqueta, nom comú)
    (r'^sistema d.ordenaci', "Sistema d'ordenació"), (r'^alineaci', "Sistema d'ordenació"),
    (r'^edificabilitat', "Índex d'edificabilitat"), (r'^al[çc]ada m[àa]xima', 'Alçada màxima'),
    (r'^nombre m[àa]xim de plantes', 'Alçades reguladores (nombre de plantes)'), (r'^al[çc]ada de les plantes', 'Alçada de les plantes'),
    (r'^parcel.laci', 'Parcel·la mínima'), (r'^amplada m[íi]nima', 'Front mínim de parcel·la'),
    (r'^separacions? a llindes|^separacions?$', 'Separacions a veïns'),
    (r'^ocupaci[óo] de soterranis|^soterranis', 'Planta soterrani'), (r'^ocupaci[óo] de (la parcel|l.edificaci)', 'Ocupació màxima de la parcel·la'),
    (r'^(tractament de )?fa[çc]anes', 'Composició i acabats de façanes'), (r'^cobertes?', 'Cobertes'),
    (r'^(tractament de la )?superf[íi]cie no ocupada', 'Espais lliures'), (r'^aparcament', 'Aparcament'),
    (r'^cossos i elements volats', 'Cossos i elements volats'), (r'^unitats d.edificaci', 'Unitats d\'edificació'),
]


def comu(etiq):
    e = etiq.lower().strip()
    for pat, nom in VOCAB:
        if re.search(pat, e):
            return nom
    return None


def clau_de(cap):
    m = re.search(r'\((?:claus?\s+)?([A-Z][A-Z0-9*]*)\)', cap or '', re.I)
    if m and m.group(1).isupper():
        return m.group(1)
    if re.search(r'ZONA DE VERD PRIVAT', cap or '', re.I):
        return 'Verd privat'
    return None


def nom_de(cap):
    t = re.sub(r'^(SECCIÓ\s+)?[\d.]+\.?\s*', '', cap or '').strip()
    t = re.sub(r'\s*\((?:claus?\s+)?[A-Z][A-Z0-9*]*\)\s*$', '', t, flags=re.I)
    t = t[:1] + t[1:].lower()
    for nom in ('Sispony', 'Pal', 'Sant Antoni', 'Casa Rull', 'Sant Joan', 'Farga Rossell', 'Oriosos'):
        t = re.sub(nom, nom, t, flags=re.I)
    return re.sub(r'\b(zona residencial) ([a-e])$', lambda m: f'{m.group(1)} {m.group(2).upper()}', t, flags=re.I)


claus, ordre = {}, []
for a in A:
    if not isinstance(a['n'], int) or not re.match(r'CAPÍTOL (6|9)\.', a.get('capitol', '')):
        continue
    sub, sec = a.get('subseccio', ''), a.get('seccio', '')
    k = clau_de(sub) or clau_de(sec)
    nom = nom_de(sub) if clau_de(sub) else nom_de(sec)
    if sub and not clau_de(sub) and 'GENÈRICA' not in sub.upper():
        # «ZONA D'EIXAMPLE URBÀ DE SISPONY»: una variant sense clau pròpia
        if re.search(r'CONDICIONS D.ÚS', sub, re.I):
            pass
        else:
            k = f'{k} {nom_de(sub).split(" de ")[-1].strip()}' if k else nom_de(sub); nom = nom_de(sub)
    if not k:
        continue
    c = claus.setdefault(k, {'n': nom, 't': 'zona' if a['capitol'].startswith('CAPÍTOL 6') else 'sòl no urbanitzable', 'a': None, 'f': None, 'valors': []})
    if k not in ordre:
        ordre.append(k)
    t = a['titol'].lower()
    if t.startswith('definici'):
        c['a'] = f'Article {a["n"]}'
        c['f'] = a['text'].split('\n')[0][:600]
    elif 'ús' in t or 'usos' in t:
        c['valors'].append({'p': 'Usos', 'a': f'Article {a["n"]}', 'no': a['text'][:2500]})
    elif 'edificaci' in t or t.startswith('cobertes') or 'regulació general' in t:
        for ap in a['apartats']:
            m = re.match(r'^([^.]{3,60})\.\s+(.*)$', ap['t'])
            p = comu(m.group(1)) if m else None
            if p:
                c['valors'].append({'p': p, 'a': f'Article {a["n"]}', 'no': ap['t']})
            elif c['valors'] and re.fullmatch(r'-|–|•', ap['n'] or ''):
                c['valors'][-1]['no'] += ' ' + ap['t']          # els guions continuen el paràmetre anterior
        if not any(v['a'] == f'Article {a["n"]}' for v in c['valors']):   # sense apartats amb etiqueta: sencer
            c['valors'].append({'p': 'Condicions especials', 'a': f'Article {a["n"]}', 'no': a['text'][:2500]})

# les condicions d'ús comunes (6.2.4: «claus ZU, ZU1 i ZU*»; 6.3.3: totes les ZE) es copien a cada clau
for a in A:
    sub = a.get('subseccio', '')
    if re.search(r'CONDICIONS D.ÚS', sub, re.I) and isinstance(a['n'], int):
        ks = re.findall(r'\b(Z[A-Z]*\d*\*?)\b', sub) or [k for k in claus if k.split()[0] == clau_de(a.get('seccio'))]
        for k in claus:
            if (k in ks or k.split()[0] in ks) and not any(v['p'] == 'Usos' and v['a'] == f'Article {a["n"]}' for v in claus[k]['valors']):
                claus[k]['valors'].append({'p': 'Usos', 'a': f'Article {a["n"]}', 'no': a['text'][:2500]})

# la versió planera feta a mà es conserva
for k, c in claus.items():
    pl = {(v['p'], v['a']): v.get('pl') for v in (vell.get(k) or {}).get('valors', []) if v.get('pl')}
    for v in c['valors']:
        if (v['p'], v['a']) in pl:
            v['pl'] = pl[(v['p'], v['a'])]
    if (vell.get(k) or {}).get('f_planer'):
        c['f_planer'] = vell[k]['f_planer']

out = {'_nota': "Claus de zona del POUP de la Massana (2a revisió, aprovació provisional, octubre 2026), generades per "
                "scripts/massana/claus.py a partir dels articles dels capítols 6 i 9. «no» és el text literal; «pl», la versió planera (feta a mà).",
       'claus': {k: claus[k] for k in ordre}}
json.dump(out, open(SORT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k in ordre:
    print(f'{k:14} {len(claus[k]["valors"]):2} paràmetres · {claus[k]["n"][:60]}')
