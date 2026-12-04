# -*- coding: utf-8 -*-
"""Escaldes-Engordany: les claus de zona del POUPEE a norma/escaldes/claus.json, a partir dels articles consolidats.

Cada zona té un article («Zona d'edificació residencial aïllada. Intensitat I. Clau 4a», art. 114-139) amb els paràmetres
en taules de dues columnes: l'etiqueta a l'esquerra («Densitat màxima, neta d'habitatges») i la condició a la dreta. Al text
dels articles la taula queda en una sola línia («Paràmetre Condicions particulars Etiqueta text Etiqueta text…»). Les
etiquetes es llegeixen de la columna esquerra del PDF de les normes (x < 200) i serveixen per partir el text consolidat
(que ja porta les modificacions). La versió planera («pl») es fa a mà i es conserva.

    python3 scripts/escaldes/claus.py
"""
import json, os, re
import sys
import pymupdf
sys.path.insert(0, os.path.dirname(__file__))
from fitxes import linies, corregeix_usos  # noqa: E402  (el lector del quadre d'usos de les fitxes)

A = json.load(open('norma/escaldes/articles.json', encoding='utf-8'))
A18 = {a['n']: a for a in json.load(open('norma/escaldes/articles-2018.json', encoding='utf-8'))}
SORT = 'norma/escaldes/claus.json'
vell = json.load(open(SORT, encoding='utf-8'))['claus'] if os.path.exists(SORT) else {}
NN = lambda t: re.sub(r'\s+', ' ', t).strip()

# ---- 1. les etiquetes de la columna esquerra de les taules (pàgines dels art. 113-139)
d = pymupdf.open('static/escaldes/normes.pdf')
p0, p1 = A18[113]['pagina'], A18[140]['pagina']
ETIQ = set()
for i in range(p0 - 1, min(p1 + 1, len(d))):
    cur, ult = [], None
    for b in d[i].get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ''.join(s['text'] for s in l['spans']).strip()
            x, y = l['bbox'][0], l['bbox'][1]
            if not t:
                continue
            if 80 <= x < 200:
                if cur and ult is not None and y - ult < 14:
                    cur.append(t)
                else:
                    if cur:
                        ETIQ.add(NN(' '.join(cur)))
                    cur = [t]
                ult = y
            elif x >= 200 and cur and y - (ult or 0) > 1:
                ETIQ.add(NN(' '.join(cur))); cur, ult = [], None
    if cur:
        ETIQ.add(NN(' '.join(cur)))
ETIQ = {e.rstrip(':') for e in ETIQ if 3 < len(e) < 70 and not re.match(r'^(\d|Pàg|4\. NORMES|Article|Paràmetre$|Condicions particulars$)', e)
        and e[0].isupper()}
ETIQ -= {'Paràmetre', 'Condicions particulars'}
ORD = sorted(ETIQ, key=len, reverse=True)

VOCAB = [(r'^parcel.la m[íi]nima', 'Parcel·la mínima'), (r'^front m[íi]nim', 'Front mínim de parcel·la'),
         (r'^(edificabilitat|[íi]ndex d.edificabilitat|coeficient)', "Coeficient màxim d'edificabilitat"),
         (r'^densitat', 'Densitat màxima habitatges'), (r'^ocupaci[óo] m[àa]xima', 'Ocupació màxima de la parcel·la'),
         (r'^al[çc]ada reguladora|^al[çc]ada m[àa]xima|^nombre (m[àa]xim )?de plantes', 'Alçades reguladores'),
         (r'^punt d.aplicaci', 'Aplicació de les alçades reguladores'), (r'^separaci[óo] (a|al) (vial|carrer)|^posici[óo] de l.edificaci', 'Separació a vial'),
         (r'^separaci', 'Separacions a veïns'), (r'^dimensi[óo] m[àa]xima|^superf[íi]cie m[àa]xima edificable', 'Dimensió màxima en planta'),
         (r'^planta (subterr|soterr)', 'Planta soterrani'), (r'^(planta )?sota ?coberta|^espai sota coberta', 'Planta sota coberta'),
         (r'^adaptaci[óo] topogr|^moviment de terres', 'Modificació del terreny'),
         (r'^s[òo]l de parcel.la lliure|^espais? lliures?', 'Acabats de la parcel·la lliure d’edificació'),
         (r'^(edificacions|construccions) auxiliars', 'Edificacions auxiliars'), (r'^(composici[óo]|materials|fa[çc]ana|acabats)', 'Composició i acabats de façanes'),
         (r'^coberta', 'Cobertes'), (r'^cossos (sortints|volats)|^elements sortints', 'Cossos volats sobre la via pública'),
         (r'^(condicions d.)?[úu]s', 'Usos')]


def comu(e):
    for pat, nom in VOCAB:
        if re.search(pat, e.lower()):
            return nom
    return None


def parteix(t):
    """«Paràmetre Condicions particulars Etiqueta text Etiqueta text» → [(etiqueta, text)]"""
    t = NN(re.sub(r'^.*?Paràmetre Condicions particulars', '', t))
    pos = []
    for e in ORD:
        for m in re.finditer(r'(?:^|(?<=[.:;)»”]\s)|(?<=\s))' + re.escape(e) + r'(?=\s+[A-ZÀ-ÚÇ\d«“(]|$)', t):
            if not any(a <= m.start() < b for a, b, _ in pos):
                pos.append((m.start(), m.end(), e))
    pos.sort()
    out = []
    for k, (a, b, e) in enumerate(pos):
        fi = pos[k + 1][0] if k + 1 < len(pos) else len(t)
        out.append((e, t[b:fi].strip()))
    return out


# ---- 2. el quadre d'usos de cada zona, llegit del PDF com el de les fitxes
NUMS = sorted(A18)
def pagines(n):
    seg = next((m for m in NUMS if m > n), n)
    return range(A18[n]['pagina'] - 1, A18[seg]['pagina'])
USOS_ART = {}
for n in range(113, 140):
    if n not in A18:
        continue
    us = []
    for i in pagines(n):
        if 0 <= i < len(d):
            _, u = linies(d[i])
            for x in u:
                x['_p'] = i
            us += u
    if us:
        USOS_ART[n] = us
tmp = [{'usos': v} for v in USOS_ART.values()]
corregeix_usos(tmp)
for (n, _), t in zip(list(USOS_ART.items()), tmp):
    USOS_ART[n] = t['usos']


def planer_usos(n):
    us = USOS_ART.get(n)
    if not us:
        return ''
    g = {}
    for u in us:
        r = u['regim'].lower()
        k = 'dominant' if r.startswith('dominant') else 'compatible' if r.startswith('compatible') else 'condicionat' if r.startswith('condicionat') else 'incompatible'
        g.setdefault(k, []).append(u['us'].lower() + (f" {r.split(' ', 1)[1]}" if k == 'condicionat' and ' ' in r else ''))
    parts = [f"Ús principal: {', '.join(g['dominant'])}." if g.get('dominant') else '',
             f"També s'hi pot fer: {', '.join(g['compatible'])}." if g.get('compatible') else '',
             f"Amb condicions (vegeu les notes del text): {', '.join(g['condicionat'])}." if g.get('condicionat') else '',
             f"No s'hi pot fer: {', '.join(g['incompatible'])}." if g.get('incompatible') else '']
    return ' '.join(x for x in parts if x)


def text_usos(n, original):
    us = USOS_ART.get(n)
    if not us:
        return NN(original)
    llista = '; '.join(f'{u["us"]}: {u["regim"].lower()}' for u in us)
    m = re.search(r'(Els diferents condicionants|En general, els diferents|\(1\))', original)
    return llista + '.' + (' ' + NN(original[m.start():]) if m else '')


PLANER = json.load(open('norma/escaldes/claus-planer.json', encoding='utf-8'))['pl'] if os.path.exists('norma/escaldes/claus-planer.json') else {}
claus, ordre = {}, []
for a in A:
    m = re.search(r'\b[Cc]lau\s+(\d[a-e]?)\b', a['titol'])
    if not (113 <= a['n'] <= 139) or not m:
        continue
    k = m.group(1)
    nom = NN(re.sub(r'\.?\s*[Cc]lau\s+\d[a-e]?\s*$', '', a['titol']))
    c = {'n': nom, 't': 'zona', 'a': f'Article {a["n"]}', 'f': '', 'valors': []}
    for ap in a['apartats']:
        t = ap['t']
        if not c['f'] and re.match(r'^(Descripció|Definició)', t):
            c['f'] = NN(re.sub(r'^(Descripció|Definició)\.?:?\s*', '', t))[:900]
        if 'Paràmetre Condicions particulars' in t:
            sub = NN(t.split('Paràmetre Condicions particulars')[0]).rstrip(':')
            for e, v in parteix(t):
                if not v:
                    continue
                c['valors'].append({'p': comu(e) or e, 'a': f'Article {a["n"]}', 'no': v[:3000], 't_article': e, 'apartat': ap['n'].rstrip('.'),
                                    **({'grup': sub} if sub else {})})
        elif re.match(r'^(Condicions d.ús|Usos|Règim d.usos)', t):
            c['valors'].append({'p': 'Usos', 'a': f'Article {a["n"]}', 'no': text_usos(a['n'], t)[:3500], 't_article': 'Usos', 'apartat': ap['n'].rstrip('.'),
                                **({'pl': planer_usos(a['n'])} if planer_usos(a['n']) else {})})
    if not c['valors']:          # zona sense taula de paràmetres (1b, 8e): cada apartat és una condició
        for ap in a['apartats'][1:]:
            t = NN(ap['t'])
            if len(t) > 20:
                et = re.split(r'[.:]', t, maxsplit=1)[0][:60] if len(re.split(r'[.:]', t, maxsplit=1)[0]) < 60 else 'Condicions'
                c['valors'].append({'p': comu(et) or et, 'a': f'Article {a["n"]}', 'no': t[:3000], 't_article': et, 'apartat': ap['n'].rstrip('.')})
    pl = {(v['p'], v['a'], v.get('t_article')): v.get('pl') for v in (vell.get(k) or {}).get('valors', []) if v.get('pl')}
    for v in c['valors']:
        if (v['p'], v['a'], v.get('t_article')) in pl and not v.get('pl'):
            v['pl'] = pl[(v['p'], v['a'], v.get('t_article'))]
        if PLANER.get(f"{k}|{v.get('t_article')}"):
            v['pl'] = PLANER[f"{k}|{v.get('t_article')}"]
    claus[k] = c
    ordre.append(k)

out = {'_nota': "Claus de zona del POUPEE d'Escaldes-Engordany, generades per scripts/escaldes/claus.py a partir dels articles "
                "consolidats (amb les modificacions). «no» és el text literal; «pl», la versió planera (feta a mà).",
       'claus': {k: claus[k] for k in ordre}}
json.dump(out, open(SORT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'{len(ETIQ)} etiquetes de taula')
for k in ordre:
    print(f'{k:4} {len(claus[k]["valors"]):2} paràmetres · {claus[k]["n"][:60]} · sense nom comú: {sum(1 for v in claus[k]["valors"] if v["p"] == v["t_article"] and v["p"] != "Usos")}')
