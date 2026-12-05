// La web del POUP de la Massana (urbacad.ad/massana): la mateixa aplicació que Encamp, Canillo i Ordino, amb la
// norma de norma/massana/ (2a revisió del POUP, document per a l'aprovació provisional, octubre del 2026: EN TRÀMIT,
// NO VIGENT) i el cadastre del Comú de la Massana com a capes.
//
// Llegeix norma/massana/ (document, articles, claus, fitxes), data/massana/cadastre/ i static/massana/ (plànols de
// les fitxes, scripts/massana/actius.py), i escriu dist/massana/. La crida scripts/cloudflare.mjs.
// Encara no hi ha perímetres de les unitats al plànol: vindran dels plànols d'ordenació (document 07).
import { cp, mkdir, readFile, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import { aMercator, simplifica, deltes, formesDeGeoJSON } from '../geo.mjs';

const v8 = t => createHash('sha1').update(t).digest('hex').slice(0, 8);
const esc = t => String(t ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const fmt = n => n == null ? '' : Math.round(n).toLocaleString('ca-ES').replace(/\s/g, '.');
const FASE = "2a revisió, aprovació provisional (BOPA núm. 122 del 28-10-2026)";
const TRAMIT = "Document en tràmit: és la 2a revisió del POUP, aprovada provisionalment pel decret del 23-10-2026 (BOPA núm. 122 del 28-10-2026). " +
  "Encara no és vigent: fins que no se'n publiqui l'aprovació definitiva al BOPA, val la 1a revisió (2016) amb les seves modificacions.";
const TG = 'https://tecnogeows-documents.s3.amazonaws.com/storage-massana-ad/{tipus}/{codi}.pdf';
const VISOR = 'https://citymap.tecnogeows.com/user/101541732748033251548/map/HoDWdfW73RaK4Pu8b1HuVS';
const FONT_CAD = 'Comú de la Massana · cadastre';
const TIPUS = { SUC: 'UA de sòl urbà consolidat', SUNC: 'UA de sòl urbà no consolidat', SUBLE: 'UA de sòl urbanitzable' };
// les zones de la taula de les fitxes → la clau de zona de les normes
const ZONA = { 'Casc antic': 'ZC', Urbana: 'ZU', 'Eixample urbà': 'ZE', Intermitja: 'ZI', Residencial: 'ZR', Serveis: 'ZS', Telecabina: 'ZT' };
// les fitxes en PDF les serveix la web (static/massana/fitxes/<id>.pdf, scripts/massana/fitxes-pdf.py)

export async function generaMassana({ ARREL, DIST, SITE, plantilla, encampData, appFitxers }) {
  const N = p => join(ARREL, 'norma', 'massana', p);
  const OUT = join(DIST, 'massana');
  const llegeix = async p => JSON.parse(await readFile(p, 'utf8'));
  const fitxes = await llegeix(N('fitxes.json'));
  const articles = await llegeix(N('articles.json'));
  const { claus: CLAUS } = await llegeix(N('claus.json'));
  // les zones exactes de cada unitat (ZR2, ZRD, ZS1, Vp…), de l'estudi d'edificabilitat global (document 06)
  // el catàleg de béns protegits (norma/massana/cataleg.json, document 10): llista a cada unitat i capa del plànol
  const CAT = existsSync(N('cataleg.json')) ? (await llegeix(N('cataleg.json'))).bens : [];
  const catUA = {};
  for (const b of CAT) for (const u of b.ua || []) (catUA[u] ||= []).push(b);
  const GEO_CAT = { type: 'FeatureCollection', features: CAT.filter(b => b.lon).map(b => ({ type: 'Feature',
    properties: { nom: b.nom, codi: b.codi, tipus: b.tipus, categoria: b.categoria || '', 'protecció': b.nivell || '', quart: b.quart || '' },
    geometry: { type: 'Point', coordinates: [b.lon, b.lat] } })) };
  const E06 = existsSync(N('edificabilitat.json')) ? await llegeix(N('edificabilitat.json')) : {};
  const CLAU06 = z => z === 'Vp' ? 'Verd privat' : z;
  // la suspensió de llicències i les modificacions del pla vigent (norma/massana/document.json, estat_tramit)
  const DOCJ = await llegeix(N('document.json'));
  const SUSP = (DOCJ.estat_tramit || []).filter(t => t.tipus === 'suspensio').map(t => t.nota).join(' ');
  const VIG = (DOCJ.estat_tramit || []).filter(t => t.tipus === 'vigent');
  await mkdir(join(OUT, 'capes'), { recursive: true });

  // ---------------------------------------------------------------- normes i claus de zona
  const DOC = 'POUP de la Massana · Normes urbanístiques (2a revisió, aprovació provisional)';
  const arts = {};
  for (const a of articles) arts['Article ' + a.n] = { t: a.titol, d: DOC, b: FASE, u: '', p: String(a.pagina), x: a.apartats };
  const claus = {}, valors = {};
  for (const [c, k] of Object.entries(CLAUS)) {
    if (!k.valors.length) continue;
    claus[c] = { n: k.n, f: k.f_planer || k.f, a: k.a, t: k.t, co: '' };
    valors[c] = k.valors.map(v => ({ p: v.p, pl: v.pl || '', no: v.no, a: v.a, r: '', im: [] }));
  }
  const params = { ...encampData.params,
    "Sistema d'ordenació": { b: 'B4', o: 5, et: "Com s'ordena l'edifici", aj: '' },
    'Cessions': { b: 'B3', o: 50, et: 'Terreny que cal cedir', aj: 'La part del terreny de la unitat que passa a ser pública quan es desenvolupa.' } };
  const USOS = [
    ['habitatge', /habitatge/i], ['residencial', /residencial/i], ['hoteler', /hoteler/i], ['oficines', /oficin/i], ['comercial', /comer[çc]/i],
    ['restauracio', /restauraci/i], ['educatiu', /educatiu/i], ['cultural', /cultural/i], ['recreatiu', /recreatiu/i], ['esportiu', /esportiu/i],
    ['sanitari', /sanitari/i], ['social', /\bsocial\b/i], ['magatzem', /magatzem/i], ['aparcament', /aparcament/i], ['industrial', /ind[uú]stri/i],
  ];

  // ---------------------------------------------------------------- unitats
  const ua = [];
  for (const f of fitxes) {
    const pr = [];
    const posa = (b, o, et, pl) => { if (pl && String(pl).trim().length > 2 && String(pl).trim() !== '-') pr.push({ b, o, et, aj: '', pl: String(pl).trim(), nk: null, c: '', niv: 'fitxa' }); };
    posa('B7', 1, "L'àmbit", f.quart ? `Quart: ${f.quart}.` : '');
    const sis = Object.entries(f.sistemes_m2 || {}).map(([k, v]) => `${k}: ${fmt(v)} m²`);
    const zon = Object.entries(f.zones_m2 || {}).map(([k, v]) => `${k}${ZONA[k] ? ` (${ZONA[k]})` : ''}: ${fmt(v)} m²`);
    if (sis.length) posa('B3', 1, 'Sòl públic (sistemes)', sis.join('; ') + (f.total_sistemes_m2 ? `. En total, ${fmt(f.total_sistemes_m2)} m².` : '.'));
    if (zon.length) posa('B3', 2, "Sòl d'aprofitament privat (zones)", zon.join('; ') + (f.total_zones_m2 ? `. En total, ${fmt(f.total_zones_m2)} m².` : '.'));
    const ed = [f.index_edificabilitat_net ? `Índex d'edificabilitat net: ${f.index_edificabilitat_net}` : '',
      f.sostre_maxim_residencial ? `Sostre màxim residencial: ${fmt(f.sostre_maxim_residencial)} m²` : '',
      f.sostre_maxim_activitat ? `Sostre màxim d'activitat: ${fmt(f.sostre_maxim_activitat)} m²` : ''].filter(Boolean);
    if (ed.length) posa('B3', 3, 'Edificabilitat', ed.join('. ') + '.');
    posa('B3', 4, 'Cessió obligatòria', f.cessio_obligatoria);
    posa('B7', 2, 'Urbanització', f.urbanitzacio);
    posa('B7', 3, 'Com es desenvolupa', f.desenvolupament);
    posa('B7', 4, 'Conveni amb el Comú', f.conveni);
    posa('B7', 5, 'Idoneïtat territorial', f.idoneitat_territorial);
    for (const [sec, txt] of Object.entries(f.text || {})) {
      const t = String(txt).replace(/\*\*/g, '').replace(/\n+/g, ' ').trim();
      if (/Proteccions/.test(sec)) posa('B8', 1, 'Proteccions i riscos', t);
      else if (/Idoneïtat/.test(sec)) continue;
      else posa('B7', /Determinacions/.test(sec) ? 6 : 9, sec, t);
    }
    posa('B8', 2, 'Consideracions mediambientals', f.consideracions_mediambientals);
    posa('B8', 3, 'Proximitat a béns d\'interès cultural / espais de presumpció arqueològica', f.proximitat_bic_epa);
    const bc = catUA[f.nom] || [];
    if (bc.length) posa('B8', 3.5, 'Béns del catàleg dins la unitat', bc.map(b => `${b.nom} (${b.codi}${b.categoria ? ', ' + b.categoria : ''}${b.nivell ? ', ' + b.nivell.toLowerCase().replace('nivell', 'protecció de nivell') : ''})`).join('; ') + '. Les intervencions en aquests béns han de seguir la seva fitxa del catàleg comunal.');
    const rg = [f.riscos_geologics ? `Riscos geològics: ${f.riscos_geologics}` : '', f.riscos_allaus ? `Risc d'allaus: ${f.riscos_allaus}` : ''].filter(Boolean);
    if (rg.length) posa('B8', 4, 'Riscos naturals', rg.join('. ') + '.');
    if (f.nota) posa('B7', 10, 'Nota sobre el document', f.nota);
    // les claus de zona de la unitat
    const z06 = (E06[f.nom] || {}).zones || {};
    const zones = [...new Set([...(f.zonificacions ? f.zonificacions.split(/[\s,\/]+/).filter(z => /^[A-Z]{2,4}\d?\*?$/.test(z)) : []),
      ...(Object.keys(z06).length ? Object.keys(z06).map(CLAU06) : Object.keys(f.zones_m2 || {}).map(z => ZONA[z]).filter(Boolean))])];
    if (Object.keys(z06).length) posa('B3', 2.5, 'Zones exactes (estudi d\'edificabilitat)', Object.entries(z06).map(([z, v]) => `${CLAU06(z)}${CLAUS[CLAU06(z)] ? ` (${CLAUS[CLAU06(z)].n.toLowerCase()})` : ''}: ${fmt(v)} m²`).join('; ') + '.');
    const sz = zones.filter(c => claus[c]).map(c => ({ c, n: claus[c].n }));
    const textUsos = sz.map(z => (valors[z.c].find(v => v.p === 'Usos') || {}).no || '').join(' ');
    const us = USOS.filter(([, rx]) => rx.test(textUsos)).map(([k]) => k);
    const sup = f.superficie_m2;
    const res = [`${TIPUS[f.cls]}${sup ? ` de ${fmt(sup)} m²` : ''}${f.quart ? `, al quart de ${f.quart}` : ''}.`,
      zones.length ? `Zones: ${zones.join(', ')}.` : ''].filter(Boolean);
    const av = [{ to: 'atencio', x: TRAMIT }];
    if (SUSP) av.push({ to: 'atencio', x: SUSP });
    for (const t of VIG) if ((t.unitats || []).includes(f.nom)) av.push({ to: 'info', x: t.nota });
    if (f.discrepancia_06) av.push({ to: 'info', x: f.discrepancia_06 + " Consulteu l'original abans de fer servir aquestes xifres." });
    if (f.font_desglossament) posa('B3', 5, "D'on surten les superfícies", "Les superfícies de sistemes i zones d'aquesta unitat són les de l'estudi d'edificabilitat global (document 06 de la revisió), perquè la lectura de la fitxa escanejada no sumava.");
    if (f.cls === 'SUBLE') av.push({ to: 'atencio', x: 'Sòl urbanitzable: abans de construir-hi cal aprovar un pla parcial i fer la reparcel·lació i la urbanització de la unitat.' });
    if (f.cls === 'SUNC') av.push({ to: 'atencio', x: "Sòl urbà no consolidat: abans d'edificar cal un pla parcial i completar la urbanització i les cessions de la unitat." });
    ua.push({ id: f.id, n: f.nom, tf: TIPUS[f.cls],
      fx: [{ idf: f.id, m: 'REV2', v: f.cls, vig: true, b: FASE, fase: FASE, pg: (f.pagines || [f.pagina]).join(', '), loc: true }],
      parts: [{ vol: f.cls, idf: f.id, np: f.nom, cls: f.cls, tf: TIPUS[f.cls], sup: sup ? fmt(sup) : '', cob: '', edif: '',
        z: [], sz, clau: zones.join(' / '), raw: { o: '', u: '', g: f.desenvolupament || '' }, av, pr, res, um: '', us }] });
  }
  ua.sort((a, b) => a.n.localeCompare(b.n, 'ca', { numeric: true }));

  // ---------------------------------------------------------------- el cadastre del Comú
  const CAPES = [
    { i: 'parcelles', n: 'Parcel·les del cadastre', c: '#8C6A4F', o: 20, m: 2, p: true, k: true, e: false, cerca: ['codi', 'referència cadastral', 'adreça', 'nom'] },
    { i: 'edificis', n: 'Edificis del cadastre', c: '#55606E', o: 21, m: 3, p: true, k: true, e: false, cerca: ['codi', 'referència cadastral', 'adreça', 'nom'] },
    { i: 'cataleg', n: 'Béns del catàleg (2a revisió)', c: '#B3412B', o: 35, m: 6, p: true, k: false, e: false, cerca: ['codi', 'nom'] },
    { i: 'codis', n: 'Codis cadastrals', c: '#3B3F45', o: 30, m: 30, p: true, k: false, e: true, a: ['parcelles'] },
  ];
  const geo = {};
  for (const c of CAPES) geo[c.i] = c.i === 'cataleg' ? GEO_CAT : JSON.parse(await readFile(join(ARREL, 'data', 'massana', 'cadastre', `${c.i}.geojson`), 'utf8'));
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  const amplia = c => { if (typeof c[0] === 'number') { const [x, y] = aMercator(c[0], c[1]);
    if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; } else c.forEach(amplia); };
  geo.parcelles.features.forEach(f => amplia(f.geometry.coordinates));
  const o = [Math.round((x0 + x1) / 2), Math.round((y0 + y1) / 2)];
  // el perímetre de cada unitat (data/massana/recintes.geojson, scripts/massana/perimetres-fitxa.py): les dubtoses
  // (superfície molt diferent de la fitxa, posició poc segura) no es dibuixen
  const REC = join(ARREL, 'data', 'massana', 'recintes.geojson');
  const recintes = existsSync(REC) ? JSON.parse(await readFile(REC, 'utf8')) : { features: [] };
  const nomAId = Object.fromEntries(fitxes.map(f => [f.nom, f.id]));
  const mapaUa = {}, dubtoses = [];
  for (const r of recintes.features) {
    const id = nomAId[r.properties.fitxa]; if (!id) continue;
    if (r.properties.dubtosa) { dubtoses.push(r.properties.fitxa); continue; }
    const pols = r.geometry.type === 'Polygon' ? [r.geometry.coordinates] : r.geometry.coordinates;
    for (const P of pols) {
      const d = deltes(simplifica(P[0].slice(0, -1).map(c => aMercator(c[0], c[1])), 0.8), o);
      if (d.length >= 6) (mapaUa[id] ||= []).push(d);
    }
  }
  if (dubtoses.length) console.log(`  La Massana: ${dubtoses.length} unitats sense dibuixar (perímetre dubtós): ${dubtoses.join(', ')}`);
  // sense unitats dibuixades, la vista inicial surt del cadastre (com a scripts/parroquies.mjs): on hi ha més edificis
  const bb = [x0 - o[0], y0 - o[1], x1 - o[0], y1 - o[1]].map(Math.round);
  const primer = c => (Array.isArray(c) && c.length ? (typeof c[0] === 'number' ? c : primer(c[0])) : null);
  const ex = geo.edificis.features.map(f => primer(f.geometry && f.geometry.coordinates)).filter(Boolean)
    .map(c => aMercator(c[0], c[1])).sort((a, b) => a[0] - b[0]);
  const q = (l, t) => l[Math.floor(t * (l.length - 1))];
  const ys = ex.map(e => e[1]).sort((a, b) => a - b);
  const nucli = ex.length > 20
    ? [q(ex, .1)[0] - o[0] - 300, q(ys, .1) - o[1] - 300, q(ex, .9)[0] - o[0] + 300, q(ys, .9) - o[1] + 300].map(Math.round) : bb;
  const capes = [], cerca = [];
  for (const c of CAPES) {
    const cos = JSON.stringify(formesDeGeoJSON(geo[c.i], o, c.i));
    await writeFile(join(OUT, 'capes', `${c.i}.json`), cos);
    capes.push({ i: c.i, n: c.n, c: c.c, o: c.o, p: c.p, m: c.m, a: c.a || [], k: c.k, f: c.i === 'cataleg' ? 'POUP de la Massana, 2a revisió: catàleg comunal de béns protegits (document 10)' : FONT_CAD, e: c.e, u: `capes/${c.i}.json?v=${v8(cos)}` });
    if (!c.cerca) continue;
    for (const ft of geo[c.i].features) {
      const pr = ft.properties || {}, g = ft.geometry || {};
      const an = g.type === 'Polygon' ? g.coordinates[0] : g.type === 'MultiPolygon' ? g.coordinates[0][0] : g.type === 'Point' ? [g.coordinates] : null;
      if (!an || !an.length) continue;
      const lon = an.reduce((s, p) => s + p[0], 0) / an.length, lat = an.reduce((s, p) => s + p[1], 0) / an.length;
      const [mx, my] = aMercator(lon, lat);
      const txt = [...new Set(c.cerca.map(k => pr[k]).filter(Boolean).map(String))];
      if (txt.length) cerca.push([c.i, String(pr.nom || txt[0]), txt.join(' · '), Math.round(mx - o[0]), Math.round(my - o[1])]);
    }
  }
  const cosCerca = JSON.stringify(cerca);
  await writeFile(join(OUT, 'capes', 'cerca.json'), cosCerca);

  // ---------------------------------------------------------------- textos
  const T = { ...encampData.T,
    home_titol: 'El POUP de la Massana (en tràmit)',
    home_subtitol: "Consulta què diu la 2a revisió del Pla d'Ordenació i Urbanisme Parroquial de la Massana sobre cada unitat d'actuació, " +
      "en llenguatge planer i amb el cadastre del Comú. Atenció: és la revisió aprovada provisionalment (BOPA núm. 122 del 28-10-2026), encara no vigent, i comporta la suspensió de llicències en els sectors on canvia el règim urbanístic.",
    cerca_placeholder: "Unitat (A-, AE-, N-, E-), codi de parcel·la o adreça",
    cerca_ajuda: "Busca la unitat pel codi (per exemple «E-040», «N-12» o «A-33»), o una parcel·la o un edifici pel codi, la referència cadastral o l'adreça. Les unitats es dibuixen a partir del plànol de cada fitxa; si no surt, és que el perímetre no és segur.",
    peu_credits: "Projecte independent · Dades de la 2a revisió del POUP de la Massana (aprovació provisional, BOPA núm. 122 del 2026, no vigent) i del cadastre del Comú de la Massana",
    ua_intro: '', avis_bopa: "Document en tràmit, no vigent. L'únic text vàlid serà el que es publiqui al BOPA.",
    btn_fitxa_bopa: 'Document original (PDF)',
    planol_nota: "Plànol de la fitxa (POUP de la Massana, 2a revisió, aprovació provisional).",
    historic_nota: TRAMIT + (SUSP ? ' ' + SUSP : '') };
  const nUA = ua.length;
  const titol = "POUP la Massana (en tràmit) · 2a revisió: unitats d'actuació i cadastre";
  const desc = `La 2a revisió del POUP de la Massana (aprovació provisional, octubre 2026, no vigent): què diu de cada una de les ${nUA} unitats d'actuació, amb la fitxa i el cadastre del Comú.`;
  const glossari = [
    ["Unitat d'actuació (UA)", "L'àmbit en què el pla divideix el sòl. Cada unitat té una fitxa amb la superfície, les zones, les cessions i les condicions per desenvolupar-la."],
    ['Aprovació provisional', "Un pas de la tramitació del pla: el Comú l'ha aprovat provisionalment, però encara falta l'aprovació definitiva i la publicació al BOPA perquè sigui vigent."],
    ['Sòl urbà no consolidat (SUNC)', "Sòl urbà on falta urbanització o cessions: cal un pla parcial abans d'edificar."],
    ['Sòl urbanitzable (SUBLE)', "Sòl que es pot urbanitzar, però abans cal un pla parcial que l'ordeni."],
    ['Cessió', "La part del terreny que s'ha de donar al Comú quan es desenvolupa la unitat."],
    ['Idoneïtat territorial', "Com d'apte és el terreny per urbanitzar-lo, segons pendent, accessibilitat, riscos i paisatge: adequada, condicionada, limitada, deficient o molt deficient."],
  ].map(([t, d]) => ({ t, d }));
  const data = { pool: [], cfg: { site_url: `${SITE}/massana`, normativa_pdf: 'normes.pdf' }, T,
    blocs: encampData.blocs, params, claus, variants: {}, valors, arts, ua, convenis: [], glossari,
    mapa: { o, ua: mapaUa, n: Object.keys(mapaUa).length, bb, nucli, cerca: `capes/cerca.json?v=${v8(cosCerca)}` }, capes,
    parroquia: { id: 'massana', nom: 'La Massana', de: 'de la Massana', pla: 'POUP', informe: TG, visor: VISOR, font: FONT_CAD, titol, desc },
    generat: new Date().toISOString() };
  await writeFile(join(OUT, 'data.json'), JSON.stringify(data));

  // ---------------------------------------------------------------- fitxers i pàgines
  for (const f of appFitxers) await cp(f, join(OUT, f.split('/').pop()));
  const ST = join(ARREL, 'static', 'massana');
  if (existsSync(ST)) await cp(ST, OUT, { recursive: true });
  const ld = (t, u, d) => `<script type="application/ld+json">${JSON.stringify({ '@context': 'https://schema.org', '@type': 'WebPage',
    name: t, url: u, inLanguage: 'ca', description: d, isPartOf: { '@type': 'WebSite', name: 'Urbacad', url: SITE + '/' },
    about: { '@type': 'AdministrativeArea', name: 'La Massana', containedInPlace: { '@type': 'Country', name: 'Andorra' } } }).replace(/</g, '\\u003c')}</script>`;
  const pagina = (t, d, cami, pre) => plantilla
    .replace('<base href="/encamp/">', '<base href="/massana/">')
    .replace(/<title>[^<]*<\/title>/, `<title>${esc(t)}</title>`)
    .replace(/(<meta name="description" content=")[^"]*/, `$1${esc(d)}`)
    .replace(/(<link rel="canonical" href=")[^"]*/, `$1${SITE}/massana${cami}`)
    .replace(/(<meta property="og:title" content=")[^"]*/, `$1${esc(t)}`)
    .replace(/(<meta property="og:description" content=")[^"]*/, `$1${esc(d)}`)
    .replace(/(<meta property="og:url" content=")[^"]*/, `$1${SITE}/massana${cami}`)
    .replace(/(<meta property="og:image" content=")[^"]*/, `$1${SITE}/og.jpg`)
    .replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>/g, '')
    .replace('</head>', ld(t, `${SITE}/massana${cami}`, d) + '\n</head>')
    .replace('<span>Urbacad <small>Encamp</small></span>', '<span>Urbacad <small>La Massana</small></span>')
    .replace('<b>Urbacad · Encamp</b>', '<b>Urbacad · La Massana</b>')
    .replace(/\s*<a class="gran" href="esquema\.html">[\s\S]*?<\/a>/, '')
    .replace(/<div class="pre">[\s\S]*?<\/div><\/main>/, `<div class="pre">${pre}</div></main>`);
  const llista = ua.map(u => `<li><a href="ua/${encodeURIComponent(u.id)}">${esc(u.n)}</a></li>`).join('');
  await writeFile(join(OUT, 'index.html'), pagina(titol, desc, '/', `<h1>El POUP de la Massana (en tràmit)</h1><p>${esc(T.home_subtitol)}</p>
<h2>Unitats d'actuació</h2><ul>${llista}</ul><p><a href="/">Totes les parròquies</a></p>`));
  const dExp = "Filtra les unitats d'actuació de la 2a revisió del POUP de la Massana per classificació, zona i usos.";
  await writeFile(join(OUT, 'explora.html'), pagina("Explora el POUP de la Massana (en tràmit)", dExp, '/explora',
    `<h1>Explora el pla</h1><p>${esc(dExp)}</p><p><a href="./">Tornar al plànol i al cercador</a></p>`));
  await mkdir(join(OUT, 'ua'), { recursive: true });
  for (const u of ua) {
    const P = u.parts[0];
    const t = `${u.n} · Unitat d'actuació · POUP la Massana (en tràmit)`;
    const d = `${u.n} (la Massana): ${u.tf.toLowerCase()}${P.sup ? ', ' + P.sup + ' m²' : ''}${P.clau ? ', zones ' + P.clau : ''}. 2a revisió del POUP, aprovació provisional (no vigent).`.slice(0, 300);
    const cos = `<p><a href="./">← Totes les unitats</a></p><h1>${esc(u.n)}</h1><p><strong>${esc(TRAMIT)}</strong></p>
${P.res.map(r => `<p>${esc(r)}</p>`).join('')}
${P.pr.map(x => `<h2>${esc(x.et)}</h2><p>${esc(x.pl)}</p>`).join('\n')}
<p><img src="planols/${esc(u.id)}.webp" alt="Plànol de la unitat ${esc(u.n)}" width="600" loading="lazy"></p>`;
    await writeFile(join(OUT, 'ua', `${u.id}.html`), pagina(t, d, '/ua/' + encodeURIComponent(u.id), cos));
  }
  const url = c => `<url><loc>${SITE}/massana${c}</loc></url>`;
  await writeFile(join(OUT, 'sitemap.xml'), `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${[url('/'), url('/explora'), ...ua.map(u => url('/ua/' + encodeURIComponent(u.id)))].join('\n')}
</urlset>
`);
  return { id: 'massana', nom: 'La Massana', unitats: nUA, dibuixades: Object.keys(mapaUa).length, parcelles: geo.parcelles.features.length };
}
