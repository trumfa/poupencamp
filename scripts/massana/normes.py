# -*- coding: utf-8 -*-
"""La Massana: les normes urbanístiques del POUP (2a revisió) a norma/massana/articles.json.

Estructura del PDF: «TÍTOL 1. …», «CAPÍTOL 1. …», «SECCIÓ 2.1. …», subseccions «6.6.1. ZONA … (CLAU ZS1)» i
«article N. Títol» (en minúscula). Les pàgines 1–8 són la portada i l'índex. Els croquis i figures porten
text (cotes, rètols) que no és de la norma: es descarten els blocs de text que cauen dins una figura.

    python3 scripts/massana/normes.py NORMES.pdf norma/massana/articles.json
"""
import json, re, sys
import pymupdf

PDF, SORTIDA = sys.argv[1], sys.argv[2]
doc = pymupdf.open(PDF)
PRIMERA = 9


def figures(p):
    """caixes de les figures de la pàgina: imatges i grups de dibuixos"""
    caixes = [r for im in p.get_images(full=True) for r in p.get_image_rects(im[0]) if r.width > 40 and r.height > 30]
    dib = [d['rect'] for d in p.get_drawings() if d['rect'].width < p.rect.width * 0.9 and not (d['rect'].height < 2 and d['rect'].width > 200)]
    # agrupa els dibuixos que es toquen (amb 12 pt de marge)
    grups = []
    for r in dib:
        r = pymupdf.Rect(r)
        for g in grups:
            if (g + (-12, -12, 12, 12)).intersects(r):
                g |= r; break
        else:
            grups.append(r)
    for _ in range(3):   # fusiona grups que s'han tocat després
        nou = []
        for g in grups:
            for h in nou:
                if (h + (-12, -12, 12, 12)).intersects(g):
                    h |= g; break
            else:
                nou.append(pymupdf.Rect(g))
        grups = nou
    caixes += [g for g in grups if g.width > 60 and g.height > 50]
    return caixes


linies = []   # (text, pàgina)
for i in range(PRIMERA - 1, len(doc)):
    p = doc[i]
    figs = figures(p)
    for b in p.get_text('blocks'):
        r = pymupdf.Rect(b[:4])
        if b[6] != 0 or any(f.contains(r) or (f & r).get_area() > 0.6 * r.get_area() for f in figs):
            continue
        for l in b[4].split('\n'):
            s = l.strip()
            if not s or s == 'NORMES URBANÍSTIQUES' or re.fullmatch(r'\d{1,3}', s) or re.fullmatch(r'Fig\.\s*\d+', s):
                continue
            linies.append((s, i + 1))

arts, cur = [], None
titol = capitol = seccio = subseccio = ''
MAJ = lambda s: re.sub(r'\(.*?\)', '', s).upper() == re.sub(r'\(.*?\)', '', s)   # majúscules, llevat del que va entre parèntesis
for s, pg in linies:
    m = re.match(r'^TÍTOL\s+(\d+)\.\s*(.*)$', s)
    if m and MAJ(s):
        titol = f'TÍTOL {m.group(1)}. {m.group(2)}'.strip(); capitol = seccio = subseccio = ''; cur = None; continue
    m = re.match(r'^CAPÍTOL\s+(\d+)\.\s*(.*)$', s)
    if m and MAJ(s):
        capitol = f'CAPÍTOL {m.group(1)}. {m.group(2)}'.strip(); seccio = subseccio = ''; cur = None; continue
    m = re.match(r'^SECCIÓ\.?\s+([\d.]+)\.?-?\s*(.*)$', s)
    if m and MAJ(s):
        seccio = f'SECCIÓ {m.group(1).rstrip(".")}. {m.group(2)}'.strip(); subseccio = ''; cur = None; continue
    m = re.match(r'^(\d+\.\d+\.\d+)\.?\s+([A-ZÀÈÉÍÒÓÚÇ].*)$', s)
    if m and MAJ(m.group(2)) and len(s) < 140:
        subseccio = f'{m.group(1)}. {m.group(2)}'; cur = None; continue
    if re.match(r'^ZONA\b.*\((?:clau )?[A-Z][A-Z0-9*]+\)$', s, re.I) and MAJ(s) and len(s) < 120:   # «ZONA RESIDENCIAL 1 (clau ZR1)», sense número
        subseccio = s; cur = None; continue
    m = re.match(r'^article\s+(\d+)\.\s*(.*)$', s)
    if m:
        cur = {'n': int(m.group(1)), 'titol': m.group(2).strip().rstrip('.'), 'titol_doc': titol, 'capitol': capitol,
               'seccio': seccio, 'subseccio': subseccio, 'pagina': pg, 'linies': []}
        arts.append(cur); continue
    if cur is not None:
        cur['linies'].append(s)

# els apartats: «1.», «a)», «b.1)», «-»; les línies partides s'ajunten
APARTAT = re.compile(r'^((?:\d{1,2}\.)|(?:[a-z]\))|(?:[a-z]\.\d+\))|(?:[a-z]\.(?=\s+[A-ZÀÈÉÍÒÓÚ]))|(?:[–\-•]))\s*(.*)$')
for a in arts:
    aps, act = [], None
    for l in a.pop('linies'):
        sol = re.fullmatch(r'(\d{1,2}\.|[a-z]\)|[a-z]\.|[a-z]\.\d+\)|[–\-•])', l)   # el marcador sol en una línia
        if sol:
            act = {'n': sol.group(1), 't': ''}; aps.append(act); continue
        m = APARTAT.match(l)
        if m and not (act and act['t'] and not re.search(r'[.:;]$', act['t']) and m.group(1) in '-–' and False):
            act = {'n': m.group(1), 't': m.group(2)}; aps.append(act)
        elif act is None:
            act = {'n': '', 't': l}; aps.append(act)
        else:
            act['t'] = (act['t'] + ' ' + l).strip() if act['t'] else l
    for ap in aps:
        ap['t'] = re.sub(r'(\w)- (\w)', r'\1\2', re.sub(r'\s+', ' ', ap['t'])).strip()
    a['apartats'] = [ap for ap in aps if ap['t'] or ap['n']]
    a['text'] = '\n'.join(((ap['n'] + ' ') if ap['n'] else '') + ap['t'] for ap in a['apartats'])
    if not a['subseccio']:
        del a['subseccio']

# errada de numeració del document: després del 208 hi ha un segon «article 186» (també a l'índex)
vist = set()
for a in arts:
    if a['n'] in vist:
        assert a['n'] == 186, f'article {a["n"]} repetit'
        a['numero_original'] = a['n']; a['n'] = '208 bis'
        a['nota'] = "Al document s'anomena «article 186» (errada de numeració: va entre el 208 i el 209 i ja hi ha un article 186)."
    vist.add(a['n'])

json.dump(arts, open(SORTIDA, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
ns = [a['n'] for a in arts if isinstance(a['n'], int)]
print(f'{len(arts)} articles ({ns[0]}–{ns[-1]}); salts: {[f"{x}→{y}" for x, y in zip(ns, ns[1:]) if y != x + 1][:20]}')
