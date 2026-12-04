// La web del POUPEE d'Escaldes-Engordany (urbacad.ad/escaldes): la mateixa aplicació que les altres parròquies, amb la
// norma consolidada de norma/escaldes/ (articles, fitxes i plànols amb les modificacions I a IX). No hi ha el cadastre
// del Comú: el plànol només mostra el límit parroquial, i les unitats encara no hi surten dibuixades (es busquen pel codi).
//
// Llegeix norma/escaldes/, data/andorra/mapa.json (límit parroquial) i static/escaldes/ (normes.pdf i els plànols en
// WebP de scripts/escaldes/actius.py i planols.py), i escriu dist/escaldes/. La crida scripts/cloudflare.mjs.
import { cp, mkdir, readFile, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import { aMercator, simplifica, deltes, formesDeGeoJSON } from '../geo.mjs';

const v8 = t => createHash('sha1').update(t).digest('hex').slice(0, 8);
const esc = t => String(t ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const fmt = n => n == null ? '' : Math.round(n).toLocaleString('ca-ES').replace(/\s/g, '.');
const SLUG = 'escaldes';
const NOM = 'Escaldes-Engordany';
const FASE = 'POUPEE, primera revisió (2018), consolidat amb les modificacions I a IX';
const TIPUS = { SUC: 'UA de sòl urbà consolidat', PA: "Polígon d'actuació (sòl urbà)", SUNC: 'UA de sòl urbà no consolidat', SUBLE: 'UA de sòl urbanitzable' };
// el PDF de cada fitxa al Drive: el volum del 2018 o, si una modificació l'ha substituïda, l'annex
const VOLID = { IIIa: '1WsPAtI2djGYbpp6kMk59cYxklnIZ-kN_', IIIb: '1NbyTS0ve2SO_lKpV70nKU8uZRgevjz6B',
  IIIc: '1_v2Dkkw0NBuEslE7AEehVLfZpi1p9UKo', IIId: '1EwHxCSPbmpRlYsENfXHxLJpAWZ_gQYOS' };
const ANNEXID = { 'm1a2.pdf': '1LCfj0bwDznrqpQvytu2ZfwVi56PP-SWG', 'm1a1.pdf': '1GQX-lFb1jw9PTgcSMdW7WByKqTzliJKb',
  'm2s45.pdf': '14Qs3PZXGX9Gq8_qO7Mo9V0DKbqIn-UCj', 'm2c01.pdf': '13fDK4cXR1qhK-mquAoL_wHuRdXx-wmuH', 'm2s10.pdf': '1iWtSrj6Qpts1NAAY3QOnD6avs2vTNoU9',
  'm2s02.pdf': '1awq0Bo9kEgQaVTu-ZmlITzMmkjOHssTi', 'm3a1.pdf': '1Pz28yN2-w8RjOhC5_SsD-ZkYZbvhYf-5', 'm3a6.pdf': '1GJTr5qPSjoUmwqmmJNACfAYO6I4jojC3',
  'm3a11.pdf': '1c9qxrDih0OUPQ4GezdD-5jqYLPS97XZh', 'm3a12.pdf': '16cV7WN2mIXR554H-b9AOiv_lYBgqpLlZ', 'm3a13.pdf': '1YWNvhbwS-29HUXztRmUvi2AzdFADxy_y',
  'm3a17.pdf': '1-yET0XOqrfmxG5qK_6gL0UZSkxSjKem4', 'm3a18.pdf': '1SiKfjpThVusXUybjZAWJopLsFbOxzer4', 'm3a19.pdf': '1QaDYVuX_Bm-ckH_697Th1d6tMzlpVxTc',
  'm5a1b.pdf': '1ROwvk1kdYfCEvQL-MskFd6NN5iAeiJtE', 'm5a1a.pdf': '1iz15lYgZ2Xg1TOA49YP0W1UicczHBZvL', 'm5a2.pdf': '167ELXQjtZ6KClfB00QC5FGt3AHXHCeiT' };
const pdfDe = f => { const a = [...(f.historial || [])].reverse().flatMap(h => h.annexos || []).find(x => ANNEXID[x]);
  return a ? ANNEXID[a] : VOLID[f.vol]; };
const RADI = 6378137;
const aGraus = (x, y) => [x / RADI * 180 / Math.PI, (2 * Math.atan(Math.exp(y / RADI)) - Math.PI / 2) * 180 / Math.PI];

export async function generaEscaldes({ ARREL, DIST, SITE, plantilla, encampData, appFitxers }) {
  const N = p => join(ARREL, 'norma', SLUG, p);
  const OUT = join(DIST, SLUG);
  const llegeix = async p => JSON.parse(await readFile(p, 'utf8'));
  const fitxes = await llegeix(N('fitxes.json'));
  const articles = await llegeix(N('articles.json'));
  const doc = await llegeix(N('document.json'));
  await mkdir(join(OUT, 'capes'), { recursive: true });
  const X = (doc.estat_tramit || []).map(t => t.nota).join(' ');
  const AVIS_X = X;

  // ---------------------------------------------------------------- normes
  const DOC = "POUPEE d'Escaldes-Engordany · Normes urbanístiques";
  const arts = {};
  for (const a of articles) {
    const mods = [...new Set((a.historial || []).map(h => h.per))];
    arts['Article ' + a.n] = { t: a.titol, d: DOC, b: mods.length ? `${FASE} (modificat per ${mods.join(', ')})` : FASE, u: '', p: String(a.pagina || ''), x: a.apartats };
  }
  const { claus: CLAUS } = await llegeix(N('claus.json'));
  const claus = {}, valors = {};
  for (const [c, k] of Object.entries(CLAUS)) {
    if (!k.valors.length) continue;
    claus[c] = { n: k.n, f: k.f_planer || k.f, a: k.a, t: k.t, co: '' };
    valors[c] = k.valors.map(v => ({ p: v.p, pl: v.pl || '', no: v.no, a: v.a, r: '', im: [] }));
  }
  const params = { ...encampData.params };
  let ordreP = 100;
  for (const vs of Object.values(valors)) for (const v of vs) if (!params[v.p]) params[v.p] = { b: 'B4', o: ordreP++, et: v.p, aj: '' };

  // ---------------------------------------------------------------- unitats
  const BL = { 'Àmbit': ['B7', 1], 'Objectius': ['B7', 2], 'Condicions d’ordenació, edificació i ús': ['B4', 1],
    'Condicions de gestió': ['B7', 6], 'Condicions de gestió i estat tramitació': ['B7', 6], 'Observacions': ['B8', 1] };
  const pla = t => String(t || '').replace(/\*\*/g, '').replace(/\n+- /g, '\n• ').replace(/^- /, '• ').trim();
  const ua = [];
  for (const f of fitxes) {
    const pr = [];
    const posa = (b, o, et, pl) => { if (pl && String(pl).trim().length > 2) pr.push({ b, o, et, aj: '', pl: String(pl).trim(), nk: null, c: '', niv: 'fitxa' }); };
    const d = f.dades || {};
    const dades = [d.sup_ambit_m2 != null ? `Superfície de l'àmbit: ${fmt(d.sup_ambit_m2)} m²` : (f.superficie_m2 ? `Superfície: ${fmt(f.superficie_m2)} m²` : ''),
      d.no_computable_m2 ? `sòl no computable: ${fmt(d.no_computable_m2)} m²` : '', d.vialitat_m2 != null ? `vialitat: ${fmt(d.vialitat_m2)} m²` : '',
      d.sup_neta_m2 != null ? `superfície neta: ${fmt(d.sup_neta_m2)} m²` : '',
      d.edificabilitat_maxima_m2 != null ? `edificabilitat màxima: ${fmt(d.edificabilitat_maxima_m2)} m² de sostre` : '',
      d.index_edificabilitat_brut != null ? `índex d'edificabilitat brut: ${String(d.index_edificabilitat_brut).replace('.', ',')} m²st/m²sòl` : ''].filter(Boolean);
    if (dades.length) posa('B3', 1, 'Dades físiques', dades.join('; ') + '.');
    const dv = (f.desenvolupament || []).map(r => `${r.concepte}: ${fmt(r.m2)} m² (${r.pct_ambit || ''})`);
    if (dv.length) posa('B3', 2, 'Repartiment del sòl', dv.join('; ') + '.');
    const ces = (f.desenvolupament || []).find(r => r.concepte === 'Cessió');
    if (ces && ces.pct_aprofitament) posa('B3', 4, 'Cessió', `${fmt(ces.m2)} m² (${ces.pct_aprofitament} de l'aprofitament).`);
    for (const [sec, txt] of Object.entries(f.text || {})) {
      const [bl, o] = BL[sec] || ['B7', 9];
      posa(bl, o, sec, pla(txt));
    }
    const usos = f.usos || [];
    if (usos.length) {
      const q = new Set(usos.map(u => u.quadre || 1));
      for (const k of q) posa('B2', k, q.size > 1 ? `Usos (quadre ${k})` : 'Usos', usos.filter(u => (u.quadre || 1) === k).map(u => `${u.us}: ${u.regim.toLowerCase()}`).join('; ') + '.');
    }
    for (const h of f.historial || []) posa('B7', 3, `Modificació ${h.per} (${h.data})`, h.nota);
    const clausF = [...new Set(Object.values(f.text || {}).join(' ').match(/claus?\s+(\d[a-e]?(?:\.\d)?)\b/gi) || [])].map(c => c.replace(/claus?\s+/i, ''));
    const base = c => [c, c.replace(/\.\d+$/, '')].find(k => claus[k]) || null;
    const sz = [...new Set(clausF.map(base).filter(Boolean))].map(c => ({ c, n: claus[c].n }));
    const sup = f.superficie_m2;
    const tf = TIPUS[f.cls] || "Unitat d'actuació";
    const res = [`${tf}${sup ? ` de ${fmt(sup)} m²` : ''}${f.titol && !/^\(/.test(f.titol) ? `: ${f.titol}` : ''}.`,
      clausF.length ? `Claus de zona: ${clausF.join(', ')}.` : ''].filter(Boolean);
    const av = [];
    if (f.estat === 'suprimida') av.push({ to: 'atencio', x: `Unitat suprimida. ${(f.historial || []).slice(-1)[0]?.nota || ''}` });
    if (f.cls === 'SUBLE') av.push({ to: 'atencio', x: 'Sòl urbanitzable: abans de construir-hi cal aprovar un pla parcial i fer la reparcel·lació i la urbanització de la unitat.' });
    else if (f.cls === 'SUNC') av.push({ to: 'atencio', x: "Sòl urbà no consolidat: abans d'edificar cal un pla parcial i completar la urbanització i les cessions de la unitat." });
    if (AVIS_X && f.cls !== 'SUC') av.push({ to: 'info', x: AVIS_X });
    const cls = f.cls === 'PA' ? 'SUC' : f.cls;
    const vig = f.estat !== 'suprimida';
    ua.push({ id: f.id, n: f.nom, tf,
      fx: [{ idf: f.id, m: 'POUPEE', v: f.vol || '', vig, b: FASE, fase: FASE, pg: (f.pagines || []).join(', '), loc: false, pdf: pdfDe(f) }],
      parts: [{ vol: f.vol || '', idf: f.id, np: f.nom, cls, tf, sup: sup ? fmt(sup) : '', cob: '', edif: '',
        z: [], sz, clau: clausF.join(' / '), raw: { o: '', u: '', g: '' }, av, pr, res, um: '', us: [] }] });
  }
  ua.sort((a, b) => a.n.localeCompare(b.n, 'ca', { numeric: true }));

  // ---------------------------------------------------------------- plànol: només el límit parroquial (sense cadastre)
  const M = await llegeix(join(ARREL, 'data', 'andorra', 'mapa.json'));
  const P = M.parroquies.find(p => p.id === SLUG);
  const [ox, oy] = M.o;
  const anells = P.anells.map(r => r.map(([x, y]) => aGraus(x + ox, y + oy)));
  const gj = { type: 'FeatureCollection', features: [{ type: 'Feature', properties: { nom: NOM }, geometry: { type: 'Polygon', coordinates: anells.map(r => [...r, r[0]]) } }] };
  const xs = P.anells.flat().map(p => p[0] + ox), ys = P.anells.flat().map(p => p[1] + oy);
  const o = [Math.round((Math.min(...xs) + Math.max(...xs)) / 2), Math.round((Math.min(...ys) + Math.max(...ys)) / 2)];
  const bb = [Math.min(...xs) - o[0], Math.min(...ys) - o[1], Math.max(...xs) - o[0], Math.max(...ys) - o[1]].map(Math.round);
  const pobl = M.poblacions.filter(p => p.pq === NOM).map(p => [p.x + ox - o[0], p.y + oy - o[1]]);
  const nucli = pobl.length ? [Math.min(...pobl.map(p => p[0])) - 800, Math.min(...pobl.map(p => p[1])) - 800,
    Math.max(...pobl.map(p => p[0])) + 800, Math.max(...pobl.map(p => p[1])) + 800].map(Math.round) : bb;
  const cos = JSON.stringify(formesDeGeoJSON(gj, o, 'limit'));
  await writeFile(join(OUT, 'capes', 'limit.json'), cos);
  const capes = [{ i: 'limit', n: 'Límit parroquial', c: '#3B5B8C', o: 10, p: false, m: 0, a: [], k: false, f: 'Govern d\'Andorra · IDE', e: false, u: `capes/limit.json?v=${v8(cos)}` }];
  // els perímetres de les unitats (scripts/escaldes/perimetres.py, del plànol O.9 del 2018 georeferenciat amb l'ortofoto)
  const RC = join(ARREL, 'data', SLUG, 'recintes.geojson');
  const recintes = existsSync(RC) ? JSON.parse(await readFile(RC, 'utf8')) : { features: [] };
  const idDe = Object.fromEntries(fitxes.map(f => [f.nom, f.id]));
  const suprimides = new Set(fitxes.filter(f => f.estat === 'suprimida').map(f => f.id));
  const mapaUa = {};
  for (const r of recintes.features) {
    const id = idDe[r.properties.fitxa];
    if (!id || suprimides.has(id)) continue;
    const d = deltes(simplifica(r.geometry.coordinates[0].slice(0, -1).map(c => aMercator(c[0], c[1])), 0.8), o);
    if (d.length >= 6) (mapaUa[id] ||= []).push(d);
  }
  const cosCerca = '[]';
  await writeFile(join(OUT, 'capes', 'cerca.json'), cosCerca);

  // ---------------------------------------------------------------- textos
  const subt = "Consulta què diu el POUPEE (Pla d'Ordenació i Urbanisme de la Parròquia d'Escaldes-Engordany) sobre cada unitat " +
    "d'actuació, en llenguatge planer: la primera revisió del 2018 amb les modificacions I a IX ja incorporades. " +
    "Encara no hi ha el cadastre del Comú: els perímetres de les unitats, presos dels plànols d'ordenació, són orientatius.";
  const T = { ...encampData.T,
    home_titol: "El POUPEE d'Escaldes-Engordany",
    home_subtitol: subt + (AVIS_X ? ' ' + AVIS_X : ''),
    cerca_placeholder: 'Unitat (UA-SUC-, PA-, UA-SUNC-, UA-SUble-)',
    cerca_ajuda: "Busca la unitat pel codi (per exemple «UA-SUNC-03» o «UA-SUble-21»), o clica-la al plànol. Els perímetres surten dels plànols d'ordenació (fulls O4 de la III modificació, 2019, i O.9 del 2018) situats sobre l'ortofoto: són orientatius.",
    peu_credits: "Projecte independent · Dades del POUPEE d'Escaldes-Engordany (primera revisió del 2018 i modificacions I a IX, publicades al BOPA) i límits parroquials de l'IDE del Govern d'Andorra",
    ua_intro: '', avis_bopa: "L'únic text vàlid és el publicat oficialment al BOPA.",
    btn_fitxa_bopa: 'Fitxa original (PDF)',
    planol_nota: "Plànol de la fitxa (POUPEE; si una modificació l'ha substituït, el de la modificació).",
    historic_nota: FASE };
  const nUA = ua.filter(u => u.fx[0].vig).length;
  const titol = "POUPEE Escaldes-Engordany · Unitats d'actuació i normes";
  const desc = `Què diu el POUPEE d'Escaldes-Engordany de cada una de les ${nUA} unitats d'actuació (UA-SUC, PA, UA-SUNC, UA-SUble), amb les fitxes i les normes consolidades.`;
  const glossari = [
    ["Unitat d'actuació (UA)", "L'àmbit en què el pla divideix el sòl per desenvolupar-lo. Cada unitat té una fitxa amb la superfície, les cessions i les condicions."],
    ["Polígon d'actuació (PA)", "Un tros de sòl urbà consolidat on cal completar la urbanització o fer cessions abans d'edificar."],
    ['SUC, SUNC i SUble', 'Sòl urbà consolidat, sòl urbà no consolidat i sòl urbanitzable.'],
    ['Cessió', "La part del terreny (normalment el 15 %) que s'ha de donar al Comú quan es desenvolupa la unitat."],
    ["Índex d'edificabilitat brut", "Els metres quadrats de sostre que es poden construir per cada metre quadrat de l'àmbit."],
  ].map(([t, d]) => ({ t, d }));
  const data = { pool: [], cfg: { site_url: `${SITE}/${SLUG}`, normativa_pdf: 'normes.pdf' }, T,
    blocs: encampData.blocs, params, claus, variants: {}, valors, arts, ua, convenis: [], glossari,
    mapa: { o, ua: mapaUa, n: Object.keys(mapaUa).length, bb, nucli, cerca: `capes/cerca.json?v=${v8(cosCerca)}` }, capes,
    parroquia: { id: SLUG, nom: NOM, de: "d'Escaldes-Engordany", pla: 'POUPEE', informe: null, visor: null, font: null, titol, desc },
    generat: new Date().toISOString() };
  await writeFile(join(OUT, 'data.json'), JSON.stringify(data));

  // ---------------------------------------------------------------- fitxers i pàgines
  for (const f of appFitxers) await cp(f, join(OUT, f.split('/').pop()));
  const ST = join(ARREL, 'static', SLUG);
  if (existsSync(ST)) await cp(ST, OUT, { recursive: true });
  const ld = (t, u, d) => `<script type="application/ld+json">${JSON.stringify({ '@context': 'https://schema.org', '@type': 'WebPage',
    name: t, url: u, inLanguage: 'ca', description: d, isPartOf: { '@type': 'WebSite', name: 'Urbacad', url: SITE + '/' },
    about: { '@type': 'AdministrativeArea', name: NOM, containedInPlace: { '@type': 'Country', name: 'Andorra' } } }).replace(/</g, '\\u003c')}</script>`;
  const pagina = (t, d, cami, pre) => plantilla
    .replace('<base href="/encamp/">', `<base href="/${SLUG}/">`)
    .replace(/<title>[^<]*<\/title>/, `<title>${esc(t)}</title>`)
    .replace(/(<meta name="description" content=")[^"]*/, `$1${esc(d)}`)
    .replace(/(<link rel="canonical" href=")[^"]*/, `$1${SITE}/${SLUG}${cami}`)
    .replace(/(<meta property="og:title" content=")[^"]*/, `$1${esc(t)}`)
    .replace(/(<meta property="og:description" content=")[^"]*/, `$1${esc(d)}`)
    .replace(/(<meta property="og:url" content=")[^"]*/, `$1${SITE}/${SLUG}${cami}`)
    .replace(/(<meta property="og:image" content=")[^"]*/, `$1${SITE}/og.jpg`)
    .replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>/g, '')
    .replace('</head>', ld(t, `${SITE}/${SLUG}${cami}`, d) + '\n</head>')
    .replace('<span>Urbacad <small>Encamp</small></span>', `<span>Urbacad <small>${NOM}</small></span>`)
    .replace('<b>Urbacad · Encamp</b>', `<b>Urbacad · ${NOM}</b>`)
    .replace(/<a class="gran" href="esquema\.html">[\s\S]*?<\/a>/, '<a class="gran" href="cataleg">Catàleg<span>Edificis, espais i elements d\'interès històric, cultural o ambiental</span></a>')
    .replace(/<div class="pre">[\s\S]*?<\/div><\/main>/, `<div class="pre">${pre}</div></main>`);
  const llista = ua.map(u => `<li><a href="ua/${encodeURIComponent(u.id)}">${esc(u.n)}</a></li>`).join('');
  await writeFile(join(OUT, 'index.html'), pagina(titol, desc, '/', `<h1>El POUPEE d'Escaldes-Engordany</h1><p>${esc(T.home_subtitol)}</p>
<h2>Unitats d'actuació</h2><ul>${llista}</ul><p><a href="/">Totes les parròquies</a></p>`));
  const dExp = "Filtra les unitats d'actuació del POUPEE d'Escaldes-Engordany per classificació i zona.";
  await writeFile(join(OUT, 'explora.html'), pagina("Explora el POUPEE d'Escaldes-Engordany", dExp, '/explora',
    `<h1>Explora el pla</h1><p>${esc(dExp)}</p><p><a href="./">Tornar al cercador</a></p>`));
  await mkdir(join(OUT, 'ua'), { recursive: true });
  for (const u of ua) {
    const Pp = u.parts[0];
    const t = `${u.n} · Unitat d'actuació · POUPEE Escaldes-Engordany`;
    const d = `${u.n} (Escaldes-Engordany): ${u.tf.toLowerCase()}${Pp.sup ? ', ' + Pp.sup + ' m²' : ''}. Què diu el POUPEE.`.slice(0, 300);
    const cosU = `<p><a href="./">← Totes les unitats</a></p><h1>${esc(u.n)}</h1>
${Pp.av.map(a => `<p><em>${esc(a.x)}</em></p>`).join('')}
${Pp.res.map(r => `<p>${esc(r)}</p>`).join('')}
${Pp.pr.map(x => `<h2>${esc(x.et)}</h2><p>${esc(x.pl)}</p>`).join('\n')}
<p><img src="planols/${esc(u.id)}.webp" alt="Plànol de la unitat ${esc(u.n)}" width="600" loading="lazy"></p>`;
    await writeFile(join(OUT, 'ua', `${u.id}.html`), pagina(t, d, '/ua/' + encodeURIComponent(u.id), cosU));
  }
  // ---------------------------------------------------------------- el catàleg comunal (pàgina estàtica, sense l'aplicació)
  const CAT = existsSync(N('cataleg.json')) ? (await llegeix(N('cataleg.json'))).elements : [];
  if (CAT.length) {
    const ETQ = { localitzacio: 'Localització', adreca: 'Adreça', us_actual: 'Ús actual', us_original: 'Ús original', estat: 'Estat de conservació',
      titularitat: 'Titularitat', altres_regims: 'Altres proteccions', justificacio: 'Per què està catalogat', normativa: 'Normativa específica',
      efectes_ua: 'Efectes sobre les unitats d\'actuació' };
    const classes = [...new Set(CAT.map(e => e.classe).filter(Boolean))];
    const item = e => {
      const fx = e.fitxa ? Object.entries(ETQ).filter(([k]) => e.fitxa[k]).map(([k, et]) => `<dt>${esc(et)}</dt><dd>${esc(e.fitxa[k])}</dd>`).join('') : '';
      const mod = (e.historial || []).map(h => `<p class="cat-mod">${esc(h.nota)}</p>`).join('');
      const cap = `<span class="cat-codi">${esc(e.codi)}</span> ${esc(e.denominacio)}${e.cami_historic ? ' <small>(camí històric)</small>' : ''}`;
      return `<li data-t="${esc((e.codi + ' ' + e.denominacio + ' ' + (e.fitxa?.localitzacio || '') + ' ' + (e.fitxa?.adreca || '')).toLowerCase())}">` +
        (fx || mod ? `<details><summary>${cap}</summary>${mod}${fx ? `<dl>${fx}</dl>` : ''}</details>` : cap) + '</li>';
    };
    const cos = `<h1>Catàleg comunal</h1>
<p>Els edificis, espais i elements d'interès històric, monumental, cultural o ambiental d'Escaldes-Engordany que protegeix el POUPEE
(catàleg del 2018, amb la VIII modificació). Els que tenen fitxa s'obren per veure'n la localització, l'estat, la protecció i per què
estan catalogats. ${CAT.length} elements.</p>
<p><input id="cat-q" type="search" placeholder="Busca per nom, codi o lloc (p. ex. «pont», «Engordany», «EDi.12»)" aria-label="Buscar al catàleg"></p>
${classes.map(c => { const els = CAT.filter(e => e.classe === c);
  return `<section class="cat-cl"><h2>${esc(c)} <small>(${els.length})</small></h2><ul class="cat">${els.map(item).join('')}</ul></section>`; }).join('\n')}
<p class="cat-peu">Font: catàleg comunal del POUPEE (document 05, maig del 2018) i decret del 20-3-2023 (VIII modificació). L'únic text vàlid és el publicat al BOPA.</p>
<style>.cat{list-style:none;padding:0;margin:0 0 1.5em}.cat li{padding:.45em 0;border-bottom:1px solid #e6e9ee}.cat summary{cursor:pointer}
.cat-codi{display:inline-block;min-width:5.5em;font:600 .85em/1.4 ui-monospace,monospace;color:#3B5B8C}.cat dl{display:grid;grid-template-columns:minmax(8em,14em) 1fr;gap:.3em 1em;margin:.6em 0 .4em 1em;font-size:.93em}
.cat dt{color:#5b6573}.cat dd{margin:0}.cat-mod{margin:.5em 0 0 1em;padding:.4em .7em;background:#fdf3e3;border-left:3px solid #d08a1c;font-size:.92em}
.cat-cl h2 small,.cat small{color:#7a8492;font-weight:400}#cat-q{width:100%;max-width:34em;padding:.6em .8em;font-size:1em;border:1px solid #c9d0d9;border-radius:8px}
.cat-peu{color:#7a8492;font-size:.9em}.cat-pag{padding:1.5em 0 3em;line-height:1.5}.cat-pag h1{font-size:2em;margin:.2em 0 .5em}.cat-pag h2{margin:1.2em 0 .4em}.cat-pag p{margin:.6em 0}@media(max-width:640px){.cat dl{grid-template-columns:1fr}}</style>
<script>(function(){const q=document.getElementById('cat-q');q.addEventListener('input',()=>{const v=q.value.trim().toLowerCase();
for(const s of document.querySelectorAll('.cat-cl')){let n=0;for(const li of s.querySelectorAll('li')){const ok=!v||li.dataset.t.includes(v);li.hidden=!ok;if(ok)n++;}s.hidden=!n;}});})();</script>`;
    const dC = `El catàleg comunal del POUPEE d'Escaldes-Engordany: ${CAT.length} edificis, espais i elements protegits (monuments, conjunts, edificis inventariats, itineraris i elements d'interès).`;
    const h = pagina("Catàleg comunal · POUPEE Escaldes-Engordany", dC, '/cataleg', cos)
      .replace(/<script id="dades" type="application\/json">[\s\S]*?<\/script>/, '')
      .replace(/<script src="app\.js[^"]*"><\/script>/, '')
      .replace('<div class="pre">', '<div class="cat-pag">');    // .js .pre s'amaga: aquí no hi ha l'aplicació
    await writeFile(join(OUT, 'cataleg.html'), h);
  }
  const url = c => `<url><loc>${SITE}/${SLUG}${c}</loc></url>`;
  await writeFile(join(OUT, 'sitemap.xml'), `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${[url('/'), url('/explora'), url('/cataleg'), ...ua.map(u => url('/ua/' + encodeURIComponent(u.id)))].join('\n')}
</urlset>
`);
  return { id: SLUG, nom: NOM, unitats: nUA, dibuixades: Object.keys(mapaUa).length, parcelles: 0 };
}
