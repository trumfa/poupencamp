# -*- coding: utf-8 -*-
"""Comprova que la norma de norma/<parròquia>/ és coherent (vegeu norma/INSTRUCCIONS.md).

Errors (fan fallar el guió):
  - document.json sense els camps obligatoris, o una font sense identificador
  - articles repetits, sense títol o sense text
  - un paràmetre d'una clau que cita un article que no existeix
  - fitxes amb identificador repetit
Avisos:
  - salts a la numeració dels articles
  - fitxes que citen una clau que no és a claus.json
  - historial d'un article que cita una font que no és a document.json
  - fitxes on la superfície de la taula no és la que diu el text («la superfície de l'àmbit és de …»)
  - codis de fitxa amb caràcters sospitosos d'OCR («AE-17/2», «AE-069Bb»)
  - desglossaments (sistemes_m2, zones_m2) que no sumen el seu total
  - textos de fitxa que comencen amb una paraula tallada («rea d'interès…»)
  - versions planeres («pl») que només són el començament del text normatiu («no»)
  - figures amuntegades en un sol article (l'últim de la pàgina on hi ha l'annex de croquis)
  - taules de superfícies de fitxa («taula»: sistemes i zones) buides, amb files sense codi, o que no
    sumen la superfície de l'àmbit (les files marcades «subtotal» no compten)

    python3 scripts/norma/valida.py [parròquia ...]
"""
import json, os, re, sys

NORMA = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..', 'norma'))
def carpetes(norma):
    """les carpetes amb document.json: norma/<parròquia>/ i norma/andorra/<llei>/"""
    return sorted(os.path.relpath(dp, norma) for dp, _, fs in os.walk(norma) if 'document.json' in fs)


PQS = sys.argv[1:] or carpetes(NORMA)
text_de = lambda a: a.get('text') or ' '.join(x.get('t', '') for x in a.get('apartats', []))
errors, avisos = [], []

for pq in PQS:
    L = lambda f, d=None: json.load(open(os.path.join(NORMA, pq, f), encoding='utf-8')) if os.path.exists(os.path.join(NORMA, pq, f)) else d
    doc = L('document.json', {})
    for c in ('parroquia', 'nom', 'pla', 'versio', 'fonts'):
        if not doc.get(c):
            errors.append(f'{pq}: document.json sense «{c}»')
    fonts = {f.get('id') for f in doc.get('fonts', [])}
    if None in fonts:
        errors.append(f'{pq}: una font de document.json sense «id»')
    arts = L('articles.json', [])
    ns = [a.get('n') for a in arts]
    for n in {n for n in ns if ns.count(n) > 1}:
        errors.append(f'{pq}: article {n} repetit')
    for a in arts:
        if not a.get('titol'):
            errors.append(f'{pq}: article {a.get("n")} sense títol')
        if not (a.get('apartats') or a.get('text')):
            errors.append(f'{pq}: article {a.get("n")} sense text')
        for h in a.get('historial', []):
            if h.get('per') not in fonts:
                avisos.append(f'{pq}: article {a.get("n")}: l\'historial cita «{h.get("per")}», que no és a document.json')
    nums = sorted(n for n in ns if isinstance(n, int))
    salts = [f'{x}→{y}' for x, y in zip(nums, nums[1:]) if y - x > 1]
    if salts:
        avisos.append(f'{pq}: salts a la numeració dels articles: {", ".join(salts[:10])}')
    existents = set(nums)
    cl = (L('claus.json', {}) or {}).get('claus', {})
    for k, c in cl.items():
        for v in [c] + c.get('valors', []):
            for m in re.finditer(r'(?:Article|art\.)\s*(\d+)', str(v.get('a') or '')):
                if int(m.group(1)) not in existents:
                    errors.append(f'{pq}: clau {k}, «{v.get("p", "definició")}» cita l\'article {m.group(1)}, que no existeix')
    sensepl = sum(1 for c in cl.values() for v in c.get('valors', []) if not v.get('pl'))
    if sensepl:
        avisos.append(f'{pq}: {sensepl} paràmetres de claus sense versió planera («pl»)')
    # una versió planera que és el text normatiu tallat (les primeres frases) no és planera
    copia = [f'{k} · {v.get("p")}' for k, c in cl.items() for v in c.get('valors', [])
             if v.get('pl') and len(v.get('no') or '') > 150 and (v['no'] or '').startswith(v['pl'].rstrip('…').rstrip())]
    if copia:
        avisos.append(f'{pq}: {len(copia)} versions planeres («pl») que només copien el començament del text normatiu: '
                      f'{", ".join(copia[:6])}{"…" if len(copia) > 6 else ""}')
    # figures: si un sol article en té moltes, segurament s'hi han amuntegat les d'un annex
    figs = L('figures.json', []) or []
    if len(figs) >= 10:
        from collections import Counter
        art_max, nf = Counter(f.get('article') for f in figs).most_common(1)[0]
        if nf >= 10 and nf > len(figs) / 2 and art_max == (nums[-1] if nums else None):
            avisos.append(f'{pq}: {nf} de les {len(figs)} figures són a l\'article {art_max}, l\'últim: segurament són les d\'un annex mal assignades')
    fx = L('fitxes.json', [])
    ids = [f.get('id') for f in fx]
    for i in {i for i in ids if ids.count(i) > 1}:
        errors.append(f'{pq}: fitxa {i} repetida')
    norm = lambda k: str(k).upper().replace('CLAU', '').replace(' ', '').lstrip('Z')
    claus_norm = {norm(k) for k in cl}
    sense = sorted({str(k) for f in fx for k in (f.get('claus') or []) if isinstance(k, (str, int)) and norm(k) not in claus_norm})
    if cl and sense:
        avisos.append(f'{pq}: fitxes amb claus que no són a claus.json: {", ".join(sense[:15])}')
    # la superfície de la fitxa ha de coincidir amb la que diu el seu text (si en diu alguna)
    def nombre(t):
        t = t.strip().rstrip('.,')
        if ',' in t: t = t.replace('.', '').replace(',', '.')
        elif re.fullmatch(r'\d{1,3}(\.\d{3})+', t): t = t.replace('.', '')
        try: return float(t)
        except ValueError: return None
    RX_SUP = re.compile(r"superfície (?:total |bruta )?(?:de l.àmbit|de la unitat(?: d.actuació)?|del polígon)(?: és)?(?: de)?\s*:?\s*([\d.,]+)\s*m", re.I)
    dif = []
    for f in fx:
        sup = f.get('superficie_m2')
        if not isinstance(sup, (int, float)) or not sup or f.get('superficie_nota'): continue
        txt = json.dumps({k: v for k, v in f.items() if k not in ('historial', 'abans')}, ensure_ascii=False)
        vals = [v for v in (nombre(m) for m in RX_SUP.findall(txt)) if v]
        if vals and all(abs(v - sup) > max(1, sup * 0.01) for v in vals):
            dif.append(f'{f.get("nom") or f.get("id")} ({sup:g} ≠ {vals[0]:g})')
    if dif:
        avisos.append(f'{pq}: superfície de la fitxa diferent de la del text a {len(dif)} fitxes: {", ".join(dif[:8])}{"…" if len(dif) > 8 else ""}')
    # codis amb restes d'OCR: barres, o majúscula seguida de minúscula al final («069Bb»)
    sosp = [f.get('nom') for f in fx if isinstance(f.get('nom'), str) and re.search(r'/|\d[A-Z][a-z]$', f['nom'])]
    if sosp:
        avisos.append(f'{pq}: codis de fitxa sospitosos (OCR?): {", ".join(sosp[:10])}')
    # els desglossaments han de sumar el seu total (la cessió i el verd privat poden anar a part)
    mal = []
    for f in fx:
        for camp, tot in (('sistemes_m2', 'total_sistemes_m2'), ('zones_m2', 'total_zones_m2')):
            d, t = f.get(camp), f.get(tot)
            if not isinstance(d, dict) or not isinstance(t, (int, float)) or not d: continue
            vals = {k: v for k, v in d.items() if isinstance(v, (int, float))}
            s_ = sum(vals.values()); s2 = sum(v for k, v in vals.items() if k not in ('Cessió', 'Verd privat'))
            vp = (f.get('sistemes_m2') or {}).get('Verd privat', 0) if camp == 'zones_m2' else 0
            if f.get('quadra') is not False and all(abs(x - t) > 2 for x in (s_, s2, s_ - vals.get('Cessió', 0), s_ + (vp or 0))):
                mal.append(f.get('nom') or f.get('id'))
    if mal:
        avisos.append(f'{pq}: desglossament que no suma el total en fitxes no marcades: {", ".join(sorted(set(mal))[:10])}')
    # taules de superfícies («taula»: {sistemes: [...], zones: [...]})
    buides, sensecodi, nosuma = [], [], []
    for f in fx:
        t = f.get('taula')
        if not isinstance(t, dict) or not t or f.get('derogada'): continue     # {}: la fitxa no té taula (remet a un pla parcial)
        files = [r for k in ('sistemes', 'zones') for r in (t.get(k) or [])]
        nom = f.get('nom') or f.get('id')
        if not files or not t.get('zones'): buides.append(nom); continue     # sistemes sense zones: s'han perdut les zones
        if any(not r.get('codi') for r in files):          # sense superfície és normal: sistemes que la cessió pot triar
            sensecodi.append(nom)
        sup = f.get('superficie_m2')
        if isinstance(sup, (int, float)) and sup:
            s_ = sum(r['sup'] for r in files if isinstance(r.get('sup'), (int, float)) and not r.get('subtotal'))
            if abs(s_ - sup) > max(2, sup * 0.001): nosuma.append(f'{nom} ({s_:.2f} ≠ {sup:g})')
    if buides: avisos.append(f'{pq}: fitxes amb la taula de superfícies buida o sense zones: {", ".join(buides[:10])}')
    if sensecodi: avisos.append(f'{pq}: taules de superfícies amb files sense codi: {", ".join(sensecodi[:10])}')
    if nosuma: avisos.append(f'{pq}: taules de superfícies que no sumen la de l\'àmbit: {", ".join(nosuma[:8])}{"…" if len(nosuma) > 8 else ""}')
    # textos de fitxa que comencen amb una paraula tallada (minúscula al començament d'un camp de text)
    tall = sorted({f.get('nom') or f.get('id') for f in fx for k, v in f.items()
                   if isinstance(v, str) and len(v) > 15 and k not in ('id', 'nom', 'nom_ocr', 'font', 'pdf_drive_id')
                   and re.match(r'^(rea|mbit|bit|ona|unes|tre)\b', v)})
    if tall:
        avisos.append(f'{pq}: textos de fitxa que comencen amb una paraula tallada: {", ".join(list(tall)[:10])}')
    # restes típiques de l'OCR o de l'extracció en el text (articles i fitxes): avís, no error
    OCR = [(r'\d\s?m7\b', '«m7» (m2)'), (r'\b[Pp]arcel l(?:aci|es\b|a\b)', '«parcel l…» (parcel·l…)'),
           (r'\b[Pp]arcel\.l', '«parcel.l…» (parcel·l…)'), (r'\b[Cc]ol\.l', '«col.l…» (col·l…)'),
           (r'\s\d+\s+\d+\.\s+[A-ZÀ-Ú]{4,}', "text d'índex colat («31 2. BÉNS…»)"), (r'—s—s+|ssssssss', 'traços de plànol («—sssss»)')]
    textos = [(f'article {a.get("n")}', (a.get('titol') or '') + ' ' + text_de(a)) for a in arts] + \
             [(f'fitxa {f.get("id")}', json.dumps({k: v for k, v in f.items() if k not in ('historial', 'abans')}, ensure_ascii=False)) for f in fx]
    for pat, nom in OCR:
        on = [q for q, t in textos if re.search(pat, t)]
        if on:
            avisos.append(f'{pq}: possible error d\'OCR {nom} a {len(on)} llocs: {", ".join(on[:5])}{"…" if len(on) > 5 else ""}')
    print(f'{pq}: {len(arts)} articles, {len(cl)} claus, {len(fx)} fitxes')

for a in avisos:
    print('AVÍS ', a)
for e in errors:
    print('ERROR', e)
sys.exit(1 if errors else 0)
