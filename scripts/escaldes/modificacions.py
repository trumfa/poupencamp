# -*- coding: utf-8 -*-
"""Escaldes-Engordany: aplica les modificacions definitives del POUPEE al text del 2018 i escriu articles.json consolidat.

Entrada: norma/escaldes/articles-2018.json (scripts/escaldes/normes.py) i els documents de cada modificació (carpeta
del Drive, descarregats en un directori). Sortida: norma/escaldes/articles.json, amb `historial` a cada article
modificat (el text d'abans, la modificació i la data). El seguiment és a norma/escaldes/modificacions.md.

Només s'apliquen les modificacions amb aprovació definitiva. Les que només tenen acord provisional (IV, V, VI) no s'hi
apliquen: es diuen a `en_tramit` de l'article perquè la web ho pugui avisar.

    python3 scripts/escaldes/modificacions.py DIRECTORI_DOCS
"""
import json, re, sys, os, copy
import pymupdf

D = sys.argv[1]
A = json.load(open('norma/escaldes/articles-2018.json', encoding='utf-8'))
per_n = {a['n']: a for a in A}
APARTAT = re.compile(r'^(\d{1,2}\.(?:\d{1,2}\.?)?|[a-z]\)|[–\-•])\s*(.*)$')


def apartats(linies):
    aps, act = [], None
    for l in [x.strip() for x in linies if x.strip()]:
        if re.fullmatch(r'(\d{1,2}\.|[a-z]\)|[–\-•])', l):
            act = {'n': l, 't': ''}; aps.append(act); continue
        m = APARTAT.match(l)
        if m and not (m.group(1) in '-–' and act and act['t'] and not re.search(r'[.:;]$', act['t'])):
            act = {'n': m.group(1), 't': m.group(2)}; aps.append(act)
        elif act is None:
            act = {'n': '', 't': l}; aps.append(act)
        else:
            act['t'] = (act['t'] + ' ' + l).strip()
    for ap in aps:
        ap['t'] = re.sub(r'(\w)- (\w)', r'\1\2', re.sub(r'\s+', ' ', ap['t'])).strip()
    return [ap for ap in aps if ap['t'] or ap['n']]


def text_de(aps):
    return '\n'.join(((ap['n'] + ' ') if ap['n'] else '') + ap['t'] for ap in aps)


def registra(n, mod, data, tipus, abans_aps, nota=''):
    a = per_n[n]
    a.setdefault('historial', []).append({'per': mod, 'data': data, 'tipus': tipus, 'abans': abans_aps, **({'nota': nota} if nota else {})})


def substitueix(n, mod, data, linies, titol=None, nota=''):
    """l'article sencer, amb el text nou"""
    a = per_n[n]
    registra(n, mod, data, 'modificat', copy.deepcopy(a['apartats']), nota)
    a['apartats'] = apartats(linies)
    a['text'] = text_de(a['apartats'])
    if titol:
        a['titol'] = titol


def substitueix_apartat(n, num, mod, data, text, nota=''):
    """només un apartat («2.», «5.»…): la resta de l'article queda igual"""
    a = per_n[n]
    abans = copy.deepcopy(a['apartats'])
    i = next((k for k, ap in enumerate(a['apartats']) if ap['n'].rstrip('.') == str(num)), None)
    if i is None:
        raise SystemExit(f'article {n}: no trobo l\'apartat {num}')
    a['apartats'][i] = {'n': f'{num}.', 't': re.sub(r'\s+', ' ', text).strip()}
    a['text'] = text_de(a['apartats'])
    registra(n, mod, data, 'modificat', abans, nota or f'apartat {num}')


def substitueix_bloc(n, num, mod, data, linies, nota=''):
    """un apartat numerat («4.3.») amb tot el que penja d'ell fins al següent apartat numerat"""
    a = per_n[n]
    abans = copy.deepcopy(a['apartats'])
    aps = a['apartats']
    i = next((k for k, ap in enumerate(aps) if ap['n'].rstrip('.') == num), None)
    if i is None:
        raise SystemExit(f'article {n}: no trobo l\'apartat {num}')
    j = next((k for k in range(i + 1, len(aps)) if re.match(r'^\d', aps[k]['n'])), len(aps))
    nous = apartats(linies)
    a['apartats'] = aps[:i] + nous + aps[j:]
    a['text'] = text_de(a['apartats'])
    registra(n, mod, data, 'modificat', abans, nota or f'apartat {num}')


def afegeix_nota(n, mod, data, nota):
    a = per_n[n]
    a.setdefault('notes', []).append({'per': mod, 'data': data, 'nota': nota})


def pdf_text(f):
    return [l for p in pymupdf.open(os.path.join(D, f)) for l in p.get_text().split('\n')]


def entre(text, ini, fi):
    i = text.index(ini)
    j = text.index(fi, i + len(ini)) if fi else len(text)
    return text[i:j]


# ---------------------------------------------------------------- III modificació (decret del 19-8-2019)
M3, D3 = 'M03', '2019-08-19'
m3 = open(os.path.join(D, 'm3.txt'), encoding='utf-8').read()
afegeix_nota(18, M3, D3, "S'afegeix el croquis 10 bis del sistema d'ordenació per alineacions de carrer, per a determinar l'ARM (annex 2 de la III modificació).")
t = entre(m3, '2. Les plataformes d’anivellació', 'Article 5')
substitueix_apartat(24, 2, M3, D3, ' '.join(t.split('\n')).replace('2. Les plataformes', 'Les plataformes', 1))
t = entre(m3, '- La superfície útil mínima', 'Article 11').split('\n')
substitueix(175, M3, D3, t)
for n, f in ((119, 'm3a8.pdf'), (121, 'm3a9.pdf'), (127, 'm3a10.pdf')):
    ls = pdf_text(f)
    ls = [l for l in ls if not re.match(r'^\s*(Annex|ANNEX)\s*\d+', l)]
    k = next(i for i, l in enumerate(ls) if l.strip().startswith('Article'))
    substitueix(n, M3, D3, ls[k + 1:], nota='text sencer (annex de la III modificació)')

# ---------------------------------------------------------------- VIII modificació (decret del 20-3-2023)
M8, D8 = 'M08', '2023-03-20'
m8 = open(os.path.join(D, 'm8.txt'), encoding='utf-8').read()
t = entre(m8, 'Article 118. Zona d’edificació en illa tancada', 'Modificació segona').split('\n')[1:]
substitueix(118, M8, D8, t, nota='punts 4, 6, 7, 8.1, 8.3 i altres (el decret en dona el text sencer)')
substitueix_apartat(25, 1, M8, D8, 'Són part integrant de l’edifici o elements constructius coberts habitables o ocupables que sobresurten dels plans de façana de l’edificació.')
substitueix_apartat(25, 5, M8, D8, 'La superfície dels cossos sortints tancats computarà a efectes de coeficient d’edificabilitat i d’ocupació màxima. Els cossos semitancats i oberts hauran de complir les separacions als límits de la parcel·la i d’ocupació màxima, però no computaran a efectes d’edificabilitat quan es tracti d’edificacions unifamiliars aïllades.')
substitueix_apartat(19, 3, M8, D8, 'S’exclou del compliment del punt anterior aquelles claus que específicament tenen una altura màxima superior a 7 plantes i en els casos d’edificis d’us exclusiu d’aparcaments i amb un màxim d’un habitatge.')
# la «modificació quarta» del decret: només el punt 4.3 dels articles 121 i 129
t = entre(m8, 'Article 121: Zona d’edificació per definició volumètrica', 'Article 3  Article 129').split('\n')[1:]
substitueix_bloc(121, '4.3', M8, D8, t, nota='apartat 4.3 (paràmetres referits a la parcel·la de la zona 3a)')
t = entre(m8, 'Article 129: Zona d’edificació amb volumetria específica', 'Modificació cinquena').split('\n')[1:]
substitueix_bloc(129, '4.3', M8, D8, t, nota='apartat 4.3 (paràmetres referits a la parcel·la de la zona 5c)')

# ---------------------------------------------------------------- modificacions en tràmit (només acord provisional)
TRAMIT = {172: ('M04', 'IV modificació (acord provisional del 19-8-2019): amplada dels camins.'),
          117: ('M05', 'V modificació (acord provisional del 19-8-2019): fondària edificable (4.2) i alçada reguladora (4.1).'),
          118: ('M05', 'V modificació (acord provisional del 19-8-2019): apartats 8.1 i 8.4 (després substituïts per la VIII).'),
          174: ('M05', 'V modificació (acord provisional del 19-8-2019): contenidors soterrats al Clot d\'Emprivat.'),
          19: ('M05', 'V modificació (acord provisional del 19-8-2019): alçades dels edificis de 7 plantes (apartat 2).'),
          119: ('M05', 'V modificació (acord provisional del 19-8-2019): alçada reguladora (4.1).'),
          127: ('M05', 'V modificació (acord provisional del 19-8-2019): alçada màxima (4.3).'),
          124: ('M06', 'VI modificació (acord provisional): parcel·la mínima, densitat i superfície màxima edificable.')}
for n, (m, nota) in TRAMIT.items():
    per_n[n].setdefault('en_tramit', []).append({'per': m, 'nota': nota + ' No aplicada: falta l\'aprovació definitiva.'})

json.dump(A, open('norma/escaldes/articles.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
mod = [a['n'] for a in A if a.get('historial')]
print(f'{len(A)} articles; modificats: {mod}; amb notes: {[a["n"] for a in A if a.get("notes")]}; en tràmit: {sorted(TRAMIT)}')
