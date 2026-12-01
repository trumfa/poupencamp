// Canillo: correcció de posició mesurada a mà sobre l'ortofoto d'Esri (la que fa servir el visor).
//
// La georeferència dels plànols (data/canillo/georef.json) encaixa amb la cartografia del Govern,
// però l'ortofoto d'Esri en té uns metres de desfasament que canvien d'una zona a l'altra. A
// /admin/canillo/encaix s'arrosseguen unes quantes UA fins que quadren amb l'ortofoto, i els
// desplaçaments es desen a data/canillo/encaix.json: { "ID": { x, y, dx, dy, data } }, amb x, y
// el centre de la UA i dx, dy el desplaçament, tot en metres Web Mercator (no metres a terra:
// a Andorra, 1 m real són 1,36 m de Web Mercator; l'eina ja mostra metres reals).
//
// Aquí es fa el camp de correcció: a cada punt, la mitjana dels desplaçaments mesurats ponderada
// per la distància (gaussiana de L metres), més un pes petit per a la mitjana de tots, perquè lluny
// de les mesures la correcció tendeixi a la mitjana i no s'inventi res.
import { existsSync, readFileSync } from 'node:fs';

const R = 6378137, L = 1200, W0 = 0.05;
const aMerc = (lon, lat) => [R * lon * Math.PI / 180, R * Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360))];
const aGeo = (x, y) => [x / R * 180 / Math.PI, (2 * Math.atan(Math.exp(y / R)) - Math.PI / 2) * 180 / Math.PI];

export function campDeCorreccio(fitxer) {
  const m = existsSync(fitxer) ? Object.values(JSON.parse(readFileSync(fitxer, 'utf8'))).filter(v => v && isFinite(v.dx) && isFinite(v.dy)) : [];
  if (!m.length) return null;
  const mx = m.reduce((s, v) => s + v.dx, 0) / m.length, my = m.reduce((s, v) => s + v.dy, 0) / m.length;
  const desp = (x, y) => {
    let sw = W0, sx = W0 * mx, sy = W0 * my;
    for (const v of m) { const w = Math.exp(-((x - v.x) ** 2 + (y - v.y) ** 2) / (L * L)); sw += w; sx += w * v.dx; sy += w * v.dy; }
    return [sx / sw, sy / sw];
  };
  return { n: m.length, mitjana: [mx, my], desp };
}

// mou totes les coordenades (lon, lat) d'un GeoJSON segons el camp
export function corregeixGeoJSON(g, camp) {
  if (!camp) return g;
  const mou = c => {
    if (typeof c[0] === 'number') {
      const [x, y] = aMerc(c[0], c[1]), [dx, dy] = camp.desp(x, y), [lon, lat] = aGeo(x + dx, y + dy);
      c[0] = +lon.toFixed(7); c[1] = +lat.toFixed(7);
    } else c.forEach(mou);
  };
  for (const f of g.features) if (f.geometry) mou(f.geometry.coordinates);
  return g;
}
