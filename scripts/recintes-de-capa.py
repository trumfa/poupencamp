# -*- coding: utf-8 -*-
"""Dona perímetre a una unitat a partir d'una capa que ja tenim (per exemple, el cadastre del Comú).

Algunes àrees diferenciades del sòl no urbanitzable no són a les capes d'unitats del DWG, però
coincideixen amb una capa del cadastre: la Concessió de Saetde i La Solana d'Andorra, per exemple.
Aquest guió en copia la geometria com a recinte (o recintes) de la unitat:

    python scripts/recintes-de-capa.py data/cadastre/saetde.geojson CONCESSIO_A_SAETDE
    python scripts/recintes-de-capa.py data/cadastre/solana.geojson LA_SOLANA --prova
    python scripts/recintes-de-capa.py data/cadastre/parcelles.geojson CIRCUIT_SOBRE_GEL --codi 20014

Diu la superfície que en surt contra la de la fitxa; amb --prova no escriu res.
Escriu data/recintes.csv, data/geometria.json i data/recintes.geojson, com recintes-de-pdf.py.
"""
import argparse, csv, importlib.util, json, os, sys
from pyproj import Transformer

ARREL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
D = lambda *p: os.path.join(ARREL, 'data', *p)
spec = importlib.util.spec_from_file_location('pn', os.path.join(ARREL, 'scripts', 'planol-nou.py'))
pn = importlib.util.module_from_spec(spec); spec.loader.exec_module(pn)

ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
ap.add_argument('capa', help='GeoJSON en WGS84 (les capes de data/cadastre/)')
ap.add_argument('ua', help="id_ua de la unitat (com a la pestanya «unitats»)")
ap.add_argument('--codi', default=None, help='només l\'element amb aquest codi (per exemple, una parcel·la: 20014)')
ap.add_argument('--sup', type=float, default=None, help='superfície de la fitxa en m², per comparar')
ap.add_argument('--prova', action='store_true', help='no escriguis res a data/')
a = ap.parse_args()

a_cad = Transformer.from_crs(pn.WGS84, pn.CADASTRE, always_xy=True)
a_web = Transformer.from_crs(pn.WGS84, pn.WEB, always_xy=True)
area = lambda p: abs(sum(p[i][0] * p[i + 1][1] - p[i + 1][0] * p[i][1] for i in range(len(p) - 1))) / 2

g = json.load(open(a.capa, encoding='utf-8'))
anells = []                      # els anells exteriors (els forats no es dibuixen com a recinte)
for f in g['features']:
    if a.codi and str(f['properties'].get('codi', '')) != a.codi: continue
    geo = f['geometry']
    polis = [geo['coordinates']] if geo['type'] == 'Polygon' else geo['coordinates'] if geo['type'] == 'MultiPolygon' else []
    for pol in polis: anells.append(pol[0])
if not anells: sys.exit('La capa no té cap polígon.')
s = 0
for an in anells:
    cad = [a_cad.transform(x, y) for x, y in an]
    s += area(cad)
print(f'{a.ua}: {len(anells)} recinte(s), {s:,.0f} m²'.replace(',', '.')
      + (f'  ({(s / a.sup - 1) * 100:+.2f} % contra la fitxa, {a.sup:,.0f} m²)'.replace(',', '.') if a.sup else ''))
if a.prova: sys.exit(0)

recs = list(csv.DictReader(open(D('recintes.csv'), encoding='utf-8-sig')))
cols = list(recs[0].keys())
geo = json.load(open(D('geometria.json'))); ox, oy = geo['o']
gj = json.load(open(D('recintes.geojson'), encoding='utf-8'))
for r in recs:                   # el que la unitat tingués d'abans es retira
    if r['id_ua'] == a.ua and r['estat'] not in ('retirat', 'duplicat'):
        r.update(estat='retirat', canvi='DESAPAREGUT', nota='substituït per la capa ' + os.path.basename(a.capa))
seg = max(int(r['id_recinte'][1:]) for r in recs) + 1
for an in anells:
    cad = [a_cad.transform(x, y) for x, y in an]
    idr = f'R{seg:04d}'; seg += 1
    c = pn.centre(cad)
    recs.append({**{k: '' for k in cols}, 'id_recinte': idr, 'id_ua': a.ua, 'superficie_dwg': round(area(cad), 1),
                 'assignat_per': 'capa', 'estat': 'vigent', 'vist_a': os.path.basename(a.capa),
                 'nota': "geometria de la capa del cadastre del Comú d'Encamp" + (f' (element {a.codi})' if a.codi else ''),
                 'centre_x': round(c[0], 2), 'centre_y': round(c[1], 2), 'canvi': 'NOU'})
    geo['r'][idr] = pn.comprimeix([a_web.transform(x, y) for x, y in an], ox, oy)
    gj['features'].append({'type': 'Feature', 'id': idr, 'properties': {
        'id_recinte': idr, 'capa_dwg': '', 'classificacio': '', 'superficie_dwg': round(area(cad), 1),
        'nom_dwg': '', 'id_ua': a.ua}, 'geometry': {'type': 'Polygon', 'coordinates': [an]}})
with open(D('recintes.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=cols, lineterminator='\n'); w.writeheader(); w.writerows(recs)
json.dump(geo, open(D('geometria.json'), 'w'), separators=(',', ':'))
json.dump(gj, open(D('recintes.geojson'), 'w', encoding='utf-8'), ensure_ascii=False)
print('Escrit a data/: recintes.csv, geometria.json i recintes.geojson.')
