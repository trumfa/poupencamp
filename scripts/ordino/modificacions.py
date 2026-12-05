# -*- coding: utf-8 -*-
"""Ordino: aplica a norma/ordino/ les modificacions posteriors al text refós de la 1a modificació (vol. I, febrer del 2026).
Model no destructiu (norma/INSTRUCCIONS.md): el text anterior d'un article queda a «historial»; una fitxa eliminada queda
a fitxes.json amb «derogada» i la web no la publica.

  - M01 definitiva (decret del 30-4-2026, BOPA núm. 46 del 13-5-2026): el text de les normes és el mateix que el del
    document de febrer (comprovat article per article). Les UA 14a i 14b s'uneixen en la 14a: la fitxa 14b s'elimina.
  - M02 (decret del 26-11-2026, BOPA núm. 141 del 2-12-2026; text en imatge, transcrit a mà):
      art. 110.7 i 111.7: modificació del terreny natural segons el croquis 5 per a habitatges unifamiliars a ZU1 i ZU2,
      amb 3 m menys d'alçada màxima;
      art. 142.8: s'hi afegeixen ZU1 i ZU2 i un paràgraf sobre la reducció de 3 m;
      art. 148.5: s'hi afegeixen ZU1 i ZU2.
    El croquis 5 (figura de l'annex) també inclou ZU1 i ZU2 al títol.

Es pot tornar a passar: si l'article ja té l'historial de la modificació, no es torna a aplicar.

    python3 scripts/ordino/modificacions.py
"""
import json, os

D = os.path.join(os.path.dirname(__file__), '..', '..', 'norma', 'ordino')
M02 = {'per': 'M02', 'data': '2026-12-02', 'tipus': 'modificat'}

NOU_110 = (" - Es permet la modificació de terreny natural tal com recull el Croquis annex número 5, únicament en cas "
           "d’habitatges unifamiliars, amb el condicionant que l’alçada màxima permesa es vegi reduïda 3 metres respecte a "
           "l’alçada màxima de la clau. En aquest cas, el nombre màxim de plantes serà de 3 (PB+2).")
NOU_111 = (" - Es permet la modificació de terreny natural tal com recull el Croquis annex número 5, únicament en cas "
           "d’habitatges unifamiliars, amb el condicionant que l’alçada màxima permesa es vegi reduïda 3 metres respecte a "
           "l’alçada màxima de la clau. En aquest cas, el nombre màxim de plantes serà de 2 (PB+1) com a caràcter general, "
           "excepte per al supòsit del segon punt, en què el nombre màxim de plantes serà de 2 en un màxim del 66% de "
           "l’ocupació de la planta resultant (PB+1), i de 3 plantes en un màxim del 33% de la mateixa (PB+2).")
NOU_142_8 = ("Excepcionalment a les zones ZU1, ZU2, ZR, ZA, ZP1b, ZP2 i ZP3, per habitatge unifamiliar o bifamiliar per sobre "
             "d’un vial, es podrà prendre l’AM sobre la terrassa, que haurà de situar-se a una alçada màxima de 3m de la "
             "rasant del carrer. El pla de façana de l’edificació haurà de recular-se un mínim de 4m respecte el vial (si dona "
             "front a la CG-3, el mínim serà 6m), tal com recull el croquis annex número 5. En el cas de les zones ZU1 i ZU2, "
             "l’aplicació del croquis annex número 5 suposa la reducció de 3 metres respecte a l’AM de la clau, tal com es "
             "regula als articles 110, punt 3.7, i 111, punt 3.7.")
NOU_148_5 = ("En habitatges unifamiliars per sobre d’un vial (terreny ascendent) es podrà modificar el terreny natural, tal com "
             "recull el croquis annex número 5 (aplicable a ZU1, ZU2, ZR, ZA, ZP1b, ZP2, ZP3).")

arts = json.load(open(os.path.join(D, 'articles.json'), encoding='utf-8'))
A = {a['n']: a for a in arts}


def modifica(n, canvi):
    a = A[n]
    if any(h.get('per') == 'M02' for h in a.get('historial', [])): return False
    abans = json.loads(json.dumps(a['apartats']))
    canvi(a['apartats'])
    a.setdefault('historial', []).append({**M02, 'abans': abans})
    a['text'] = '\n'.join(((x['n'] + ' ') if x['n'] else '') + x['t'] for x in a['apartats'])
    return True


def punt7_b(nou):
    """l'últim guió del punt 7 és al final de l'apartat «b)» que el segueix"""
    def f(aps):
        i = next(k for k, x in enumerate(aps) if x['n'] == '7.')
        j = next(k for k in range(i + 1, len(aps)) if aps[k]['n'] == 'b)')
        aps[j]['t'] = aps[j]['t'].rstrip() + nou
    return f


def substitueix(num, nou):
    def f(aps):
        k = next(k for k, x in enumerate(aps) if x['n'] == num)
        aps[k]['t'] = nou
    return f


fets = [n for n, c in ((110, punt7_b(NOU_110)), (111, punt7_b(NOU_111)), (142, substitueix('8.', NOU_142_8)),
                       (148, substitueix('5.', NOU_148_5))) if modifica(n, c)]
json.dump(arts, open(os.path.join(D, 'articles.json'), 'w', encoding='utf-8'), ensure_ascii=False)

fitxes = json.load(open(os.path.join(D, 'fitxes.json'), encoding='utf-8'))
for f in fitxes:
    if f['nom'] == 'SUBLE 14b' and not f.get('derogada'):
        f['derogada'] = {'per': 'M01', 'data': '2026-05-13',
                         'nota': "La 1a modificació (BOPA núm. 46 del 13-5-2026) uneix les UA 14a i 14b en una sola unitat, la 14a: la fitxa de la 14b s'elimina."}
json.dump(fitxes, open(os.path.join(D, 'fitxes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('articles modificats per la M02:', fets, '· fitxes derogades:', [f['nom'] for f in fitxes if f.get('derogada')])
