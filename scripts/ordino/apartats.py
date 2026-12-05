# -*- coding: utf-8 -*-
"""Ordino: correccions dels apartats de norma/ordino/articles.json que l'extracció (scripts/ordino/normes.py) partia malament.

  - Una xifra amb punt de milers a començament de línia («2.000m²», «1.228,66 m²s») es llegia com l'apartat «2.» o «1.»
    (articles 118, 120, 121 i les taules dels articles 123–125): el tros torna a l'apartat anterior.
  - A l'article 1 l'apartat «c) Plànols» quedava enganxat al final de la línia del b) («… Fitxes Unitats d'Actuació c) Plànols:»).

El text de l'article («text») ja era bo, llevat de l'article 1. Es pot tornar a passar.

    python3 scripts/ordino/apartats.py
"""
import json, os, re

P = os.path.join(os.path.dirname(__file__), '..', '..', 'norma', 'ordino', 'articles.json')
arts = json.load(open(P, encoding='utf-8'))
n_milers = 0
for a in arts:
    aps = []
    for x in a['apartats']:
        if aps and re.match(r'^\d\.$', x['n']) and re.match(r'^\d{3}(?!\d)', x['t']):
            aps[-1]['t'] = (aps[-1]['t'] + ' ' + x['n'] + x['t']).strip(); n_milers += 1
        else:
            aps.append(x)
    a['apartats'] = aps
    if a['n'] == 1:
        for k, x in enumerate(a['apartats']):
            m = re.match(r'^(.*?)\s+c\)\s+(Plànols:.*)$', x['t'])
            if x['n'] == 'b)' and m:
                x['t'] = m.group(1)
                a['apartats'].insert(k + 1, {'n': 'c)', 't': m.group(2)})
                break
        a['text'] = re.sub(r'(d[’\']Actuació) c\) Plànols:', r'\1\nc) Plànols:', a['text'])
json.dump(arts, open(P, 'w', encoding='utf-8'), ensure_ascii=False)
print(n_milers, 'xifres de milers retornades al seu apartat · art. 1:', [x['n'] for x in arts[0]['apartats']])
