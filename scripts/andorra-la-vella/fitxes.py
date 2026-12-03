# -*- coding: utf-8 -*-
"""Andorra la Vella: les fitxes normatives de les unitats d'actuació (volum 3b) a norma/andorra-la-vella/fitxes.json.

Cada fitxa són una o dues pàgines apaïsades de text (dues columnes A4 en una pàgina) i una pàgina d'imatge amb el
plànol. Es llegeix per posició, amb els blocs de text de PyMuPDF:
  - el codi i el nom («PA-03», «PP-NC-01.2 CARRETERA DE LA MARGINEDA») obren una fitxa nova;
  - els apartats en majúscules (ÀMBIT, OBJECTIUS, PARÀMETRES D'ORDENACIÓ, CONDICIONS DE L'ORDENACIÓ, CONDICIONS DE
    L'EDIFICACIÓ, CONDICIONS AMBIENTALS…, CONDICIONS DE GESTIÓ I EXECUCIÓ);
  - dins els apartats de condicions, l'etiqueta és a la columna estreta de l'esquerra (x≈98 o x≈640) i el text a la
    dreta (x≈185 o x≈725);
  - el quadre de paràmetres (qualificació, cessions, sostre, habitatges) surt desordenat al PDF: se'n treuen els
    valors amb expressions regulars i es guarda també el text tal com és (`parametres_text`).
La pàgina del plànol (imatge, sense text) es guarda a `pagina_planol`.

    python3 scripts/andorra-la-vella/fitxes.py VOL3B.pdf > norma/andorra-la-vella/fitxes.json
"""
import json, re, sys
import pymupdf

doc = pymupdf.open(sys.argv[1])
CODI = re.compile(r'^((?:PA|PP-NC|PP-SUR|PE|UA|PMU)-[\w.]+?)\.?(?:\s+(.*))?$')
SECCIONS = ['ÀMBIT', 'OBJECTIUS', 'PARÀMETRES D’ORDENACIÓ', 'CONDICIONS DE L’ORDENACIÓ', 'CONDICIONS DE L’EDIFICACIÓ',
            'CONDICIONS AMBIENTALS, PATRIMONIALS I PAISATGÍSTIQUES', 'CONDICIONS DE GESTIÓ I EXECUCIÓ',
            'PARÀMETRES I CONDICIONS D’ORDENACIÓ, EDIFICACIÓ I EXECUCIÓ', 'CONDICIONS PARTICULARS DE L’EDIFICACIÓ']
CLS = {'PA': 'PA', 'PP-NC': 'SUNC', 'PP-SUR': 'SUBLE'}
norm = lambda s: re.sub(r'\s+', ' ', s.replace("'", '’')).strip()
num = lambda s: float(s.replace('.', '').replace(',', '.'))

fitxes, f, sec, etiq = [], None, None, None
estat_apartat = ''       # l'apartat del volum on és la fitxa (unitats amb pla parcial aprovat, etc.)
for i, p in enumerate(doc):
    tp = '\n'.join(l for l in p.get_text().split('\n') if not l.strip().startswith(('VOLUM 3B', 'PLA D’ORDENACIÓ')))
    if 'ÍNDEX' in tp:          # l'índex del volum
        continue
    # separadors d'apartat: «UNITATS D'ACTUACIÓ AMB PLA PARCIAL APROVAT I URBANITZACIÓ PENDENT»…
    sep = re.search(r'(?:UNITATS D’ACTUACIÓ|POLÍGONS D’ACTUACIÓ)[^\n]*(?:\n[^\n]+)?', tp)
    if sep and len(tp.strip()) < 300:
        estat_apartat = norm(sep.group(0)).capitalize(); f = None; continue
    # la llista final: «PLANS PARCIALS APROVATS AMB OBRES D'URBANITZACIÓ RECEPCIONADES / EN EXECUCIÓ»
    if 'PLANS PARCIALS APROVATS AMB' in tp or (estat_apartat.endswith('execució') and tp.strip()):
        grup = ''
        for l in [x.strip() for x in tp.split('\n') if x.strip()]:
            if l.startswith('PLANS PARCIALS APROVATS'):
                grup = l.capitalize(); continue
            m = CODI.match(l)
            if m and re.match(r'^(PA|PP-NC|PP-SUR)-', l):
                f = {'id': re.sub(r'[^A-Za-z0-9]+', '_', m.group(1)).strip('_'), 'nom': m.group(1), 'titol': (m.group(2) or '').strip(),
                     'cls': next((v for k, v in sorted(CLS.items(), key=lambda kv: -len(kv[0])) if m.group(1).startswith(k)), ''),
                     'pagines': [i + 1], 'apartat': grup or estat_apartat, 'tramitacio': [], 'seccions': {}, 'llista': True}
                fitxes.append(f); continue
            if f is not None and f.get('llista') and l not in ('-',) and not l.startswith(('VOLUM 3B', 'PLA D’ORDENACIÓ')):
                if f['tramitacio'] and not re.match(r'^[A-ZÀ-Ú]', l):
                    f['tramitacio'][-1] += ' ' + l
                else:
                    f['tramitacio'].append(l)
        f = None
        continue
    blocs = [b for b in p.get_text('blocks') if b[6] == 0 and b[4].strip()]
    if not blocs:
        if f is not None and 'pagina_planol' not in f:
            f['pagina_planol'] = i + 1
        continue
    W = p.rect.width
    # capçalera i número de pàgina fora; columna esquerra i després la dreta
    blocs = [b for b in blocs if not b[4].startswith(('VOLUM 3B', 'PLA D’ORDENACIÓ')) and not re.fullmatch(r'\s*\d{1,3}\s*', b[4])]
    blocs.sort(key=lambda b: (b[0] >= W / 2 - 10, round(b[1] / 4), b[0]))   # mateixa alçada: l'etiqueta (més a l'esquerra) primer
    for b in blocs:
        x0, txt = b[0] - (W / 2 if b[0] >= W / 2 - 10 else 0), b[4]
        lin = [l.strip() for l in txt.split('\n') if l.strip()]
        if not lin:
            continue
        m = CODI.match(lin[0])
        if m and x0 < 90 and b[1] < 130 and len(lin) <= 2 and not re.search(r'\d,\d', lin[0]):
            f = {'id': re.sub(r'[^A-Za-z0-9]+', '_', m.group(1)).strip('_'), 'nom': m.group(1), 'titol': (m.group(2) or '').strip().title(),
                 'cls': next((v for k, v in sorted(CLS.items(), key=lambda kv: -len(kv[0])) if m.group(1).startswith(k)), ''),
                 'pagines': [i + 1], 'seccions': {}}
            if estat_apartat:
                f['apartat'] = estat_apartat
            fitxes.append(f); sec = etiq = None; continue
        if f is None:
            continue
        if i + 1 not in f['pagines']:
            f['pagines'].append(i + 1)
        cap = norm(lin[0]).upper()
        if cap in SECCIONS and x0 < 90:
            sec = cap.capitalize(); etiq = None; f['seccions'].setdefault(sec, {})
            if len(lin) == 1:
                continue
            lin = lin[1:]                 # el text que va en el mateix bloc que l'encapçalament
        if sec is None:
            continue
        if sec == 'Paràmetres d’ordenació':
            f.setdefault('parametres_text', []).append(' | '.join(lin)); continue
        if sec == 'Objectius':
            f['seccions'][sec].setdefault('_', []).extend(l.lstrip('- ').strip() for l in lin if l.strip('- ')); continue
        if sec == 'Àmbit':
            f.setdefault('_ambit', []).extend(lin); continue
        # condicions: etiqueta a la columna estreta (x≈98 o x≈640, és a dir, x0 < 110 dins la meitat), text a la dreta (x0 ≥ 125)
        if x0 < 110:
            curtes = []
            for l in lin:
                if len(l) <= 24 and len(curtes) < 4 and not re.search(r'[.:;]$', l):
                    curtes.append(l)
                else:
                    break
            if curtes:
                etiq = norm(' '.join(curtes))
                resta = lin[len(curtes):]
                f['seccions'][sec].setdefault(etiq, '')
                if resta:
                    f['seccions'][sec][etiq] = norm(f['seccions'][sec][etiq] + ' ' + ' '.join(resta))
                continue
        if etiq is None:
            etiq = '_'
            f['seccions'][sec].setdefault(etiq, '')
        f['seccions'][sec][etiq] = norm(f['seccions'][sec][etiq] + ' ' + ' '.join(lin))

for f in fitxes:
    # l'àmbit: «Ubicació territorial», «Descripció» i «Superfície», tant si surten en blocs separats com junts
    am = ' '.join(f.pop('_ambit', []))
    parts = dict(re.findall(r'(Ubicació territorial|Descripció|Superfície)\s*(.*?)(?=\s*(?:Ubicació territorial|Descripció|Superfície)|$)', am))
    f['ubicacio'] = parts.get('Ubicació territorial', '').strip()
    f['descripcio'] = parts.get('Descripció', '').strip()
    s = re.search(r'([\d.]+(?:,\d+)?)\s*m²', parts.get('Superfície', ''))
    f['superficie_m2'] = num(s.group(1)) if s else None
    f.pop('llista', None)
    f['objectius'] = f['seccions'].get('Objectius', {}).get('_', [])
    t = ' | '.join(f.pop('parametres_text', []))
    f['parametres_text'] = t
    c = re.search(r'Classificació del sòl:\s*([^|]+)', t)
    f['classificacio'] = c.group(1).strip() if c else ''
    # qualificació: primer el total de sistemes, després cada «clau X» seguida de la seva superfície i el percentatge
    i_z, i_c = t.find('ZONES'), t.find('CESSIONS')
    tsis = t[:i_z] if i_z >= 0 else t
    m = re.search(r'Qualificació del sòl:\s*\|\s*([\d.]+,\d+)\s*m²\s*\|\s*(\d+%)', tsis)
    f['total_sistemes_m2'] = num(m.group(1)) if m else None
    f['sistemes'] = [{'clau': k, 'sup': num(v), 'pct': p} for k, v, p in re.findall(r'clau ([\w./]+)\s*\|\s*([\d.]+,\d+)\s*m²\s*\|\s*(\d+%)', tsis)]
    tzon = t[i_z:i_c] if i_z >= 0 else ''
    m = re.search(r'ZONES\s*\|\s*([\d.]+,\d+)', tzon)
    f['total_zones_m2'] = num(m.group(1)) if m else None
    f['zones'] = [{'clau': (sub or k), 'sup': num(v), 'pct': p} for k, sub, v, p in
                  re.findall(r'clau ([\w.*/]+)\s*\|\s*(?:\|\s*)?(?:([A-Z][\w.*/]*)\s*\|\s*)?([\d.]+,\d+)\s*\|\s*m²\s*\|\s*(\d+%)', tzon)]
    if f['total_sistemes_m2'] is None and f['sistemes']:
        f['total_sistemes_m2'] = round(sum(x['sup'] for x in f['sistemes']), 2)
    if f['total_zones_m2'] is None and f['zones']:
        f['total_zones_m2'] = round(sum(x['sup'] for x in f['zones']), 2)
    if f['superficie_m2'] and f['total_sistemes_m2'] is not None and f['total_zones_m2'] is not None:
        f['quadra'] = abs(f['total_sistemes_m2'] + f['total_zones_m2'] - f['superficie_m2']) < 2
    m = re.search(r'Cessió\s*\|\s*(\d+%)', t)
    f['cessio_pct'] = m.group(1) if m else ''
    m = re.search(r'Índex d.edificabilitat neta\s*\|\s*([\d,]+)\s*m²st', t)
    f['index_edificabilitat_neta'] = m.group(1) if m else ''
    m = re.search(r'Sostre màxim edificable\s*\|\s*([\d.]+,\d+)\s*m²', t)
    f['sostre_maxim_m2'] = num(m.group(1)) if m else None
    hab = re.findall(r'(\d+)\s*hbtg\.', t)
    if hab:
        f['habitatges_maxim'] = int(hab[0])
        if len(hab) > 1:
            f['habitatges_socials_minim'] = int(hab[1])
    f.pop('seccions', None) if False else None
    secs = {k: v for k, v in f['seccions'].items() if k not in ('Àmbit', 'Objectius', 'Paràmetres d’ordenació')}
    f['condicions'] = {k: {e: x for e, x in v.items() if x} for k, v in secs.items()}
    del f['seccions']

ids = [f['id'] for f in fitxes]
for k in {x for x in ids if ids.count(x) > 1}:
    n = 0
    for f in fitxes:
        if f['id'] == k:
            n += 1
            if n > 1:
                f['id'] = f'{k}_{n}'
print(json.dumps(fitxes, ensure_ascii=False, indent=1))
print(f'{len(fitxes)} fitxes: {", ".join(f["nom"] for f in fitxes)}', file=sys.stderr)
print('sense superfície:', [f['nom'] for f in fitxes if not f['superficie_m2']], ' sense plànol:', [f['nom'] for f in fitxes if 'pagina_planol' not in f], file=sys.stderr)
