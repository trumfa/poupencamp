// Còpia de les capes del cadastre del Comú d'Encamp a data/cadastre/, per dibuixar-les al plànol.
//
// El visor de cadastre de la web del Comú (https://www.comuencamp.ad/serveis/cadastre/cadastre)
// és un CityMap de Tecnogeo. Cada capa hi té un GeoJSON sencer en un bucket públic, i el visor en
// coneix l'adreça actual quan s'obre. Aquest guió fa el mateix que un navegador: obre el visor,
// n'agafa les adreces, descarrega les capes i en desa una còpia neta (només els camps útils, cap
// dada personal) a data/cadastre/. No hi ha cap connexió permanent: la web publica la còpia.
//
//     node scripts/cadastre-comu.mjs            # Encamp: descarrega i diu què ha canviat
//     node scripts/cadastre-comu.mjs ordino     # una altra parròquia amb visor de Tecnogeo
//     node scripts/cadastre-comu.mjs --prova    # ho diu però no escriu res
//
// Ordino i La Massana tenen el mateix visor i les mateixes capes (AND_CER_PARCELA, AND_CER_EDIFICI):
// es desen a data/<parròquia>/cadastre/. Encamp continua a data/cadastre/.
//
// Cal Playwright amb Chromium (require('playwright')). En acabar, escriu sortida/cadastre-canvis.md
// amb els elements afegits, tret i modificats de cada capa respecte de la còpia anterior.
import { createRequire } from 'node:module';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ARREL = join(dirname(fileURLToPath(import.meta.url)), '..');
// Playwright s'instal·la sovint de manera global: require() el troba on import no arriba
const { chromium } = createRequire(import.meta.url)('playwright');
const PARR = {
  encamp:  { nom: 'Encamp', dir: join(ARREL, 'data', 'cadastre'),
             visor: 'https://citymap.tecnogeows.com/user/100963635741068593274/map/QMt9QSs3aPcfeUPT9dm9uc',
             font: "Comú d'Encamp, cadastre (visor de cadastre de comuencamp.ad)" },
  ordino:  { nom: 'Ordino', dir: join(ARREL, 'data', 'ordino', 'cadastre'),
             visor: 'https://citymap.tecnogeows.com/user/100787719185501516655/map/5ugkge9p2BZdzGnmvKtyGM',
             font: "Comú d'Ordino, cadastre (visor de cadastre del Comú)" },
  massana: { nom: 'La Massana', dir: join(ARREL, 'data', 'massana', 'cadastre'),
             visor: 'https://citymap.tecnogeows.com/user/101541732748033251548/map/HoDWdfW73RaK4Pu8b1HuVS',
             font: "Comú de la Massana, cadastre (visor de cadastre del Comú)" },
};
const P = PARR[process.argv.slice(2).find(a => !a.startsWith('--')) || 'encamp'];
if (!P) throw new Error('Parròquia desconeguda: ' + Object.keys(PARR).join(', '));
const DIR = P.dir, VISOR = P.visor, FONT = P.font;
const PROVA = process.argv.includes('--prova');

// Cada capa: el fitxer del visor, com es diu aquí, i quins camps se'n guarden (en aquest ordre:
// el primer, «nom», és el que la web ensenya en passar-hi per sobre).
const net = v => (v == null ? '' : String(v).trim());
const CAPES = [
  { id: 'parcelles', fitxer: 'AND_CER_PARCELA.geojson', clau: p => p.REFCAD_PARCAD || p.ID,
    camps: p => ({ nom: net(p.DES_PARCAD), codi: net(p.ID_PARCAD), 'referència cadastral': net(p.REFCAD_PARCAD),
                   adreça: net(p.ADRECA_PARCAD), superfície: net(p.SUP_PARCAD) && `${net(p.SUP_PARCAD)} m²`,
                   tipus: net(p.TIPUS_PARCAD) }) },
  { id: 'edificis', fitxer: 'AND_CER_EDIFICI.geojson', clau: p => p.CODI_EDIFICI || p.ID,
    camps: p => ({ nom: net(p.DES_EDIFICI), codi: net(p.CODI_EDIFICI), adreça: net(p.ADRECA_EDIFICI),
                   ús: net(p.US_EDIFICI), estat: net(p.ESTAT_EDIFICI), plantes: net(p.NUMPLANT_EDIFICI),
                   soterrani: net(p.ES_SOTERRANI) }) },
  { id: 'discrepancies', fitxer: 'Discrepancies_comuns.geojson', clau: p => p.ID,
    camps: p => ({ nom: `Discrepància territorial ${net(p.ID)}` }) },
  { id: 'saetde', fitxer: 'Zona2.geojson', clau: p => p.ID,
    camps: p => ({ nom: net(p.ZONA2) || 'Concessió de Saetde' }) },
  { id: 'solana', fitxer: 'Zona1.geojson', clau: p => p.ID,
    camps: p => ({ nom: net(p.ZONA1) || "La Solana d'Andorra" }) },
  { id: 'diposits', fitxer: 'Diposits.geojson', clau: p => p.ID,
    camps: p => ({ nom: net(p.DESCRIPCIO), codi: net(p.CODIGO) }) },
];

// Arrodonir a 1e-6 graus (uns 10 cm) estalvia gairebé la meitat del pes i no es nota al plànol
const arrod = c => Array.isArray(c[0]) ? c.map(arrod) : [Math.round(c[0] * 1e6) / 1e6, Math.round(c[1] * 1e6) / 1e6];
const hash = o => createHash('sha1').update(JSON.stringify(o)).digest('hex').slice(0, 12);

// el punt on es posa l'etiqueta d'una parcel·la: el centre de l'àrea de l'anell exterior
function centre(geo) {
  const an = geo.type === 'Polygon' ? geo.coordinates[0]
    : geo.coordinates.reduce((m, p) => (p[0].length > m.length ? p[0] : m), []);
  let a = 0, x = 0, y = 0;
  for (let i = 0; i < an.length - 1; i++) {
    const [x1, y1] = an[i], [x2, y2] = an[i + 1], k = x1 * y2 - x2 * y1;
    a += k; x += (x1 + x2) * k; y += (y1 + y2) * k;
  }
  return a ? [x / (3 * a), y / (3 * a)] : an[0];
}

// ------------------------------------------------------------------ 1. adreces actuals
console.log(`Obrint el visor de cadastre de ${P.nom}…`);
const nav = await chromium.launch();
const pag = await nav.newPage();
const adreces = {};
pag.on('response', async r => {
  if (!/tile\.json\?key=/.test(r.url())) return;
  try {
    const t = await r.json(); const k = decodeURIComponent(r.url().split('key=')[1].split('&')[0]).replace(/^\//, '');
    if (t.data && t.data[0]) adreces[k] = t.data[0];
  } catch { /* no és JSON: no és una capa vectorial */ }
});
await pag.goto(VISOR, { waitUntil: 'networkidle', timeout: 90000 });
await pag.waitForTimeout(3000);
await nav.close();

// ------------------------------------------------------------------ 2. descàrrega i neteja
await mkdir(DIR, { recursive: true });
let estat = {};
try { estat = JSON.parse(await readFile(join(DIR, 'estat.json'), 'utf8')); } catch { /* primera còpia */ }
const informe = [`# Cadastre de ${P.nom}: canvis (${new Date().toISOString().slice(0, 10)})`, ''];
const nouEstat = {};
let algun = false;
for (const c of CAPES) {
  const url = adreces[c.fitxer];
  if (!url) {
    if (!estat[c.id]) continue;                         // aquesta parròquia no la té
    console.log(`  ${c.id}: el visor ja no la té (${c.fitxer})`); informe.push(`- **${c.id}**: ja no és al visor`); continue; }
  const g = await (await fetch(url)).json();
  await new Promise(r => setTimeout(r, 800));            // al ritme d'una persona, no més
  const feats = (g.features || []).filter(f => f.geometry).map(f => ({
    type: 'Feature', properties: Object.fromEntries(Object.entries(c.camps(f.properties || {})).filter(([, v]) => v)),
    geometry: { type: f.geometry.type, coordinates: arrod(f.geometry.coordinates) }, _k: String(c.clau(f.properties || {})) }));
  const ara = Object.fromEntries(feats.map(f => [f._k, hash([f.properties, f.geometry])]));
  const abans = (estat[c.id] || {}).elements || {};
  const nous = Object.keys(ara).filter(k => !(k in abans));
  const trets = Object.keys(abans).filter(k => !(k in ara));
  const canviats = Object.keys(ara).filter(k => k in abans && abans[k] !== ara[k]);
  const res = !estat[c.id] ? 'primera còpia' : (nous.length || trets.length || canviats.length
    ? `${nous.length} nous · ${trets.length} trets · ${canviats.length} modificats` : 'sense canvis');
  if (!estat[c.id] || nous.length || trets.length || canviats.length) algun = true;
  console.log(`  ${c.id}: ${feats.length} elements · ${res}`);
  informe.push(`- **${c.id}** (${feats.length} elements): ${res}`);
  const mostra = (t, l) => l.length && informe.push(`  - ${t}: ${l.slice(0, 25).join(', ')}${l.length > 25 ? `… (${l.length})` : ''}`);
  mostra('nous', nous); mostra('trets', trets); mostra('modificats', canviats);
  nouEstat[c.id] = { fitxer: c.fitxer, url, elements: ara, data: new Date().toISOString() };
  const fc = { type: 'FeatureCollection', name: c.id, font: FONT,
               features: feats.map(({ _k, ...f }) => f) };
  if (!PROVA) await writeFile(join(DIR, `${c.id}.geojson`), JSON.stringify(fc));
  if (c.id === 'parcelles') {          // els codis cadastrals: un punt per parcel·la, amb el codi com a nom
    const codis = { type: 'FeatureCollection', name: 'codis', font: FONT, features: feats
      .filter(f => f.properties.codi).map(f => ({ type: 'Feature',
        properties: { nom: f.properties.codi, parcel·la: f.properties.nom || '' },
        geometry: { type: 'Point', coordinates: arrod(centre(f.geometry)) } })) };
    if (!PROVA) await writeFile(join(DIR, 'codis.geojson'), JSON.stringify(codis));
  }
}
if (!PROVA) {
  await writeFile(join(DIR, 'estat.json'), JSON.stringify(nouEstat, null, 1));
  await mkdir(join(ARREL, 'sortida'), { recursive: true });
  await writeFile(join(ARREL, 'sortida', `cadastre-canvis${P === PARR.encamp ? '' : '-' + process.argv.slice(2).find(a => !a.startsWith('--'))}.md`), informe.join('\n') + '\n');
}
console.log(algun ? '\nHi ha canvis: mira el resum a sortida/' : '\nCap canvi respecte de la còpia anterior.');
