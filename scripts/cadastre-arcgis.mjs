// Còpia del cadastre d'Andorra la Vella a data/andorra-la-vella/cadastre/.
//
// El visor del Comú (https://sit.andorralavella.ad/cadastre/) és un ArcGIS amb un servei d'objectes
// obert (Gestio_Cadastral_RO). El servei no deixa demanar «tots els elements» d'una vegada, però sí
// la llista d'identificadors i després els elements per lots: és el que fa aquest guió. Desa una
// còpia neta (només els camps útils) amb la mateixa forma que les capes d'Encamp, d'Ordino i de
// la Massana (cadastre-comu.mjs), i diu què ha canviat respecte de la còpia anterior.
//
//     node scripts/cadastre-arcgis.mjs            # descarrega i diu què ha canviat
//     node scripts/cadastre-arcgis.mjs --prova    # ho diu però no escriu res
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ARREL = join(dirname(fileURLToPath(import.meta.url)), '..');
const DIR = join(ARREL, 'data', 'andorra-la-vella', 'cadastre');
const SERVEI = 'https://sit.andorralavella.ad/server/rest/services/GESTIO_CADASTRAL/Gestio_Cadastral_RO/FeatureServer';
const FONT = "Comú d'Andorra la Vella, cadastre (sit.andorralavella.ad)";
const PROVA = process.argv.includes('--prova');
const LOT = 200;

const net = v => (v == null ? '' : String(v).trim());
const m2 = v => (v == null || v === '' ? '' : `${Number(v).toLocaleString('ca', { maximumFractionDigits: 2 })} m²`);
const CAPES = [
  { id: 'parcelles', capa: 0, clau: p => p.REF_CADASTRAL_TEXT || p.OBJECTID,
    demana: 'OBJECTID,REF_CADASTRAL_TEXT,SUPERFICIE_PARCELA,SUPERFICIE_GRAFICA,TIPUS,DATA_BAIXA',
    camps: p => ({ codi: net(p.REF_CADASTRAL_TEXT), 'referència cadastral': net(p.REF_CADASTRAL_TEXT),
                   superfície: p.SUPERFICIE_PARCELA > 0 ? m2(p.SUPERFICIE_PARCELA)
                     : (p.SUPERFICIE_GRAFICA > 0 ? m2(p.SUPERFICIE_GRAFICA) + ' (mesurada al plànol)' : ''),
                   tipus: { P: 'parcel·la', V: 'vial', O: 'antiga' }[p.TIPUS] || net(p.TIPUS) }),
    // OBSERVACIONS no es copia: sovint hi ha noms de propietaris
    fora: p => p.TIPUS === 'O' },
  { id: 'edificis', capa: 3, clau: p => p.CODI_EDIFICI || p.OBJECTID,
    demana: 'OBJECTID,CODI_EDIFICI,NOM_EDIFICI,REF_CADASTRAL,NUM_HABITATGES,DATA_BAIXA',
    camps: p => ({ nom: net(p.NOM_EDIFICI), codi: net(p.CODI_EDIFICI), 'referència cadastral': net(p.REF_CADASTRAL),
                   habitatges: p.NUM_HABITATGES ? String(p.NUM_HABITATGES) : '' }) },
];

const arrod = c => Array.isArray(c[0]) ? c.map(arrod) : [Math.round(c[0] * 1e6) / 1e6, Math.round(c[1] * 1e6) / 1e6];
const hash = o => createHash('sha1').update(JSON.stringify(o)).digest('hex').slice(0, 12);
const espera = ms => new Promise(r => setTimeout(r, ms));
async function json(url) {
  for (let i = 0; ; i++) {
    try { const r = await fetch(url); if (r.ok) { const j = await r.json(); if (!j.error) return j; throw new Error(JSON.stringify(j.error)); } throw new Error(r.status); }
    catch (e) { if (i === 3) throw e; await espera(2000 * (i + 1)); }
  }
}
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

await mkdir(DIR, { recursive: true });
let estat = {};
try { estat = JSON.parse(await readFile(join(DIR, 'estat.json'), 'utf8')); } catch { /* primera còpia */ }
const informe = [`# Cadastre d'Andorra la Vella: canvis (${new Date().toISOString().slice(0, 10)})`, ''];
const nouEstat = {};
for (const c of CAPES) {
  const ids = (await json(`${SERVEI}/${c.capa}/query?where=1%3D1&returnIdsOnly=true&f=json`)).objectIds.sort((a, b) => a - b);
  const brut = [];
  for (let i = 0; i < ids.length; i += LOT) {
    const g = await json(`${SERVEI}/${c.capa}/query?objectIds=${ids.slice(i, i + LOT).join(',')}` +
      `&outFields=${c.demana}&outSR=4326&f=geojson`);
    brut.push(...(g.features || []));
    await espera(400);                                    // al ritme d'una persona, no més
  }
  const valida = g => JSON.stringify(g.coordinates || null).indexOf('null') < 0;
  const feats = brut.filter(f => f.geometry && valida(f.geometry) && !f.properties.DATA_BAIXA && !(c.fora && c.fora(f.properties))).map(f => ({
    type: 'Feature', properties: Object.fromEntries(Object.entries(c.camps(f.properties)).filter(([, v]) => v)),
    geometry: { type: f.geometry.type, coordinates: arrod(f.geometry.coordinates) }, _k: String(c.clau(f.properties)) }));
  const ara = Object.fromEntries(feats.map(f => [f._k, hash([f.properties, f.geometry])]));
  const abans = (estat[c.id] || {}).elements || {};
  const nous = Object.keys(ara).filter(k => !(k in abans));
  const trets = Object.keys(abans).filter(k => !(k in ara));
  const canviats = Object.keys(ara).filter(k => k in abans && abans[k] !== ara[k]);
  const res = !estat[c.id] ? 'primera còpia' : (nous.length || trets.length || canviats.length
    ? `${nous.length} nous · ${trets.length} trets · ${canviats.length} modificats` : 'sense canvis');
  console.log(`  ${c.id}: ${feats.length} elements (${brut.length - feats.length} de baixa o antics, fora) · ${res}`);
  informe.push(`- **${c.id}** (${feats.length} elements): ${res}`);
  nouEstat[c.id] = { servei: `${SERVEI}/${c.capa}`, elements: ara, data: new Date().toISOString() };
  const fc = { type: 'FeatureCollection', name: c.id, font: FONT, features: feats.map(({ _k, ...f }) => f) };
  if (!PROVA) await writeFile(join(DIR, `${c.id}.geojson`), JSON.stringify(fc));
  if (c.id === 'parcelles' && !PROVA) {
    const codis = { type: 'FeatureCollection', name: 'codis', font: FONT, features: feats
      .filter(f => f.properties.codi).map(f => ({ type: 'Feature', properties: { nom: f.properties.codi },
        geometry: { type: 'Point', coordinates: arrod(centre(f.geometry)) } })) };
    await writeFile(join(DIR, 'codis.geojson'), JSON.stringify(codis));
  }
}
if (!PROVA) {
  await writeFile(join(DIR, 'estat.json'), JSON.stringify(nouEstat, null, 1));
  await mkdir(join(ARREL, 'sortida'), { recursive: true });
  await writeFile(join(ARREL, 'sortida', 'cadastre-canvis-andorra-la-vella.md'), informe.join('\n') + '\n');
}
