// Canillo: correcció de posició mesurada a mà sobre l'ortofoto d'Esri (la que fa servir el visor).
//
// La georeferència dels plànols (data/canillo/georef.json) encaixa amb la cartografia del Govern,
// però l'ortofoto d'Esri en té uns metres de desfasament que canvien d'una zona a l'altra. A
// /admin/canillo/encaix s'arrosseguen unes quantes UA fins que quadren amb l'ortofoto, i els
// desplaçaments es desen a data/canillo/encaix.json: { "ID": { x, y, dx, dy, s, r, data } }, amb x, y
// el centre de la UA i dx, dy el desplaçament, tot en metres Web Mercator (no metres a terra:
// a Andorra, 1 m real són 1,36 m de Web Mercator; l'eina ja mostra metres reals).
//
// Aquí es fa el camp de correcció. Cada mesura pot dur també escala (s) i gir (r, en graus) al voltant
// del centre de la UA: es converteix en punts de control (el centre i quatre punts a D metres) amb la
// posició original i la corregida. Amb tres mesures o més s'ajusta una semblança per a tota la
// parròquia (desplaçament, escala i gir: és el que es pot extrapolar sense inventar), i el que queda
// a cada punt de control es reparteix per proximitat: a cada punt, la mitjana dels residus ponderada
// per la distància (gaussiana de L metres), amb un pes W0 cap a zero perquè lluny de les mesures
// només quedi la semblança.
import { existsSync, readFileSync } from 'node:fs';

const R = 6378137, L = 1200, W0 = 0.05, D = 150;
const aMerc = (lon, lat) => [R * lon * Math.PI / 180, R * Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360))];
const aGeo = (x, y) => [x / R * 180 / Math.PI, (2 * Math.atan(Math.exp(y / R)) - Math.PI / 2) * 180 / Math.PI];

// semblança per mínims quadrats: q ≈ [a -b; b a]·p + t
function semblanca(P, Q) {
  const n = P.length, mp = [0, 0], mq = [0, 0];
  for (let i = 0; i < n; i++) { mp[0] += P[i][0] / n; mp[1] += P[i][1] / n; mq[0] += Q[i][0] / n; mq[1] += Q[i][1] / n; }
  let sxx = 0, sab = 0, sba = 0;
  for (let i = 0; i < n; i++) {
    const px = P[i][0] - mp[0], py = P[i][1] - mp[1], qx = Q[i][0] - mq[0], qy = Q[i][1] - mq[1];
    sxx += px * px + py * py; sab += px * qx + py * qy; sba += px * qy - py * qx;
  }
  const a = sab / sxx, b = sba / sxx;
  return { a, b, t: [mq[0] - (a * mp[0] - b * mp[1]), mq[1] - (b * mp[0] + a * mp[1])] };
}

export function campDeCorreccio(fitxer) {
  const m = existsSync(fitxer) ? Object.values(JSON.parse(readFileSync(fitxer, 'utf8'))).filter(v => v && isFinite(v.dx) && isFinite(v.dy)) : [];
  if (!m.length) return null;
  const P = [], Q = [];
  for (const v of m) {
    const s = v.s || 1, r = (v.r || 0) * Math.PI / 180, cs = s * Math.cos(r), sn = s * Math.sin(r);
    for (const [ox, oy] of [[0, 0], [D, 0], [-D, 0], [0, D], [0, -D]]) {
      P.push([v.x + ox, v.y + oy]); Q.push([v.x + v.dx + cs * ox - sn * oy, v.y + v.dy + sn * ox + cs * oy]);
    }
  }
  const S = m.length >= 3 ? semblanca(P, Q) : { a: 1, b: 0, t: [0, 0] };
  const glob = (x, y) => [S.a * x - S.b * y + S.t[0], S.b * x + S.a * y + S.t[1]];
  const res = P.map((p, i) => { const g = glob(p[0], p[1]); return [p[0], p[1], Q[i][0] - g[0], Q[i][1] - g[1]]; });
  const desp = (x, y) => {
    let sw = W0, sx = 0, sy = 0;
    for (const [px, py, rx, ry] of res) { const w = Math.exp(-((x - px) ** 2 + (y - py) ** 2) / (L * L)); sw += w; sx += w * rx; sy += w * ry; }
    const g = glob(x, y);
    return [g[0] - x + sx / sw, g[1] - y + sy / sw];
  };
  const mitjana = [m.reduce((s, v) => s + v.dx, 0) / m.length, m.reduce((s, v) => s + v.dy, 0) / m.length];
  return { n: m.length, mitjana, escala: Math.hypot(S.a, S.b), gir: Math.atan2(S.b, S.a) * 180 / Math.PI, desp };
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
