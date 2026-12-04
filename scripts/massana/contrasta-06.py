# -*- coding: utf-8 -*-
"""La Massana: contrasta les fitxes (OCR, norma/massana/fitxes.json) amb l'Estudi d'edificabilitat global (document 06,
text de veritat, norma/massana/edificabilitat.json, de scripts/massana/edificabilitat.py) i corregeix el que es pot
corregir amb seguretat. Es pot tornar a passar: parteix sempre del valor llegit per OCR (camp «ocr_abans»).

  1. Codis mal llegits: AE-069Bb → AE-069b, AE-1/1 → AE-171, AE-17/2 → AE-172, AE-17/3 → AE-173 (al 06 no porten barra).
  2. Desglossament de sistemes i zones: si a la fitxa no suma el seu total, el total coincideix amb el del 06 i el 06
     quadra, es pren el desglossament del 06 (és un error d'OCR de la fitxa). El valor anterior queda a «ocr_abans».
  3. Si la fitxa i el 06 no coincideixen i no es pot saber quin té raó, es marca «discrepancia_06» (es diu a la web).
  4. «quadra» és cert només si: suma dels sistemes = total de sistemes; suma de les zones = total de zones; i
     total de sistemes + total de zones (+ cessió) = superfície.
  5. Restes d'OCR als textos: «rea d'…» → «Àrea d'…»; l'etiqueta «BIC /EPA» enganxada al principi del camp.

    python3 scripts/massana/contrasta-06.py
"""
import json, os, re

D = os.path.join(os.path.dirname(__file__), '..', '..', 'norma', 'massana')
fitxes = json.load(open(os.path.join(D, 'fitxes.json'), encoding='utf-8'))
e06 = json.load(open(os.path.join(D, 'edificabilitat.json'), encoding='utf-8'))

CODIS = {'AE-069Bb': 'AE-069b', 'AE-1/1': 'AE-171', 'AE-17/2': 'AE-172', 'AE-17/3': 'AE-173'}
SIS = {'vial': 'Comunicacions', 'CA': 'Comunicacions', 'CT': 'Comunicacions', 'CP': 'Comunicacions',
       'PJ': 'Espais lliures', 'PC': 'Espais lliures', 'E': 'Equipaments comunitaris', 'S': 'Serveis tècnics',
       'A': "Protecció d'aigües"}
ZON = {'ZC': 'Casc antic', 'ZU': 'Urbana', 'ZE': 'Eixample urbà', 'ZI': 'Intermitja', 'ZT': 'Telecabina'}
zona = lambda z: ZON.get(z) or ('Residencial' if z.startswith('ZR') else 'Serveis' if z.startswith('ZS') else z)
m2 = lambda v: '—' if v is None else f'{v:,.0f}'.replace(',', '.')
eq = lambda a, b, t=1: a is not None and b is not None and abs(a - b) <= t


def agrega(r):
    s, z = {}, {}
    for k, v in r['sistemes'].items(): s[SIS[k]] = s.get(SIS[k], 0) + v
    for k, v in r['zones'].items():
        if k == 'Vp': s['Verd privat'] = s.get('Verd privat', 0) + v
        else: z[zona(k)] = z.get(zona(k), 0) + v
    return s, z


def quadra(f):
    s, z = f.get('sistemes_m2') or {}, f.get('zones_m2') or {}
    ts, tz, sup = f.get('total_sistemes_m2'), f.get('total_zones_m2'), f.get('superficie_m2')
    if ts is None or tz is None or sup is None: return None
    ces, vp = s.get('Cessió') or 0, s.get('Verd privat') or 0
    sis = sum(v for k, v in s.items() if k not in ('Cessió', 'Verd privat'))
    zon = sum(z.values())
    # el verd privat, unes fitxes el compten amb els sistemes i d'altres (i el 06) amb les zones
    reparteix = (eq(sis + vp, ts) and eq(zon, tz)) or (eq(sis, ts) and eq(zon + vp, tz)) or (eq(sis + vp + ces, ts) and eq(zon, tz))
    return reparteix and (eq(ts + tz, sup, 2) or eq(ts + tz + ces, sup, 2))


corregides, dubtes = [], []
for f in fitxes:
    # partim sempre del que deia l'OCR
    for k, v in (f.pop('ocr_abans', None) or {}).items(): f[k] = v
    f.pop('discrepancia_06', None); f.pop('font_desglossament', None)
    if f['nom'] in CODIS:
        f.setdefault('nom_ocr', f['nom']); f['nom'] = CODIS[f['nom']]
        f['id'] = re.sub(r'[^A-Za-z0-9]+', '_', f['nom']).strip('_')
    for camp in ('consideracions_mediambientals', 'proximitat_bic_epa', 'urbanitzacio'):
        if isinstance(f.get(camp), str):
            t = re.sub(r"(^|[\s/])rea d", r"\1Àrea d", f[camp])
            t = re.sub(r'^BIC\s*/\s*EPA\s+', '', t)
            f[camp] = t
    r = e06.get(f['nom'])
    if not r: continue
    q_fitxa = quadra(f)
    r_ok = r.get('total') is not None and eq(sum(r['zones'].values()) + sum(r['sistemes'].values()) + (r.get('cessio') or 0), r['total'], 2)
    if f.get('sistemes_m2') or f.get('zones_m2') or f.get('total_sistemes_m2') is not None:
        s06, z06 = agrega(r)
        if r.get('cessio'): s06['Cessió'] = r['cessio']
        igual = all(eq((f.get('sistemes_m2') or {}).get(k, 0), s06.get(k, 0)) for k in set(s06) | set(f.get('sistemes_m2') or {})) and \
                all(eq((f.get('zones_m2') or {}).get(k, 0), z06.get(k, 0)) for k in set(z06) | set(f.get('zones_m2') or {}))
        if igual: pass
        elif not q_fitxa and r_ok and eq(f.get('superficie_m2'), r['total'], 2):
            f['ocr_abans'] = {k: f.get(k) for k in ('sistemes_m2', 'zones_m2', 'total_sistemes_m2', 'total_zones_m2', 'superficie_m2')}
            f['sistemes_m2'], f['zones_m2'] = s06, z06
            f['total_sistemes_m2'] = sum(v for k, v in s06.items() if k != 'Cessió')
            f['total_zones_m2'] = sum(z06.values())
            f['superficie_m2'] = r['total']
            f['font_desglossament'] = 'document 06 (la fitxa llegida per OCR no sumava)'
            corregides.append(f['nom'])
        else:
            f['discrepancia_06'] = ("La fitxa no indica la superfície total, i el repartiment entre zones i sistemes no coincideix amb el de l'estudi d'edificabilitat (document 06)"
                                    if f.get('superficie_m2') is None else
                                    f"La superfície de la fitxa ({m2(f.get('superficie_m2'))} m²) i la de l'estudi d'edificabilitat "
                                    f"(document 06: {m2(r.get('total'))} m²) no coincideixen" if not eq(f.get('superficie_m2'), r.get('total'), 2)
                                    else "El repartiment entre zones i sistemes de la fitxa no coincideix amb el de l'estudi d'edificabilitat (document 06)") + \
                                   ('; el document 06 tampoc no quadra' if not r_ok else '') + '.'
            dubtes.append(f['nom'])
    elif f.get('superficie_m2') and r.get('total') and not eq(f['superficie_m2'], r['total'], 2):
        f['discrepancia_06'] = (f"La superfície de la fitxa ({m2(f['superficie_m2'])} m²) i la de l'estudi d'edificabilitat "
                                f"(document 06: {m2(r['total'])} m²) no coincideixen" + ('; el document 06 tampoc no quadra' if not r_ok else '') + '.')
        dubtes.append(f['nom'])
    q = quadra(f)
    if q is None: f.pop('quadra', None)
    else: f['quadra'] = q

json.dump(fitxes, open(os.path.join(D, 'fitxes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('corregides amb el 06:', len(corregides), corregides)
print('per revisar (discrepància amb el 06):', len(dubtes), dubtes)
print('no quadren:', [f['nom'] for f in fitxes if f.get('quadra') is False])
print('sense correspondència al 06:', [f['nom'] for f in fitxes if f['nom'] not in e06])
