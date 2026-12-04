# -*- coding: utf-8 -*-
"""Llegir i desar les taules d'Encamp (norma/encamp/taules/ i web/) amb el mateix format que full-a-json.mjs:
{"columnes": [...], "files": [...]}, una fila per línia i sense els camps buits.

    from taules import llegeix, desa
    t = llegeix('apartats'); t['files'].append({...}); desa('apartats', t)
"""
import json, os

D = os.path.join(os.path.dirname(__file__), '..', '..', 'norma', 'encamp')
BD = {'documents', 'fitxes', 'unitats', 'articles', 'apartats', 'claus', 'claus_parametres', 'proteccions', 'plans_parcials', 'preus_repercussio'}


def cami(nom):
    return os.path.join(D, 'taules' if nom in BD else 'web', f'{nom}.json')


def llegeix(nom):
    return json.load(open(cami(nom), encoding='utf-8'))


def desa(nom, t):
    for f in t['files']:
        for k in f:
            if k not in t['columnes']:
                t['columnes'].append(k)
    files = [{k: v for k, v in f.items() if v not in ('', None)} for f in t['files']]
    cos = '{\n "columnes": ' + json.dumps(t['columnes'], ensure_ascii=False, separators=(',', ':')) + ',\n "files": [\n' + \
          ',\n'.join('  ' + json.dumps(f, ensure_ascii=False, separators=(',', ':')) for f in files) + '\n ]\n}\n'
    open(cami(nom), 'w', encoding='utf-8').write(cos)
