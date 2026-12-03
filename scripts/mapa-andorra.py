"""El plànol d'Andorra de la portada d'urbacad.ad: les set parròquies i els nuclis de població.

Dades obertes de l'IDE del Govern d'Andorra (sig.govern.ad):
  - IDE/Administrative_Units, capa 0: els límits administratius (línies), que aquí es tanquen en
    polígons, un per parròquia;
  - IDE/Limits_administratius_i_poblacions, capa 0: els nuclis de població (punts).
Cada polígon es reconeix pel nucli cap de parròquia que conté.

Surt data/andorra/mapa.json, en metres Web Mercator relatius a O i simplificat a uns 25 m (la portada el
dibuixa a uns 50 m per píxel): { o, parroquies: [{id, nom, anells, etiqueta}], poblacions: [{nom, x, y, cap}] }.
L'SVG el fa scripts/mapa-andorra.mjs en construir la web; això només cal tornar-ho a executar si canvien
els límits.

    python3 scripts/mapa-andorra.py
"""
import json, os, urllib.request, urllib.parse
import shapely
from shapely.geometry import shape, Point
from shapely.ops import polygonize, unary_union, polylabel

IDE = 'https://sig.govern.ad/server/rest/services/IDE/'
O = (170000, 5230000)
PARR = {  # nucli cap de parròquia → (identificador a la web, nom)
    'CANILLO': ('canillo', 'Canillo'), 'ENCAMP': ('encamp', 'Encamp'), 'ORDINO': ('ordino', 'Ordino'),
    'LA MASSANA': ('massana', 'La Massana'), 'ANDORRA LA VELLA': ('andorra-la-vella', 'Andorra la Vella'),
    'SANT JULIÀ DE LÒRIA': ('sant-julia', 'Sant Julià de Lòria'), 'ESCALDES-ENGORDANY': ('escaldes', 'Escaldes-Engordany'),
}

def consulta(servei, capa, **extra):
    q = {'where': '1=1', 'outFields': '*', 'outSR': 3857, 'f': 'geojson', **extra}
    url = f'{IDE}{servei}/MapServer/{capa}/query?' + urllib.parse.urlencode(q)
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)['features']

limits = [shapely.set_precision(shape(f['geometry']), 1) for f in consulta('Administrative_Units', 0)]
poligons = list(polygonize(unary_union(limits)))
pobl = [(f['properties']['Nom_poblac'], shape(f['geometry'])) for f in consulta('Limits_administratius_i_poblacions', 0)]
pobl = [(n, g.geoms[0] if hasattr(g, 'geoms') else g) for n, g in pobl]
assert len(poligons) == 7, f'{len(poligons)} polígons en lloc de 7'

def r(v): return round(v)
parroquies = []
POL = {}
for cap, (id_, nom) in PARR.items():
    pt = next(g for n, g in pobl if n == cap)
    pol = next(p for p in poligons if p.contains(pt))
    POL[nom] = pol
    s = pol.simplify(25)
    et = polylabel(s.buffer(-300) if s.buffer(-300).area > 0 else s, tolerance=50)
    if et.geom_type != 'Point': et = s.representative_point()
    parroquies.append({'id': id_, 'nom': nom,
        'anells': [[[r(x - O[0]), r(y - O[1])] for x, y in s.exterior.coords]] + [[[r(x - O[0]), r(y - O[1])] for x, y in i.coords] for i in s.interiors],
        'etiqueta': [r(et.x - O[0]), r(et.y - O[1])]})

# els nuclis: la llista del Departament d'Estadística (la de la Viquipèdia, «Llista de poblacions d'Andorra»),
# amb les coordenades del nomenclàtor del Govern (IDE/Geografical_names, llocs poblats); si no hi són, de la
# capa de poblacions o del geocodificador del nomenclàtor. [parròquia, nom a mostrar, nom a buscar]
NUCLIS = {
  'Canillo': ["l'Aldosa de Canillo", 'Canillo', 'el Forn', 'Incles', 'Meritxell', 'els Plans', 'Prats', 'Ransol', 'Soldeu', 'el Tarter', 'el Vilar'],
  'Encamp': ['les Bons', 'Encamp', 'el Pas de la Casa', 'el Tremat', 'Vila'],
  'Ordino': ['Ansalonga', 'Arans', 'la Cortinada', 'Llorts', 'Ordino', 'Segudet', 'el Serrat', 'Sornàs'],
  'La Massana': ["l'Aldosa de la Massana", 'Anyós', 'Arinsal', 'Erts', 'Escàs', 'la Massana', 'Pal', 'el Puiol del Piu', 'Sispony', 'Xixerella'],
  'Andorra la Vella': ['Andorra la Vella', 'la Margineda', 'Santa Coloma'],
  'Sant Julià de Lòria': ['Aixirivall', 'Aixovall', 'Auvinyà', 'Bixessarri', 'Certers', 'Fontaneda', 'Juberri', 'Llumeneres', 'Nagol', 'Sant Julià de Lòria'],
  'Escaldes-Engordany': ['Engolasters', 'Engordany', 'Entremesaigües', 'les Escaldes', 'Ràmio', "els Vilars d'Engordany"],
}
CAPS = {'Canillo', 'Encamp', 'Ordino', 'la Massana', 'Andorra la Vella', 'Sant Julià de Lòria', 'les Escaldes'}
ALIES = {'les Escaldes': 'Escaldes', "els Vilars d'Engordany": 'Sant Romà dels Vilars'}   # els Vilars: l'església de Sant Romà
gn = {}
for f in consulta('Geografical_names', 0, where="TYPE IN ('populatedPlace','building')", outFields='NAME1_SPELLING_TEXT,TYPE'):
    n = f['properties']['NAME1_SPELLING_TEXT']
    if f['properties']['TYPE'] == 'populatedPlace' or n not in gn: gn.setdefault(n, []).append(shape(f['geometry']))
capa = {}
for n, g in pobl: capa.setdefault(n.lower(), []).append(g)
def geocodifica(n):
    q = urllib.parse.urlencode({'SingleLine': n, 'outSR': 3857, 'maxLocations': 1, 'f': 'json'})
    with urllib.request.urlopen(f'{IDE}nomenclator2025v2/GeocodeServer/findAddressCandidates?{q}', timeout=60) as r:
        c = json.load(r)['candidates']
    return [Point(c[0]['location']['x'], c[0]['location']['y'])] if c and c[0]['score'] >= 95 else []
poblacions = []
for nomPq, noms in NUCLIS.items():
    pol = POL[nomPq].buffer(150)
    for n in noms:
        cerca = ALIES.get(n, n)
        cands = gn.get(cerca, []) or capa.get(cerca.lower(), []) or capa.get(n.lower(), []) or geocodifica(cerca)
        # si n'hi ha més d'un (els Plans: Canillo i Sant Julià), el que cau dins la parròquia
        dins = [g for g in cands if pol.contains(g)]
        assert dins, f'sense coordenades dins {nomPq}: {n}'
        g = dins[0]
        poblacions.append({'nom': n[0].upper() + n[1:], 'x': r(g.x - O[0]), 'y': r(g.y - O[1]), 'cap': n in CAPS, 'pq': nomPq})
os.makedirs('data/andorra', exist_ok=True)
json.dump({'o': O, 'parroquies': parroquies, 'poblacions': poblacions}, open('data/andorra/mapa.json', 'w'), ensure_ascii=False)
print(f"{len(parroquies)} parròquies, {len(poblacions)} nuclis · {os.path.getsize('data/andorra/mapa.json') // 1024} KB")
