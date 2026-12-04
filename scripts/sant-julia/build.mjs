// La web del POUPSJL de Sant Julià de Lòria (urbacad.ad/sant-julia): la mateixa aplicació que les altres parròquies, amb la
// norma consolidada de norma/sant-julia/ (text refós del 2021 i modificacions definitives fins al 2025). No hi ha el cadastre
// del Comú ni els perímetres de les unitats: el plànol només mostra el límit parroquial i les unitats es busquen pel codi.
// Les fitxes són escanejades: la imatge de cada fitxa (static/sant-julia/planols/, de scripts/sant-julia/fitxes.py) és la
// referència, i les dades llegides per OCR en són un resum.
//
// Llegeix norma/sant-julia/, data/andorra/mapa.json (límit parroquial) i static/sant-julia/, i escriu dist/sant-julia/.
// La crida scripts/cloudflare.mjs.
import { cp, mkdir, readFile, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import { formesDeGeoJSON } from '../geo.mjs';

const v8 = t => createHash('sha1').update(t).digest('hex').slice(0, 8);
const esc = t => String(t ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const fmt = n => n == null ? '' : Math.round(n).toLocaleString('ca-ES').replace(/\s/g, '.');
const SLUG = 'sant-julia';
const NOM = 'Sant Julià de Lòria';
const FASE = 'POUPSJL, text refós del 2021 consolidat amb les modificacions definitives fins al 2025';
const TIPUS = { 'SUCS-N': 'Polígon de sòl urbà consolidat de substitució (nucli)', 'SUCS-U': 'Polígon de sòl urbà consolidat de substitució (urbanització)',
  SUNC: 'UA de sòl urbà no consolidat', 'SUNC-N': 'UA de sòl urbà no consolidat (nucli)', SURB: 'UA de sòl urbanitzable' };
const CLSAPP = { 'SUCS-N': 'SUC', 'SUCS-U': 'SUC', SUNC: 'SUNC', 'SUNC-N': 'SUNC', SURB: 'SUBLE' };
// el PDF del BOPA de cada font (Drive)
const PDFID = { '2021-07-07_mod_definitiva.pdf': '1iElhzUrCJYNmP6UWNycC5R58km899UoH', '2022-11-02_mod_definitiva_puntual.pdf': '1Abdd2ipHTvAy6odir5v1n1eN03YVxFtM',
  '2023-11-22_mod_definitiva.pdf': '1o5lF-zE3wljtiHzzWULOYP8YeI6ZJ_6a', '2024-06-20_adaptacio_definitiva_SURB-141.pdf': '1i3aCxonaht4JjGwGNRkSgfUyI1i-HaLO' };
const RADI = 6378137;
const aGraus = (x, y) => [x / RADI * 180 / Math.PI, (2 * Math.atan(Math.exp(y / RADI)) - Math.PI / 2) * 180 / Math.PI];
const ETQ = { execucio: 'Execució', sistema: "Sistema d'ordenació", usos: 'Usos autoritzats', usos_provisionals: 'Usos provisionals',
  parcela_minima: 'Parcel·la mínima', facana_minima: 'Façana mínima', separacions: 'Separació a límits', densitat: 'Densitat màxima',
  ocupacio: 'Ocupació de la parcel·la', dimensio_maxima: 'Dimensió màxima en planta', alcada: 'Alçada', edificabilitat: 'Edificabilitat' };

export async function generaSantJulia({ ARREL, DIST, SITE, plantilla, encampData, appFitxers }) {
  const N = p => join(ARREL, 'norma', SLUG, p);
  const OUT = join(DIST, SLUG);
  const llegeix = async p => JSON.parse(await readFile(p, 'utf8'));
  const fitxes = await llegeix(N('fitxes.json'));
  const articles = await llegeix(N('articles.json'));
  const doc = await llegeix(N('document.json'));
  const ACTES = existsSync(N('planejament.json')) ? (await llegeix(N('planejament.json'))).actes : [];
  await mkdir(join(OUT, 'capes'), { recursive: true });
  const TRAMIT = (doc.estat_tramit || []).filter(t => /^P/.test(t.per)).map(t => t.nota).join(' ');
  const SUSP = (doc.estat_tramit || []).filter(t => /^SUSP/.test(t.per)).map(t => t.nota).join(' ');

  // ---------------------------------------------------------------- normes
  const DOC = 'POUPSJL de Sant Julià de Lòria · Normes urbanístiques';
  const NOMMOD = Object.fromEntries((doc.fonts || []).map(f => [f.id, f.titol]));
  const arts = {};
  for (const a of articles) {
    const mods = [...new Set((a.historial || []).map(h => h.per))];
    const x = [...a.apartats.map(({ n, t }) => ({ n, t })),
      ...(a.en_tramit || []).map(t => ({ n: 'En tràmit:', t: t.nota }))];
    arts['Article ' + a.n] = { t: a.titol, d: DOC, b: mods.length ? `${FASE} (modificat: ${mods.map(m => NOMMOD[m] || m).join('; ')})` : FASE,
      u: '', p: String(a.pagina || ''), x };
  }
  const CL = existsSync(N('claus.json')) ? (await llegeix(N('claus.json'))).claus : {};
  const claus = {}, valors = {};
  for (const [c, k] of Object.entries(CL)) {
    if (!k.valors.length) continue;
    claus[c] = { n: k.n, f: k.f_planer || k.f, a: k.a, t: k.t, co: '' };
    valors[c] = k.valors.map(v => ({ p: v.p, pl: v.pl || '', no: v.no, a: v.a, r: '', im: [] }));
  }
  const params = { ...encampData.params };
  let ordreP = 100;
  for (const vs of Object.values(valors)) for (const v of vs) if (!params[v.p]) params[v.p] = { b: 'B4', o: ordreP++, et: v.p, aj: '' };

  // ---------------------------------------------------------------- unitats
  const ua = [];
  for (const f of fitxes) {
    if (!f.nom) continue;
    const pr = [];
    const posa = (b, o, et, pl) => { if (pl && String(pl).trim().length > 2) pr.push({ b, o, et, aj: '', pl: String(pl).trim(), nk: null, c: '', niv: 'fitxa' }); };
    const dades = [f.superficie_m2 ? `Superfície: ${fmt(f.superficie_m2)} m²` : '', f.coeficient ? `coeficient brut d'edificabilitat: ${f.coeficient} m²st/m²s` : '',
      f.sostre_m2 ? `sostre edificable màxim: ${fmt(f.sostre_m2)} m²` : ''].filter(Boolean);
    if (dades.length) posa('B3', 1, 'Dades', dades.join('; ') + '.');
    if (f.nucli) posa('B7', 1, 'Nucli', f.nucli);
    if (f.urbanitzacio) posa('B7', 1, 'Urbanització', f.urbanitzacio);
    const aprov = [f.resolucio ? `resolució ${f.resolucio}` : '', f.decret ? `decret ${f.decret}` : '', f.bopa ? `BOPA ${f.bopa}` : ''].filter(Boolean);
    if (aprov.length) posa('B7', 2, 'Aprovació del polígon', aprov.join(', ') + '.');
    if (f.observacions) posa('B8', 1, 'Observacions', f.observacions);
    const o = f.ordinacions || {};
    const BLO = { usos: ['B2', 1], usos_provisionals: ['B2', 2] };
    for (const [k, et] of Object.entries(ETQ)) if (o[k]) posa(...(BLO[k] || ['B4', 1 + Object.keys(ETQ).indexOf(k)]), et, o[k]);
    if (f.altres) posa('B7', 5, 'Altres condicions', f.altres);
    for (const h of f.historial || []) posa('B7', 3, `Modificació (${h.data})`, h.nota);
    for (const a of ACTES.filter(a => a.ua === f.nom)) posa('B7', 7, `Pla parcial i gestió (${a.data})`, a.nota + (a.bopa ? ` BOPA núm. ${a.bopa}.` : ''));
    const clau = ((o.sistema || '').match(/Clau:?\s*(?:Zona\s+)?([A-Z]{2}\d(?:\.\d)?)/i) || [])[1] || '';
    const zb = clau.replace(/\d.*$/, '').toUpperCase();
    const z = claus[zb] ? [{ c: zb, n: claus[zb].n + (clau !== zb ? ` (subzona ${clau})` : '') }] : [];
    const sup = f.superficie_m2;
    const tf = TIPUS[f.cls] || "Unitat d'actuació";
    const res = [`${tf}${sup ? ` de ${fmt(sup)} m²` : ''}${f.nucli ? ` (${f.nucli})` : f.urbanitzacio ? ` (${f.urbanitzacio})` : ''}.`,
      clau ? `Zona: ${clau}.` : '', f.coeficient ? `Coeficient brut d'edificabilitat: ${f.coeficient} m² de sostre per m² de sòl.` : ''].filter(Boolean);
    const av = [{ to: 'info', x: "La fitxa és escanejada: les dades s'han llegit automàticament i poden tenir errors. La referència és la imatge de la fitxa original (més avall) i el BOPA." }];
    if (f.cls === 'SURB') av.push({ to: 'atencio', x: 'Sòl urbanitzable: abans de construir-hi cal aprovar un pla parcial o especial i fer la reparcel·lació i la urbanització de la unitat.' });
    else if (/^SUNC/.test(f.cls)) av.push({ to: 'atencio', x: "Sòl urbà no consolidat: abans d'edificar cal un pla parcial o especial i completar la urbanització i les cessions de la unitat." });
    if (SUSP && !/^SUCS/.test(f.cls)) av.push({ to: 'atencio', x: SUSP });
    const cls = CLSAPP[f.cls] || f.cls;
    ua.push({ id: f.id, n: f.nom, tf,
      fx: [{ idf: f.id, m: 'POUPSJL', v: '', vig: true, b: FASE, fase: FASE, pg: (f.pagines || []).join(', '), loc: false, pdf: PDFID[f.pdf] || '' }],
      parts: [{ vol: '', idf: f.id, np: f.nom, cls, tf, sup: sup ? fmt(sup) : '', cob: '', edif: '',
        z, sz: [], clau, raw: { o: '', u: '', g: '' }, av, pr, res, um: '', us: [] }] });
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
  const mapaUa = {};
  const cosCerca = '[]';
  await writeFile(join(OUT, 'capes', 'cerca.json'), cosCerca);

  // ---------------------------------------------------------------- textos
  const subt = "Consulta què diu el POUPSJL (Pla d'Ordenació i Urbanisme Parroquial de Sant Julià de Lòria) sobre cada unitat " +
    "d'actuació, en llenguatge planer: el text refós del 2021 amb les modificacions definitives fins al 2025 ja incorporades. " +
    "Les fitxes són escanejades: n'hi ha la imatge original. Encara no hi ha el cadastre ni els perímetres de les unitats al plànol.";
  const T = { ...encampData.T,
    home_titol: 'El POUPSJL de Sant Julià de Lòria',
    home_subtitol: subt + ' Hi ha una suspensió temporal de llicències de parcel·lació i noves urbanitzacions (2025, ampliada el 2026) i dues modificacions del pla en tràmit: es detallen a cada fitxa i als articles afectats.',
    cerca_placeholder: 'Unitat (SUCS-N-, SUCS-U-, SUNC-, SURB-)',
    cerca_ajuda: "Busca la unitat pel codi (per exemple «SURB-002A», «SUCS-U-19B» o «SUNC-01»). Encara no hi ha els perímetres de les unitats al plànol.",
    peu_credits: "Projecte independent · Dades del POUPSJL de Sant Julià de Lòria (text refós del 2021 i modificacions definitives fins al 2025, publicades al BOPA) i límits parroquials de l'IDE del Govern d'Andorra",
    ua_intro: '', avis_bopa: "L'únic text vàlid és el publicat oficialment al BOPA.",
    btn_fitxa_bopa: 'BOPA amb la fitxa (PDF)',
    planol_nota: 'Fitxa original escanejada (BOPA). Si una modificació l\'ha substituïda, és la de la modificació.',
    historic_nota: FASE };
  const nUA = ua.length;
  const titol = "POUPSJL Sant Julià de Lòria · Unitats d'actuació i normes";
  const desc = `Què diu el POUPSJL de Sant Julià de Lòria de cada una de les ${nUA} unitats i polígons d'actuació (SUCS-N, SUCS-U, SUNC, SURB), amb les fitxes i les normes consolidades.`;
  const glossari = [
    ["Unitat o polígon d'actuació", "L'àmbit en què el pla divideix el sòl per desenvolupar-lo. Cada unitat té una fitxa amb la superfície, l'edificabilitat, els usos i les condicions."],
    ['SUCS-N i SUCS-U', 'Sòl urbà consolidat de substitució, en un nucli (N) o en una urbanització (U).'],
    ['SUNC i SURB', 'Sòl urbà no consolidat i sòl urbanitzable: cal un pla parcial o especial abans d\'edificar.'],
    ['Cessió', "La part del terreny (el 10 % un cop exclosos els vials) que s'ha de donar al Comú quan es desenvolupa la unitat."],
    ["Coeficient brut d'edificabilitat", "Els metres quadrats de sostre que es poden construir per cada metre quadrat de la unitat."],
  ].map(([t, d]) => ({ t, d }));
  const data = { pool: [], cfg: { site_url: `${SITE}/${SLUG}`, normativa_pdf: '' }, T,
    blocs: encampData.blocs, params, claus, variants: {}, valors, arts, ua, convenis: [], glossari,
    mapa: { o, ua: mapaUa, n: 0, bb, nucli, cerca: `capes/cerca.json?v=${v8(cosCerca)}` }, capes,
    parroquia: { id: SLUG, nom: NOM, de: 'de Sant Julià de Lòria', pla: 'POUPSJL', informe: null, visor: null, font: null, titol, desc },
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
    .replace(/<a class="gran" href="esquema\.html">[\s\S]*?<\/a>/, '<a class="gran" href="cataleg">Catàleg<span>Edificis, espais i elements d\'interès històric, cultural o natural</span></a>')
    .replace(/<div class="pre">[\s\S]*?<\/div><\/main>/, `<div class="pre">${pre}</div></main>`);
  const llista = ua.map(u => `<li><a href="ua/${encodeURIComponent(u.id)}">${esc(u.n)}</a></li>`).join('');
  await writeFile(join(OUT, 'index.html'), pagina(titol, desc, '/', `<h1>El POUPSJL de Sant Julià de Lòria</h1><p>${esc(T.home_subtitol)}</p>
<h2>Unitats d'actuació</h2><ul>${llista}</ul><p><a href="/">Totes les parròquies</a></p>`));
  const dExp = "Filtra les unitats d'actuació del POUPSJL de Sant Julià de Lòria per classificació.";
  await writeFile(join(OUT, 'explora.html'), pagina('Explora el POUPSJL de Sant Julià de Lòria', dExp, '/explora',
    `<h1>Explora el pla</h1><p>${esc(dExp)}</p><p><a href="./">Tornar al cercador</a></p>`));
  await mkdir(join(OUT, 'ua'), { recursive: true });
  for (const u of ua) {
    const Pp = u.parts[0];
    const t = `${u.n} · Unitat d'actuació · POUPSJL Sant Julià de Lòria`;
    const d = `${u.n} (Sant Julià de Lòria): ${u.tf.toLowerCase()}${Pp.sup ? ', ' + Pp.sup + ' m²' : ''}. Què diu el POUPSJL.`.slice(0, 300);
    const cosU = `<p><a href="./">← Totes les unitats</a></p><h1>${esc(u.n)}</h1>
${Pp.av.map(a => `<p><em>${esc(a.x)}</em></p>`).join('')}
${Pp.res.map(r => `<p>${esc(r)}</p>`).join('')}
${Pp.pr.map(x => `<h2>${esc(x.et)}</h2><p>${esc(x.pl)}</p>`).join('\n')}
<p><img src="planols/${esc(u.id)}.webp" alt="Fitxa original de la unitat ${esc(u.n)}" width="600" loading="lazy"></p>`;
    await writeFile(join(OUT, 'ua', `${u.id}.html`), pagina(t, d, '/ua/' + encodeURIComponent(u.id), cosU));
  }

  // ---------------------------------------------------------------- el catàleg comunal (pàgina estàtica, sense l'aplicació)
  const CAT = existsSync(N('cataleg.json')) ? (await llegeix(N('cataleg.json'))).elements : [];
  if (CAT.length) {
    const ETQ = { adreca: 'Adreça', lloc: 'Poble o lloc', acces: 'Accés', epoca: 'Època', estil: 'Estil', estat: 'Estat de conservació' };
    const grups = [...new Set(CAT.map(e => e.grup))];
    const item = e => {
      const fx = e.fitxa ? Object.entries(ETQ).filter(([k]) => e.fitxa[k]).map(([k, et]) => `<dt>${esc(et)}</dt><dd>${esc(e.fitxa[k])}</dd>`).join('') : '';
      const mod = (e.historial || []).map(h => `<p class="cat-mod">${esc(h.nota)}</p>`).join('');
      const cap = `<span class="cat-codi">${esc(e.codi)}</span> ${esc(e.denominacio)} <small>(${esc(e.tipus.toLowerCase())})</small>`;
      return `<li data-t="${esc((e.codi + ' ' + e.denominacio + ' ' + (e.fitxa?.adreca || '') + ' ' + (e.fitxa?.lloc || '')).toLowerCase())}">` +
        (fx || mod ? `<details><summary>${cap}</summary>${mod}${fx ? `<dl>${fx}</dl>` : ''}</details>` : cap) + '</li>';
    };
    const cos = `<h1>Catàleg comunal</h1>
<p>Els edificis, espais i elements d'interès històric, monumental, cultural, natural o ambiental de Sant Julià de Lòria que protegeix
el POUPSJL: el catàleg del 2015 i les dues fàbriques de tabac que hi afegeix la modificació del 2025. ${CAT.length} elements.</p>
<p><input id="cat-q" type="search" placeholder="Busca per nom, codi o lloc (p. ex. «església», «Nagol», «C-3»)" aria-label="Buscar al catàleg"></p>
${grups.map(g => { const els = CAT.filter(e => e.grup === g);
  return `<section class="cat-cl"><h2>${esc(g)} <small>(${els.length})</small></h2><p class="cat-prot">${esc(els[0].proteccio || '')}</p><ul class="cat">${els.map(item).join('')}</ul></section>`; }).join('\n')}
<p class="cat-peu">Font: catàleg comunal del POUPSJL (document e, BOPA núm. 83 del 9-12-2015, llegit per OCR) i decret del 25-6-2025 (BOPA núm. 80). L'únic text vàlid és el publicat al BOPA.</p>
<style>.cat{list-style:none;padding:0;margin:0 0 1.5em}.cat li{padding:.45em 0;border-bottom:1px solid #e6e9ee}.cat summary{cursor:pointer}
.cat-codi{display:inline-block;min-width:4.5em;font:600 .85em/1.4 ui-monospace,monospace;color:#3B5B8C}.cat dl{display:grid;grid-template-columns:minmax(8em,14em) 1fr;gap:.3em 1em;margin:.6em 0 .4em 1em;font-size:.93em}
.cat dt{color:#5b6573}.cat dd{margin:0}.cat-mod{margin:.5em 0 0 1em;padding:.4em .7em;background:#fdf3e3;border-left:3px solid #d08a1c;font-size:.92em}
.cat-prot{color:#4a5360;font-size:.93em;margin:.2em 0 .6em}.cat-cl h2 small,.cat small{color:#7a8492;font-weight:400}#cat-q{width:100%;max-width:34em;padding:.6em .8em;font-size:1em;border:1px solid #c9d0d9;border-radius:8px}
.cat-peu{color:#7a8492;font-size:.9em}.cat-pag{padding:1.5em 0 3em;line-height:1.5}.cat-pag h1{font-size:2em;margin:.2em 0 .5em}.cat-pag h2{margin:1.2em 0 .4em}.cat-pag p{margin:.6em 0}@media(max-width:640px){.cat dl{grid-template-columns:1fr}}</style>
<script>(function(){const q=document.getElementById('cat-q');q.addEventListener('input',()=>{const v=q.value.trim().toLowerCase();
for(const s of document.querySelectorAll('.cat-cl')){let n=0;for(const li of s.querySelectorAll('li')){const ok=!v||li.dataset.t.includes(v);li.hidden=!ok;if(ok)n++;}s.hidden=!n;}});})();</script>`;
    const dC = `El catàleg comunal del POUPSJL de Sant Julià de Lòria: ${CAT.length} edificis, espais i elements protegits (monuments, zones arqueològiques, edificis i elements urbans).`;
    const h = pagina('Catàleg comunal · POUPSJL Sant Julià de Lòria', dC, '/cataleg', cos)
      .replace(/<script id="dades" type="application\/json">[\s\S]*?<\/script>/, '')
      .replace(/<script src="app\.js[^"]*"><\/script>/, '')
      .replace('<div class="pre">', '<div class="cat-pag">');
    await writeFile(join(OUT, 'cataleg.html'), h);
  }
  const url = c => `<url><loc>${SITE}/${SLUG}${c}</loc></url>`;
  await writeFile(join(OUT, 'sitemap.xml'), `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${[url('/'), url('/explora'), url('/cataleg'), ...ua.map(u => url('/ua/' + encodeURIComponent(u.id)))].join('\n')}
</urlset>
`);
  return { id: SLUG, nom: NOM, unitats: nUA, dibuixades: 0, parcelles: 0 };
}
