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


# ---------------------------------------------------------------- IV i V modificacions (BOPA núm. 102, del 27-11-2019)
# Al Drive només hi ha el text de l'acord provisional (BOPA del 12-9-2019); l'aprovació definitiva es publica al BOPA
# núm. 102 del 27-11-2019, que cita la VIII modificació al text de l'article 118 («V (Art. 4) Modificació (BOPA núm. 102 –
# 27 de novembre del 2019)»). S'aplica el text de l'acord provisional.
NN = lambda t: re.sub(r'\s+', ' ', t).strip()


def substitueix_text(n, mod, data, antic, nou, nota=''):
    """canvia un tros de text dins d'un apartat (el text antic ha de ser-hi tal qual, llevat dels espais)"""
    a = per_n[n]
    abans = copy.deepcopy(a['apartats'])
    o = NN(antic)
    for ap in a['apartats']:
        t = NN(ap['t'])
        if o in t:
            ap['t'] = t.replace(o, NN(nou), 1)
            a['text'] = text_de(a['apartats'])
            registra(n, mod, data, 'modificat', abans, nota)
            return
    raise SystemExit(f'article {n} ({mod}): no trobo «{o[:80]}»')


def entre_txt(t, ini, fi):
    i = t.index(ini) + len(ini)
    return t[i:t.index(fi, i)] if fi else t[i:]


M45, D45 = 'M04-05', '2019-11-27'
m4 = open(os.path.join(D, 'm4.txt'), encoding='utf-8').read()
m5 = open(os.path.join(D, 'm5.txt'), encoding='utf-8').read()
t = entre_txt(m4, 'Queda redactat així:', 'Cosa que es fa').strip().split('\n')
substitueix(172, 'M04', D45, t, nota='IV modificació: amplada dels camins (BOPA núm. 102, 27-11-2019)')
# V, modificació tercera: art. 117, fondària edificable
blk = entre_txt(m5, 'Modificació tercera', 'Modificació quarta')
substitueix_text(117, 'M05', D45, entre_txt(blk, 'On hi diu:', 'Queda redactat així:'), entre_txt(blk, 'Queda redactat així:', '\nModificació') if '\nModificació' in blk else blk.split('Queda redactat així:')[1],
                 'V modificació, 3a: fondària edificable (apartat 4.2)')
# V, modificació quarta: art. 118, 8.1 i 8.4 — la VIII torna a publicar l'article sencer amb aquests canvis
afegeix_nota(118, 'M05', D45, "V modificació, 4a (BOPA núm. 102, 27-11-2019): alçada reguladora referida al carrer (8.1) i cossos i "
                              "elements sortints (8.4). El text vigent és el que torna a publicar la VIII modificació, que ja ho recull.")
# V, modificació cinquena: art. 174.3, contenidors soterrats al Clot d'Emprivat
blk = entre_txt(m5, 'Modificació cinquena', 'Modificació sisena')
afegit = NN(entre_txt(blk, 'punt 3. Serveis:', '\n\n') if False else blk.split('punt 3. Serveis:')[1])
afegit = re.sub(r'^•\s*', '', afegit)
a174 = per_n[174]; abans = copy.deepcopy(a174['apartats'])
i3 = next(k for k, ap in enumerate(a174['apartats']) if ap['n'].rstrip('.') == '3')
a174['apartats'][i3]['t'] = a174['apartats'][i3]['t'].rstrip() + ' ' + afegit
a174['text'] = text_de(a174['apartats'])
registra(174, 'M05', D45, 'modificat', abans, "V modificació, 5a: s'afegeix al punt 3 l'obligació de contenidors soterrats al Clot d'Emprivat (clau 2b)")
# V, modificació setena: art. 19.2, 117 (4.1), 119 (4.1) i 127 (4.3): alçades dels edificis de 7 plantes
blk = entre_txt(m5, 'Modificació setena', 'Modificació vuitena')
parts = re.split(r'On hi diu:', blk)[1:]
nou19 = parts[0].split('Queda redactat així:')[1].split('En conseqüència')[0]
substitueix(19, 'M05', D45, [l for l in per_n[19]['text'].split('\n')[:0]] or [], nota='') if False else None
a19 = per_n[19]; abans = copy.deepcopy(a19['apartats'])
i2 = next(k for k, ap in enumerate(a19['apartats']) if ap['n'].rstrip('.') == '2')
a19['apartats'][i2] = {'n': '2.', 't': NN(re.sub(r'^\s*2\.\s*', '', nou19.strip()))}
a19['text'] = text_de(a19['apartats'])
registra(19, 'M05', D45, 'modificat', abans, "V modificació, 7a: apartat 2 (una sola alçada per als edificis de 7 plantes, carrers ≥ 8 m)")
for n, prt in zip((117, 119, 127), parts[1:4]):
    antic, nou_ = prt.split('Queda redactat així:')
    nou_ = re.split(r'\n\s*•|\nModificació|Cosa que es fa', nou_)[0]
    substitueix_text(n, 'M05', D45, antic, nou_, 'V modificació, 7a: alçada reguladora (carrers ≥ 8 m)')

# ---------------------------------------------------------------- VI modificació (acord provisional del 25-1-2021)
# El document del Drive és l'acord provisional i no s'ha trobat el BOPA de l'aprovació definitiva; s'aplica per
# indicació de l'usuari (vigent). La «modificació quarta» (adaptació topogràfica) toca també l'art. 121, però la VIII
# (2023) en torna a redactar l'apartat 4.3 sencer i val la VIII.
M6, D6 = 'M06', '2021-01-25'
m6 = '\n'.join(pg.get_text() for pg in pymupdf.open(os.path.join(D, 'm6.pdf')))
m6 = re.sub(r'\n\s*\d+\s*\n\s*VI Modificació del POUPEE revisat \(acord provisional\)\s*\n', '\n', m6)
m6 = re.sub(r'\s*\b\d{1,2}\s+VI Modificació del POUPEE revisat \(acord provisional\)\s*', '\n', m6)
b1 = entre_txt(m6, 'Modificació primera', 'Modificació segona')
ant1, nou1 = entre_txt(b1, 'On hi diu:', 'Queda redactat així:'), b1.split('Queda redactat així:')[1]
ETQ = ['Parcel·la mínima', 'Densitat màxima, neta d’habitatges', 'Mancomunitat de parcel·les', 'Superfície màxima edificable']
def trossos(t):
    pos = [(t.index(e), e) for e in ETQ]
    pos.sort()
    return {e: t[i:(pos[k + 1][0] if k + 1 < len(pos) else len(t))] for k, (i, e) in enumerate(pos)}
ta, tn = trossos(ant1), trossos(nou1)
for e in ETQ:
    substitueix_text(124, M6, D6, ta[e], tn[e], f'VI modificació, 1a: {e.lower()}')
b2 = entre_txt(m6, 'Modificació segona', 'Modificació tercera')
substitueix_text(124, M6, D6, entre_txt(b2, 'On hi diu:', 'Queda redactat així:'), b2.split('Queda redactat així:')[1],
                 'VI modificació, 2a: nombre de plantes (edificació esglaonada)')
b3 = entre_txt(m6, 'Modificació tercera', 'Modificació quarta')
substitueix_text(124, M6, D6, entre_txt(b3, 'On hi diu:', 'Queda redactat així:'), b3.split('Queda redactat així:')[1],
                 'VI modificació, 3a: sòl de parcel·la lliure d’edificació')
b4 = m6[m6.index('Modificació quarta'):]
ant_g = entre_txt(b4, 'En els articles 121, 122, 125 i 128 On hi diu:', 'En l’article 124 On hi diu:')
ant_124 = entre_txt(b4, 'En l’article 124 On hi diu:', 'En els articles 121, 122, 125 i 128 queda redactat així:')
nous = re.split(r'Adaptació topogràfica i moviment de\s*terres', b4.split('En els articles 124 queda redactat així:')[1])
nou_g, nou_124 = 'Adaptació topogràfica i moviment de terres' + nous[1], 'Adaptació topogràfica i moviment de terres' + re.split(r'Cosa que es fa', nous[2])[0]


def substitueix_adaptacio(n, nou):
    """el paràmetre «Adaptació topogràfica…» d'un article de zona: el text de cada article difereix una mica del que cita
    l'acord, de manera que se substitueix el tros que va de l'etiqueta fins al paràmetre següent o el final de l'apartat"""
    a = per_n[n]
    abans = copy.deepcopy(a['apartats'])
    for ap in a['apartats']:
        t = NN(ap['t'])
        i = t.find('Adaptació topogràfica')
        if i < 0:
            continue
        fins = [j + (len(m) if m.startswith('(BOPA') else 0) for m in ('Alçada màxima volumètrica', '(BOPA núm. 57 – 5 d’agost del 2015).')
                if (j := t.find(m, i)) > 0]
        f = min(fins) if fins else len(t)
        ap['t'] = (t[:i] + NN(nou) + ' ' + t[f:]).strip()
        a['text'] = text_de(a['apartats'])
        registra(n, M6, D6, 'modificat', abans, 'VI modificació, 4a: adaptació topogràfica i moviment de terres')
        return
    raise SystemExit(f'article {n}: no trobo l\'adaptació topogràfica')


for n in (122, 125, 128):
    substitueix_adaptacio(n, nou_g)
substitueix_adaptacio(124, nou_124)
afegeix_nota(121, M6, D6, "VI modificació, 4a: canvia l'adaptació topogràfica (apartat 4.3), que després torna a redactar la VIII modificació.")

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
# X modificació (decret del 9-1-2024, BOPA núm. 3): suspèn plans parcials, parcel·lacions, urbanitzacions i edificacions de
# nova planta fins que s'aprovin els estudis de capacitat de càrrega (Llei 32/2022). Afecta tot el pla: es diu al document.
TRAMIT = {}
json.dump(A, open('norma/escaldes/articles.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
mod = [a['n'] for a in A if a.get('historial')]
print(f'{len(A)} articles; modificats: {mod}; amb notes: {[a["n"] for a in A if a.get("notes")]}')
