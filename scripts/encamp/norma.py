# -*- coding: utf-8 -*-
"""Encamp: genera les vistes en el format comú de norma/ (document.json, articles.json, claus.json, fitxes.json) a partir
de les taules de norma/encamp/taules/ (la font, que llegeix scripts/build-data.mjs). Així Encamp entra a l'índex
(norma/index.json), a la validació i a les vistes en Markdown igual que les altres parròquies.

Aquests quatre fitxers es generen: no s'editen a mà. El que s'edita són les taules.

    python3 scripts/encamp/norma.py
"""
import json, os, re
from collections import OrderedDict

D = 'norma/encamp'
L = lambda n: json.load(open(f'{D}/taules/{n}.json', encoding='utf-8'))['files']
vig = lambda r: (r.get('vigent') or 'SÍ').upper() != 'NO'
num = lambda s: int(m.group(1)) if (m := re.match(r'^Article\s+(\d+)$', s or '')) else (s or '').strip()

# ---- document: les modificacions, de la taula de documents
fonts = OrderedDict()
# el títol, de la primera fila de la modificació que en diu la fase (algunes files la deixen buida)
for d in sorted(L('documents'), key=lambda d: not d.get('fase_aprovacio')):
    m = d.get('modificacio')
    if m and m not in fonts:
        fonts[m] = {'id': m, 'titol': 'POUPE (revisió 2019) — Aprovació definitiva' if m == 'M00' else (d.get('fase_aprovacio') or f'Modificació {m[1:]}'),
                    'tipus': 'normes' if m == 'M00' else 'modificació', 'bopa': {'num': d.get('bopa_num'), 'data': d.get('bopa_data')}}
fonts = sorted(fonts.values(), key=lambda f: f['id'])
doc = {'parroquia': 'Encamp', 'nom': "Pla d'Ordenació i Urbanisme de la Parròquia d'Encamp (POUPE)", 'pla': 'POUPE',
       'versio': f"POUPE (revisió 2019, vigent des del 2021) consolidat amb les modificacions fins a la {fonts[-1]['id']}",
       'vigent_des_de': '2021-06-02', 'normes_pdf': None, 'desfasament_pagines': 0,
       'dades': {'font': "taules/ i web/ (abans, el full de càlcul de Google): les llegeix scripts/build-data.mjs",
                 'vistes': 'articles.json, claus.json, fitxes.json i document.json: generats per scripts/encamp/norma.py'},
       'guions': {'migracio': 'scripts/encamp/full-a-json.mjs', 'vistes': 'scripts/encamp/norma.py'},
       'fonts': fonts}
json.dump(doc, open(f'{D}/document.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---- articles (amb els apartats; els que ja no són vigents, a l'historial)
aps = L('apartats')
arts = []
for a in L('articles'):
    if not vig(a):
        continue
    nou = [{'n': x.get('apartat', ''), 't': x.get('text', '')} for x in aps if x.get('article') == a['article'] and vig(x)]
    vell = [x for x in aps if x.get('article') == a['article'] and not vig(x)]
    r = {'n': num(a['article']), 'titol': a.get('titol', ''), 'titol_doc': a.get('titol_doc') or a.get('document', ''),
         'capitol': a.get('capitol', ''), 'seccio': a.get('seccio', ''), 'pagina': int(a['pagina']) if a.get('pagina') else None,
         **({'url': a['url']} if a.get('url', '').startswith('https://drive') else {}), 'apartats': nou, 'text': '\n'.join(((x['n'] + ' ') if x['n'] else '') + x['t'] for x in nou)}
    if vell:
        mods = sorted({x.get('modificacio') for x in aps if x.get('article') == a['article'] and vig(x)} - {None})
        r['historial'] = [{'per': mods[-1] if mods else a.get('modificacio'), 'data': vell[0].get('vigent_fins_a'), 'tipus': 'modificat',
                           'abans': [{'n': x.get('apartat', ''), 't': x.get('text', '')} for x in vell]}]
    arts.append(r)
json.dump(arts, open(f'{D}/articles.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---- claus (amb els paràmetres; «pl», el text planer)
claus = OrderedDict()
for c in L('claus'):
    if not vig(c):
        continue
    claus[c['clau']] = {'n': c.get('nom_public') or c.get('denominacio_oficial', ''), 'nom_oficial': c.get('denominacio_oficial', ''),
                        't': c.get('tipus', ''), 'a': c.get('article', ''), 'f': c.get('denominacio_oficial', ''),
                        **({'f_planer': c['frase_planera']} if c.get('frase_planera') else {}),
                        **({'coef': c['coef_edificabilitat']} if c.get('coef_edificabilitat') else {}), 'valors': []}
for v in L('claus_parametres'):
    if vig(v) and v.get('clau') in claus:
        claus[v['clau']]['valors'].append({'p': v.get('parametre', ''), 'a': v.get('article', ''), 'no': v.get('valor_original', ''),
                                           **({'pl': v['text_planer']} if v.get('text_planer') else {}),
                                           **({'lletra': v['lletra']} if v.get('lletra') else {})})
json.dump({'_nota': 'Generat per scripts/encamp/norma.py a partir de norma/encamp/taules/ (claus i claus_parametres). No s\'edita a mà.',
           'claus': claus}, open(f'{D}/claus.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---- fitxes (les vigents; les substituïdes, a l'historial de la fitxa que les substitueix)
noms = {u['id_ua']: u.get('nom_oficial') or u['id_ua'] for u in L('unitats')}
CAMPS = ['volum', 'modificacio', 'vigent_des_de', 'tipus_fitxa', 'classificacio', 'superficie_m2', 'zones', 'subzones', 'alcades',
         'ordenacio', 'usos', 'gestio', 'descripcio', 'cobertura', 'edificabilitat_max_m2', 'sistema_ordenacio', 'parcela_minima_m2',
         'front_minim_m', 'pdf_drive_id']
totes = L('fitxes')
fx = []
for f in totes:
    if not vig(f):
        continue
    r = {'id': f['id_fitxa'], 'nom': noms.get(f['id_ua'], f['id_ua']), 'ua': f['id_ua'],
         **{k: f[k] for k in CAMPS if f.get(k)},
         # «(Clau 5A/B)» són dues claus, la 5A i la 5B (com fa build-data.mjs)
         'claus': [c for x in re.findall(r'\(Clau\s+([^)]+)\)', (f.get('zones', '') + ' ' + f.get('subzones', '')))
                   for c in ([x] if '/' not in x else [x.split('/')[0]] + [re.match(r'^\d*', x).group() + y for y in x.split('/')[1:]])]}
    ant = [g for g in totes if not vig(g) and g.get('substituida_per') == f['id_fitxa']]
    if ant:
        r['historial'] = [{'per': f.get('modificacio'), 'tipus': 'substituïda', 'abans': g['id_fitxa'], 'data': g.get('vigent_fins_a')} for g in ant]
    fx.append(r)
json.dump(fx, open(f'{D}/fitxes.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'{len(fonts)} fonts, {len(arts)} articles, {len(claus)} claus ({sum(len(c["valors"]) for c in claus.values())} paràmetres), {len(fx)} fitxes')
