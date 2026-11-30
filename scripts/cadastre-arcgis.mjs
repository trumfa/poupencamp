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
const LOT = 1000;                 // el servei en dona fins a 20.000 per petició: pocs lots, poques peticions

const net = v => (v == null ? '' : String(v).trim());
const m2 = v => (v == null || v === '' ? '' : `${Number(v).toLocaleString('ca', { maximumFractionDigits: 2 })} m²`);
const CAPES = [
  { id: 'parcelles', capa: 0, clau: p => p.REF_CADASTRAL_TEXT || p.OBJECTID,
    demana: 'OBJECTID,GLOBALID,REF_CADASTRAL_TEXT,SUPERFICIE_PARCELA,SUPERFICIE_GRAFICA,SUPERFICIE_OCUPADA,SUPERFICIE_CONSTRUIDA,TIPUS,DATA_BAIXA',
    camps: (p, X) => ({ codi: net(p.REF_CADASTRAL_TEXT), 'referència cadastral': net(p.REF_CADASTRAL_TEXT),
                   superfície: p.SUPERFICIE_PARCELA > 0 ? m2(p.SUPERFICIE_PARCELA)
                     : (p.SUPERFICIE_GRAFICA > 0 ? m2(p.SUPERFICIE_GRAFICA) + ' (mesurada al plànol)' : ''),
                   'superfície ocupada': p.SUPERFICIE_OCUPADA > 0 ? m2(p.SUPERFICIE_OCUPADA) : '',
                   'superfície construïda': p.SUPERFICIE_CONSTRUIDA > 0 ? m2(p.SUPERFICIE_CONSTRUIDA) : '',
                   tipus: { P: 'parcel·la', V: 'vial', O: 'antiga' }[p.TIPUS] || net(p.TIPUS),
                   ús: (X.usos[p.GLOBALID] || []).join('; '),
                   edificis: (X.edifsDe[p.GLOBALID] || []).map(g => X.edifici[g]).filter(Boolean).sort().join(', ') }),
    // OBSERVACIONS no es copia: sovint hi ha noms de propietaris
    fora: p => p.TIPUS === 'O' },
  { id: 'edificis', capa: 3, clau: p => p.CODI_EDIFICI || p.OBJECTID,
    demana: 'OBJECTID,GLOBALID,CODI_EDIFICI,NOM_EDIFICI,REF_CADASTRAL,NUM_HABITATGES,DATA_BAIXA',
    camps: (p, X) => ({ nom: net(p.NOM_EDIFICI), codi: net(p.CODI_EDIFICI), 'referència cadastral': net(p.REF_CADASTRAL),
                   'parcel·la': (X.parcsDe[p.GLOBALID] || []).map(g => X.parcela[g]).filter(Boolean).sort().join(', '),
                   'unitats cadastrals': X.unitats[p.GLOBALID] || '',
                   // el nombre d'habitatges ja surt a les unitats cadastrals, quan n'hi ha
                   habitatges: p.NUM_HABITATGES && !X.unitats[p.GLOBALID] ? String(p.NUM_HABITATGES) : '' }) },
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

// Les taules que lliguen les capes (totes cabem en una sola petició, i les unitats cadastrals, que
// són 67.000, es compten al servidor per edifici i tipus): el que el visor del Comú ensenya a la finestra.
const TIPUS_UC = { HBTG: ['habitatge', 'habitatges'], HBTGT: ['habitatge turístic', 'habitatges turístics'],
  LOCAL: ['local comercial', 'locals comercials'], CIAL: ['comercial', 'comercials'], COM: ['comercial', 'comercials'],
  OFC: ['oficina', 'oficines'], OFCS: ['oficina', 'oficines'], PKNG: ['aparcament', 'aparcaments'],
  TR: ['traster', 'trasters'], MGT: ['magatzem', 'magatzems'], HTL: ['hotel', 'hotels'], HBHTL: ["habitació d'hotel", "habitacions d'hotel"],
  APHTL: ["habitació d'aparthotel", "habitacions d'aparthotel"], RST: ['restauració', 'restauració'], IND: ['industrial', 'industrials'],
  ALL: ['allotjament', 'allotjaments'], EDU: ['educatiu', 'educatius'], SAN: ['sanitari', 'sanitaris'], ESP: ['esportiu', 'esportius'],
  ADM: ['administració', 'administració'], REL: ['religiós', 'religiosos'], SC: ['sociocultural', 'socioculturals'],
  AGR: ['agrícola o ramader', 'agrícoles o ramaders'], REC: ['recreatiu', 'recreatius'], SRV: ['servei o instal·lació', 'serveis o instal·lacions'] };
const nomUs = t => net(t).replace(/^\d+(\.\d+)*\s*/, '').replace(/^Edifcacions/, 'Edificacions');
async function taula(capa, camps, where = 'DATA_BAIXA IS NULL') {
  const g = await json(`${SERVEI}/${capa}/query?where=${encodeURIComponent(where)}&outFields=${camps}&returnGeometry=false&f=json`);
  await espera(1500);
  return (g.features || []).map(f => f.attributes);
}
const X = { usos: {}, edifsDe: {}, parcsDe: {}, unitats: {}, edifici: {}, parcela: {} };
{
  const dom = (await json(`${SERVEI}/8?f=json`)).fields.find(f => f.name === 'TIPUS_US').domain.codedValues;
  const nomCodi = Object.fromEntries(dom.map(c => [String(c.code), nomUs(c.name)]));
  await espera(1500);
  for (const r of await taula(8, 'GID_PARCELA,TIPUS_US'))
    if (r.GID_PARCELA && nomCodi[r.TIPUS_US]) (X.usos[r.GID_PARCELA] ||= []).includes(nomCodi[r.TIPUS_US]) || X.usos[r.GID_PARCELA].push(nomCodi[r.TIPUS_US]);
  for (const r of await taula(13, 'GID_EDIFICI,GID_PARCELA', '1=1')) {
    (X.edifsDe[r.GID_PARCELA] ||= []).push(r.GID_EDIFICI); (X.parcsDe[r.GID_EDIFICI] ||= []).push(r.GID_PARCELA);
  }
  const st = await json(`${SERVEI}/2/query?where=${encodeURIComponent('DATA_BAIXA IS NULL')}&outStatistics=` +
    encodeURIComponent(JSON.stringify([{ statisticType: 'count', onStatisticField: 'OBJECTID', outStatisticFieldName: 'n' }])) +
    '&groupByFieldsForStatistics=GID_EDIFICI,TIPUS&f=json');
  await espera(1500);
  const perEdif = {};
  for (const { attributes: a } of st.features || []) if (a.GID_EDIFICI && TIPUS_UC[a.TIPUS]) {
    const [u, pl] = TIPUS_UC[a.TIPUS], k = pl;
    (perEdif[a.GID_EDIFICI] ||= {})[k] = ((perEdif[a.GID_EDIFICI] || {})[k] || 0) + (a.N || a.n || 0);
    perEdif[a.GID_EDIFICI]['_' + k] = u;
  }
  for (const [g, m] of Object.entries(perEdif))
    X.unitats[g] = Object.entries(m).filter(([k]) => !k.startsWith('_')).sort((a, b) => b[1] - a[1])
      .map(([k, n]) => `${n} ${n === 1 ? m['_' + k] : k}`).join(' · ');
  console.log(`  taules: ${Object.keys(X.usos).length} parcel·les amb usos, ${Object.keys(X.parcsDe).length} edificis lligats a parcel·la, ${Object.keys(X.unitats).length} amb unitats`);
}

await mkdir(DIR, { recursive: true });
let estat = {};
try { estat = JSON.parse(await readFile(join(DIR, 'estat.json'), 'utf8')); } catch { /* primera còpia */ }
const informe = [`# Cadastre d'Andorra la Vella: canvis (${new Date().toISOString().slice(0, 10)})`, ''];
const nouEstat = {};
const BRUT = {};
for (const c of CAPES) {
  const ids = (await json(`${SERVEI}/${c.capa}/query?where=1%3D1&returnIdsOnly=true&f=json`)).objectIds.sort((a, b) => a - b);
  await espera(1500);
  const brut = BRUT[c.id] = [];
  for (let i = 0; i < ids.length; i += LOT) {
    const g = await json(`${SERVEI}/${c.capa}/query?objectIds=${ids.slice(i, i + LOT).join(',')}` +
      `&outFields=${c.demana}&outSR=4326&f=geojson`);
    brut.push(...(g.features || []));
    await espera(1500);                                   // a poc a poc: el servidor del Comú bloqueja qui va de pressa
  }
}
for (const f of BRUT.edificis) if (f.properties.GLOBALID) X.edifici[f.properties.GLOBALID] = net(f.properties.REF_CADASTRAL) || net(f.properties.CODI_EDIFICI);
for (const f of BRUT.parcelles) if (f.properties.GLOBALID) X.parcela[f.properties.GLOBALID] = net(f.properties.REF_CADASTRAL_TEXT);
for (const c of CAPES) {
  const brut = BRUT[c.id];
  const valida = g => JSON.stringify(g.coordinates || null).indexOf('null') < 0;
  const feats = brut.filter(f => f.geometry && valida(f.geometry) && !f.properties.DATA_BAIXA && !(c.fora && c.fora(f.properties))).map(f => ({
    type: 'Feature', properties: Object.fromEntries(Object.entries(c.camps(f.properties, X)).filter(([, v]) => v)),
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
