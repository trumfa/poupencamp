# -*- coding: utf-8 -*-
"""Genera les vistes llegibles de la norma a partir de les dades (vegeu norma/INSTRUCCIONS.md).

La font són els JSON de norma/<parròquia>/ (document.json, articles.json, claus.json, fitxes.json).
Aquest guió en fa, sense tocar-los:
  norma/<pq>/README.md            l'índex de la parròquia: documents, vigència, títols, claus, fitxes
  norma/<pq>/normes/NN-*.md       les normes urbanístiques, un fitxer per títol, un apartat per article
  norma/<pq>/claus.md             les claus de zona amb tots els paràmetres i l'article d'on surten
  norma/<pq>/fitxes/<ID>.md       una fitxa per unitat d'actuació
  norma/<pq>/figures/*.webp       (amb --figures) les figures de les normes, retallades del PDF
  norma/index.json                l'índex de tot (per al cercador i el MCP)
Els .md es tornen a fer sencers cada vegada: no s'editen a mà.

    python3 scripts/norma/genera.py [--figures] [parròquia ...]
"""
import json, os, re, sys, glob, hashlib, shutil, unicodedata

ARREL = os.path.join(os.path.dirname(__file__), '..', '..')
NORMA = os.path.normpath(os.path.join(ARREL, 'norma'))
FIGURES = '--figures' in sys.argv
def carpetes(norma):
    """les carpetes amb document.json: norma/<parròquia>/ i norma/andorra/<llei>/"""
    return sorted(os.path.relpath(dp, norma) for dp, _, fs in os.walk(norma) if 'document.json' in fs)


PQS = [a for a in sys.argv[1:] if not a.startswith('--')] or carpetes(NORMA)


def slug(s):
    s = unicodedata.normalize('NFD', s.lower())
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')[:60]


def ancora(n):
    """31 → art-31; «208 bis» → art-208-bis"""
    return 'art-' + slug(str(n))


def llegeix(pq, f, defecte=None):
    p = os.path.join(NORMA, pq, f)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else defecte


def escriu(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(text.rstrip() + '\n')


def neteja(dir_):
    if os.path.isdir(dir_):
        shutil.rmtree(dir_)


def titol_bonic(t):
    """«TÍTOL III  RÈGIM URBANÍSTIC» → «Títol III. Règim urbanístic»"""
    t = re.sub(r'\s+', ' ', t or '').strip()
    m = re.match(r'^(TÍTOL|CAPÍTOL|SECCIÓ)\s+([IVXLC\d]+)[\.\s:-]*(.*)$', t, re.I)
    if not m:
        return t
    resta = m.group(3).strip()
    resta = resta[:1].upper() + resta[1:].lower() if resta.isupper() else resta
    return f'{m.group(1).capitalize()} {m.group(2)}' + (f'. {resta}' if resta else '')


# ------------------------------------------------------------------ figures
def figures(pq, doc, articles):
    """Retalla del PDF de les normes les imatges i els dibuixos vectorials grans; els assigna a l'article
    de la pàgina. Desa norma/<pq>/figures/ i figures.json (pàgina, fitxer, article)."""
    import pymupdf
    font = doc.get('normes_pdf')
    if not font or not os.path.exists(os.path.join(ARREL, font)):
        return []
    pdf = pymupdf.open(os.path.join(ARREL, font))
    desf = doc.get('desfasament_pagines', 0)       # pàgina del BOPA = pàgina del PDF + desfasament
    dir_ = os.path.join(NORMA, pq, 'figures')
    neteja(dir_); os.makedirs(dir_)
    from collections import Counter
    rep = Counter(im[0] for p in pdf for im in p.get_images(full=True))
    sortida = []
    primera = min(a['pagina'] for a in articles) - desf - 1      # abans del primer article: portada i índex
    for i, p in enumerate(pdf):
        if i < primera:
            continue
        caixes = []
        for im in p.get_images(full=True):
            if rep[im[0]] > 3:       # el logo de la capçalera, a totes les pàgines
                continue
            for r in p.get_image_rects(im[0]):
                if r.width > 60 and r.height > 40:
                    caixes.append(r)
        dib = [d['rect'] for d in p.get_drawings() if d['rect'].width < p.rect.width * 0.95]
        if len(dib) > 40:            # un esquema dibuixat: la caixa que els conté tots
            r = dib[0]
            for d in dib[1:]:
                r = r | d
            if r.height > 60:
                caixes.append(r)
        for k, r in enumerate(caixes):
            r = (r + (-6, -6, 6, 6)) & p.rect
            pix = p.get_pixmap(clip=r, dpi=150)
            nom = f'p{i + 1 + desf:03d}-{k + 1}.webp'
            tmp = os.path.join(dir_, nom[:-5] + '.png')
            pix.save(tmp)
            from PIL import Image
            im = Image.open(tmp)
            if im.width > 1400:
                im = im.resize((1400, round(im.height * 1400 / im.width)))
            im.save(os.path.join(dir_, nom), 'WEBP', quality=72)
            os.remove(tmp)
            sortida.append({'pagina': i + 1 + desf, 'fitxer': nom})
    # cada figura, a l'últim article que comença en aquella pàgina o abans
    per_pag = [(a['pagina'], a['n']) for a in articles]   # en l'ordre del document
    for f in sortida:
        abans = [n for pg, n in per_pag if pg <= f['pagina']]
        f['article'] = abans[-1] if abans else None
    json.dump(sortida, open(os.path.join(NORMA, pq, 'figures.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return sortida


# ------------------------------------------------------------------ normes
def text_article(a):
    if a.get('apartats'):
        linies = []
        for ap in a['apartats']:
            n = (ap.get('n') or '').strip()
            t = (ap.get('t') or '').strip()
            linies.append(f'**{n}** {t}' if n else t)
        return '\n\n'.join(linies)
    return (a.get('text') or '').strip()


ART_FITXER = {}


# remissions a les normes generals: «article 71 de la LGOTU», «article 6 del RU», «art. 31 del Reglament de construcció»
LLEIS = [('andorra/lgotu', r"(?:de la )?(?:Llei general d.ordenació del territori i urbanisme|LGOTU)"),
         ('andorra/reglament-urbanistic', r"(?:del )?(?:Reglament urbanístic|RU)\b"),
         # el Reglament de construcció NO s'enllaça: el que hi ha és el nou (Decret 449/2026, del 4-11-2026) i els POUP
         # carregats són anteriors i citen la numeració del reglament anterior. Quan un POUP es publiqui després del
         # 4-11-2026 i citi el nou, s'hi pot afegir: ('andorra/reglament-construccio', r"(?:del )?(?:Reglament de construcció|RC)\b")
         ('andorra/reglament-urbanitzacio', r"(?:del )?Reglament d.urbanització")]


def enllaca_lleis(text, pq):
    """converteix les remissions a articles de les normes generals en enllaços al seu .md"""
    if pq.startswith('andorra/'):
        return text
    for llei, nom in LLEIS:
        def sub(m):
            n = m.group(2).strip()
            clau = int(n) if n.isdigit() else n
            f = ART_FITXER.get((llei, clau))
            if not f:
                return m.group(0)
            return f'[{m.group(1)} {n} {m.group(3)}](../../{llei}/{f}#{ancora(clau)})'
        text = re.sub(r'(?i)\b(articles?|art\.)\s+(\d+(?: bis| ter)?)\s+(' + nom + ')', sub, text)
    return text


def normes(pq, doc, articles, figs):
    dir_ = os.path.join(NORMA, pq, 'normes')
    neteja(dir_)
    per_art = {}
    for f in figs:
        per_art.setdefault(f['article'], []).append(f)
    grups, ordre = {}, []
    for a in articles:
        t = a.get('titol_doc') or 'Normes'
        if t not in grups:
            grups[t] = []; ordre.append(t)
        grups[t].append(a)
    fitxers = []
    for i, t in enumerate(ordre, 1):
        nom = f'{i:02d}-{slug(titol_bonic(t))}.md'
        arts = grups[t]
        cos = [f'---\nparroquia: {pq}\npla: {doc["pla"]}\nversio: {doc["versio"]}\ntitol: "{titol_bonic(t)}"\n'
               f'articles: {arts[0]["n"]}-{arts[-1]["n"]}\ngenerat: scripts/norma/genera.py (no editar a mà)\n---\n',
               f'# {titol_bonic(t)}\n', f'*{doc["nom"]} · {doc["versio"]}*\n'] + \
              ([f'> **{doc["estat"].capitalize()}:** {doc.get("estat_nota", "")}\n'] if doc.get('estat') else [])
        cap = sec = sub = None
        for a in arts:
            if a.get('capitol') and a['capitol'] != cap:
                cap = a['capitol']; sec = None
                cos.append(f'## {titol_bonic(cap)}\n')
            if a.get('seccio') and a['seccio'] != sec:
                sec = a['seccio']; sub = None
                cos.append(f'### {titol_bonic(sec)}\n')
            if a.get('subseccio') and a['subseccio'] != sub:
                sub = a['subseccio']
                cos.append(f'**{sub}**\n')
            cap_art = a['titol'] if re.match(r'Disposició ', a['titol']) else f'Article {a["n"]}. {a["titol"]}'
            cos.append(f'<a id="{ancora(a["n"])}"></a>\n#### {cap_art}\n')
            if a.get('nota'):
                cos.append(f'> Nota: {a["nota"]}\n')
            if a.get('derogat'):
                cos.append(f'> **Derogat** per {a["derogat"].get("per")} ({a["derogat"].get("data", "")}).\n')
            cos.append(enllaca_lleis(text_article(a), pq) + '\n')
            for f in per_art.get(a['n'], []):
                cos.append(f'![{f.get("titol") or "Figura de la pàgina " + str(f["pagina"])}](../figures/{f["fitxer"]})\n')
            hist = a.get('historial') or []
            nota = f'*Font: {doc["versio"]}, pàgina {a.get("pagina")}*'
            if hist:
                nota += ' · *Modificat per: ' + ', '.join(h.get('per', '') for h in hist) + '*'
            cos.append(nota + '\n')
        escriu(os.path.join(dir_, nom), '\n'.join(cos))
        fitxers.append((nom, titol_bonic(t), arts[0]['n'], arts[-1]['n']))
        for a in arts:
            ART_FITXER[(pq, a['n'])] = f'normes/{nom}'
    return fitxers


# ------------------------------------------------------------------ claus
def claus(pq, doc, cl, art_fitxer):
    if not cl or not cl.get('claus'):
        return 0
    cos = [f'---\nparroquia: {pq}\ngenerat: scripts/norma/genera.py (no editar a mà)\n---\n',
           f'# Claus de zona · {doc["nom"]}\n', f'*{doc["versio"]}*\n']
    for k, c in cl['claus'].items():
        cos.append(f'<a id="clau-{slug(k)}"></a>\n## Clau {k}. {c.get("n", "")}\n')
        if c.get('f'):
            cos.append(c['f'] + '\n')
        if c.get('a'):
            cos.append(f'Regulació: {enllac_art(c["a"], art_fitxer)}\n')
        cos.append('| Paràmetre | Què diu la norma | En planer | Article |\n|---|---|---|---|')
        for v in c.get('valors', []):
            cel = lambda s: (s or '').replace('|', '\\|').replace('\n', ' ')
            cos.append(f'| {cel(v.get("p"))} | {cel(v.get("no"))} | {cel(v.get("pl"))} | {enllac_art(v.get("a"), art_fitxer)} |')
        cos.append('')
    escriu(os.path.join(NORMA, pq, 'claus.md'), '\n'.join(cos))
    return len(cl['claus'])


def enllac_art(a, art_fitxer):
    """«Article 133» → enllaç al .md del títol on és"""
    if not a:
        return ''
    def sub(m):
        n = int(m.group(1))
        f = art_fitxer.get(n)
        return f'[{m.group(0)}]({f}#{ancora(n)})' if f else m.group(0)
    return re.sub(r'(?:Article|art\.)\s*(\d+)', lambda m: sub(m), str(a))


# ------------------------------------------------------------------ fitxes
def valor_md(v, nivell=0):
    if v is None or v == '' or v == [] or v == {}:
        return ''
    if isinstance(v, bool):
        return 'Sí' if v else 'No'
    if isinstance(v, (str, int, float)):
        return str(v)
    if isinstance(v, list) and v and all(isinstance(x, dict) for x in v) and \
            all(isinstance(y, (str, int, float, type(None))) for x in v for y in x.values()) and \
            not all(set(x) <= {'n', 't'} for x in v):
        # una llista de registres simples: una taula
        cols = [c for c in dict.fromkeys(k for x in v for k in x) if any(x.get(c) not in (None, '') for x in v)]
        cel = lambda y: '' if y is None else str(y).replace('|', '\\|').replace('\n', ' ')
        return '\n'.join(['| ' + ' | '.join(ETIQ.get(c, c) for c in cols) + ' |', '|' + '---|' * len(cols)] +
                         ['| ' + ' | '.join(cel(x.get(c)) for c in cols) + ' |' for x in v])
    if isinstance(v, dict) and any(isinstance(x, list) for x in v.values()):
        return '\n\n'.join(f'**{ETIQ.get(k, k).capitalize()}**\n\n' + valor_md(x, nivell + 1) for k, x in v.items() if valor_md(x))
    if isinstance(v, list):
        if all(isinstance(x, (str, int, float)) for x in v):
            return ', '.join(map(str, v))
        if all(isinstance(x, dict) for x in v) and all(set(x) <= {'n', 't', 'titol', 'text', 'p', 'v', 'valor', 'nom'} for x in v):
            return '\n'.join(f'- {"**" + str(x.get("n") or x.get("titol") or x.get("p") or x.get("nom")) + "** " if (x.get("n") or x.get("titol") or x.get("p") or x.get("nom")) else ""}'
                             f'{x.get("t") or x.get("text") or x.get("v") or x.get("valor") or ""}' for x in v)
        return '\n'.join('- ' + valor_md(x, nivell + 1).replace('\n', '\n  ') for x in v)
    if isinstance(v, dict):
        return '\n'.join(f'- **{ETIQ.get(k, k)}**: ' + valor_md(x, nivell + 1).replace('\n', '\n  ') for k, x in v.items() if valor_md(x))
    return str(v)


ETIQ = {'index_edificabilitat_net': 'Índex d\'edificabilitat net', 'sostre_maxim_residencial': 'Sostre màxim residencial (m²)',
        'sostre_maxim_activitat': "Sostre màxim d'activitat (m²)", 'idoneitat_territorial': 'Idoneïtat territorial',
        'riscos_geologics': 'Afectació per riscos geològics', 'riscos_allaus': "Afectació per risc d'allaus", 'zonificacions': 'Zonificació',
        'nom_ocr': 'Codi tal com s\'ha llegit', 'quart_ocr': 'Quart tal com s\'ha llegit', 'nota': 'Nota', 'quart': 'Quart', 'urbanitzacio': 'Urbanització', 'proximitat_bic_epa': 'Proximitat BIC/EPA', 'conveni': 'Conveni amb el Comú',
        'consideracions_mediambientals': 'Consideracions mediambientals', 'desenvolupament': 'Desenvolupament',
        'cessio_obligatoria': 'Percentatge de cessió obligatòria', 'sistemes_m2': 'Sistemes (m²)', 'zones_m2': 'Zones (m²)',
        'total_sistemes_m2': 'Total sistemes (m²)', 'total_zones_m2': 'Total zones (m²)', 'text': 'Determinacions',
        'pagina': 'Pàgina', 'font': 'Document', '_revisar': 'A revisar (lectura automàtica)', 'codi': 'Codi', 'sup': 'Superfície (m²)', 'pct': '%', 'nom': 'Nom', 'cls': 'Classificació (codi)', 'classificacio': 'Classificació', 'classe_text': 'Classificació',
        'superficie_m2': 'Superfície (m²)', 'claus': 'Claus', 'zona_text': 'Zona', 'pla_parcial': 'Pla parcial',
        'proteccio': 'Protecció', 'condicions': 'Condicions', 'apartats': 'Apartats', 'descripcio': 'Descripció',
        'objectius': 'Objectius', 'ambit_territorial': 'Àmbit territorial', 'parametres': 'Paràmetres', 'taula': 'Sistemes i zones',
        'totals': 'Totals', 'seccions': 'Altres determinacions', 'habitat': 'Habitatge', 'origen': 'Document d\'origen',
        'usos': 'Règim d\'usos', 'us': 'Ús', 'regim': 'Règim', 'quadre': 'Quadre', 'dades': 'Dades físiques',
        'sup_ambit_m2': 'Superfície de l\'àmbit (m²)', 'no_computable_m2': 'Sòl no computable (m²)', 'sup_bruta_m2': 'Superfície bruta (m²)',
        'no_edificable_m2': 'Superfície no edificable (m²)', 'vialitat_m2': 'Vialitat (m²)', 'sup_neta_m2': 'Superfície neta (m²)',
        'edificabilitat_maxima_m2': 'Edificabilitat màxima (m²)', 'index_edificabilitat_brut': 'Índex d\'edificabilitat brut (m²st/m²sòl)',
        'concepte': 'Concepte', 'm2': 'm² de sòl', 'pct_ambit': '% de l\'àmbit', 'aprofitament_m2': 'm² (aprofitament)',
        'pct_aprofitament': '% (aprofitament)', 'pagina_planol': 'Pàgina del plànol', 'planol_font': 'Plànol vigent', 'titol': 'Nom',
        'us_llegit': 'Ús (lectura)', 'pagines': 'Pàgines', 'titol_original': 'Títol original', 'vol': 'Volum', 'codi': 'Codi', 'capcalera': 'Capçalera'}
TREU = {'id', 'planol', 'bopa', 'quadra'}


def fitxes(pq, doc, fx):
    dir_ = os.path.join(NORMA, pq, 'fitxes')
    neteja(dir_)
    for f in fx:
        id_ = f.get('id') or slug(f.get('nom', ''))
        cos = [f'---\nparroquia: {pq}\nid: "{id_}"\ngenerat: scripts/norma/genera.py (no editar a mà)\n---\n',
               f'# {f.get("nom") or id_}\n', f'*{doc["nom"]} · {doc["versio"]}*\n']
        for t in f.get('en_tramit') or []:
            cos.append(f'> **Modificació en tràmit ({t.get("per")}):** {t.get("nota")}\n')
        for h in f.get('historial') or []:
            canvia = ', '.join(ETIQ.get(c, c) for c in h.get('canvia') or [])
            cos.append(f'> **Modificada per {h.get("per")}** ({h.get("data")}): {h.get("nota", "")}' + (f' Canvia: {canvia}.' if canvia else '') + '\n')
        for k, v in f.items():
            if k in TREU or k == 'nom' or k in ('historial', 'en_tramit'):
                continue
            if k == 'text' and isinstance(v, dict):      # la segona pàgina de la fitxa: apartats de text
                for sec, txt in v.items():
                    if txt:
                        cos.append(f'\n## {sec}\n\n{txt}\n')
                continue
            t = valor_md(v)
            if not t:
                continue
            if '\n' in t or len(t) > 90:
                cos.append(f'\n## {ETIQ.get(k, k)}\n\n{t}\n')
            else:
                cos.append(f'- **{ETIQ.get(k, k)}**: {t}')
        cos.append('')
        escriu(os.path.join(dir_, f'{id_}.md'), '\n'.join(cos))
    return len(fx)


# ------------------------------------------------------------------ índex de la parròquia
def readme(pq, doc, fitxers, ncl, fx):
    cos = [f'# {doc["nom"]}\n', '> Generat per `scripts/norma/genera.py` a partir dels JSON d\'aquesta carpeta. No s\'edita a mà.\n',
           f'**{"Versió" if doc.get("estat") else "Versió vigent"}:** {doc["versio"]}  ', f'**Parròquia:** {doc["parroquia"]}\n']
    if doc.get('estat'):
        cos.append(f'> **Atenció: {doc["estat"]}.** {doc.get("estat_nota", "")}\n')
    cos.append('## Documents d\'origen\n')
    for d in doc.get('fonts', []):
        bopa = d.get('bopa') or {}
        b = f'BOPA núm. {bopa["num"]}, {bopa["data"]}' if bopa.get('num') else (bopa.get('data') or '')
        cos.append(f'- **{d["id"]}** · {d["titol"]}' + (f' · {b}' if b else '') + (f' · [enllaç]({d["url"]})' if d.get('url') else ''))
    cos.append('\n## Normes urbanístiques\n')
    for nom, t, a0, a1 in fitxers:
        cos.append(f'- [{t}](normes/{nom}) · articles {a0}–{a1}')
    if ncl:
        cos.append(f'\n## Claus de zona\n\n[{ncl} claus amb tots els paràmetres](claus.md)')
    if fx:
        cos.append(f'\n## Fitxes de les unitats d\'actuació ({len(fx)})\n')
        cos.append(' · '.join(f'[{f.get("nom") or f.get("id")}](fitxes/{f.get("id")}.md)' for f in fx))
    if os.path.exists(os.path.join(NORMA, pq, 'historial.md')):
        cos.append('\n## Historial\n\n[Què ha canviat i quan](historial.md)')
    escriu(os.path.join(NORMA, pq, 'README.md'), '\n'.join(cos))


# ------------------------------------------------------------------ principal
index = {'generat_per': 'scripts/norma/genera.py', 'parroquies': {}, 'articles': [], 'claus': [], 'fitxes': []}
for pq in PQS:
    doc = llegeix(pq, 'document.json')
    articles = llegeix(pq, 'articles.json', [])
    cl = llegeix(pq, 'claus.json')
    fx = llegeix(pq, 'fitxes.json', [])
    figs = figures(pq, doc, articles) if FIGURES else (llegeix(pq, 'figures.json', []) or [])
    fitxers = normes(pq, doc, articles, figs)
    art_fitxer = {n: f for (p_, n), f in ART_FITXER.items() if p_ == pq}
    ncl = claus(pq, doc, cl, art_fitxer)
    nfx = fitxes(pq, doc, fx)
    readme(pq, doc, fitxers, ncl, fx)
    index['parroquies'][pq] = {'nom': doc['nom'], 'versio': doc['versio'], 'articles': len(articles), 'claus': ncl, 'fitxes': nfx, 'figures': len(figs)}
    for a in articles:
        index['articles'].append({'id': f'{pq}/{ancora(a["n"])}', 'parroquia': pq, 'n': a['n'], 'titol': a['titol'],
                                  'ubicacio': ' › '.join(titol_bonic(x) for x in (a.get('titol_doc'), a.get('capitol'), a.get('seccio')) if x),
                                  'fitxer': f'{pq}/{art_fitxer.get(a["n"])}#{ancora(a["n"])}', 'text': text_article(a)})
    for k, c in ((cl or {}).get('claus') or {}).items():
        index['claus'].append({'id': f'{pq}/clau-{k}', 'parroquia': pq, 'clau': k, 'nom': c.get('n'),
                               'parametres': [{'p': v.get('p'), 'norma': v.get('no'), 'planer': v.get('pl'), 'article': v.get('a')} for v in c.get('valors', [])]})
    for f in fx:
        index['fitxes'].append({'id': f'{pq}/{f.get("id")}', 'parroquia': pq, 'nom': f.get('nom'), 'cls': f.get('cls'), 'fitxer': f'{pq}/fitxes/{f.get("id")}.md'})
    print(f'{pq}: {len(articles)} articles en {len(fitxers)} fitxers, {ncl} claus, {nfx} fitxes, {len(figs)} figures')

# l'índex general manté les parròquies que no s'han regenerat ara
p = os.path.join(NORMA, 'index.json')
if os.path.exists(p) and len(PQS) < len(carpetes(NORMA)):
    vell = json.load(open(p, encoding='utf-8'))
    for clau in ('articles', 'claus', 'fitxes'):
        index[clau] = [x for x in vell[clau] if x['parroquia'] not in PQS] + index[clau]
    index['parroquies'] = {**{k: v for k, v in vell['parroquies'].items() if k not in PQS}, **index['parroquies']}
json.dump(index, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'norma/index.json: {len(index["articles"])} articles, {len(index["claus"])} claus, {len(index["fitxes"])} fitxes')
