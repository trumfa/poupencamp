// La geometria de les capes del plànol: de GeoJSON en graus a Web Mercator, sense l'origen i amb
// deltes al metre. La fan servir build-data.mjs (Encamp) i parroquies.mjs (les altres parròquies).
const RADI = 6378137;
export const aMercator = (lon, lat) => [
  RADI * lon * Math.PI / 180,
  RADI * Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360)),
];

// Douglas–Peucker en la forma estable: a 2 m no es nota i estalvia molt de pes
export function simplifica(p, tol) {
  if (p.length < 3) return p;
  const d2 = (q, a, b) => {
    const dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy;
    let t = l2 ? ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / l2 : 0;
    t = Math.max(0, Math.min(1, t));
    const ex = a[0] + t * dx - q[0], ey = a[1] + t * dy - q[1];
    return ex * ex + ey * ey;
  };
  const guarda = new Uint8Array(p.length);
  guarda[0] = guarda[p.length - 1] = 1;
  const pila = [[0, p.length - 1]], t2 = tol * tol;
  while (pila.length) {
    const [i, j] = pila.pop();
    let pitjor = -1, k = -1;
    for (let m = i + 1; m < j; m++) {
      const d = d2(p[m], p[i], p[j]);
      if (d > pitjor) { pitjor = d; k = m; }
    }
    if (pitjor > t2 && k > 0) { guarda[k] = 1; pila.push([i, k], [k, j]); }
  }
  return p.filter((_, i) => guarda[i]);
}

export function deltes(p, o) {
  const d = [];
  let x = null, y = null;
  for (const q of p) {
    const X = Math.round(q[0] - o[0]), Y = Math.round(q[1] - o[1]);
    if (x === null) d.push(X, Y);
    else if (X === x && Y === y) continue;        // el mateix punt dues vegades
    else d.push(X - x, Y - y);
    x = X; y = Y;
  }
  return d;
}

export function formesDeGeoJSON(g, o, nomCapa) {
  const crs = ((g.crs || {}).properties || {}).name || '';
  if (crs && !/4326|CRS84/i.test(crs))
    throw new Error(`ve en ${crs}; exporta-la en graus (EPSG:4326)`);
  const etiqueta = pr => String(pr.nom || pr.NOM || pr.name || pr.nom_public
    || pr.etiqueta || pr.descripcio || '').trim();
  const dades = pr => {
    const d = {};
    for (const [k, v] of Object.entries(pr || {})) {
      if (v == null || v === '' || typeof v === 'object') continue;
      if (Object.keys(d).length >= 8) break;
      d[k] = String(v).slice(0, 140);
    }
    return d;
  };
  const trets = g.features || (g.type === 'Feature' ? [g] : []);
  const out = [];
  for (const f of trets) {
    const geo = f.geometry || {}, pr = f.properties || {}, t = geo.type;
    let grups = [];
    if (t === 'Polygon') grups = [['p', geo.coordinates]];
    else if (t === 'MultiPolygon') grups = geo.coordinates.map(x => ['p', x]);
    else if (t === 'LineString') grups = [['l', [geo.coordinates]]];
    else if (t === 'MultiLineString') grups = [['l', geo.coordinates]];
    else if (t === 'Point') grups = [['x', [[geo.coordinates]]]];
    else if (t === 'MultiPoint') grups = geo.coordinates.map(c => ['x', [[c]]]);
    else continue;
    for (const [tipus, anells] of grups) {
      const a = [];
      for (const an of anells) {
        if (!Array.isArray(an) || !an.length) continue;       // anells buits (n'hi ha al d'Andorra la Vella)
        for (const c of an) if (Math.abs(c[0]) > 180 || Math.abs(c[1]) > 90)
          throw new Error('les coordenades no són graus; exporta-la en EPSG:4326');
        let p = an.map(c => aMercator(c[0], c[1]));
        if (tipus !== 'x') p = simplifica(p, 2);
        if (p.length >= (tipus === 'x' ? 1 : 2)) a.push(deltes(p, o));
      }
      if (a.length) out.push({ t: tipus, n: etiqueta(pr), d: dades(pr), a });
    }
  }
  if (!out.length) throw new Error('no s\u2019hi ha trobat cap forma dibuixable');
  return out;
}

