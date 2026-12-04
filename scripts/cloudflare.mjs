// Munta la web d'urbacad.ad (Cloudflare) a dist/:
//   dist/              la portada d'Urbacad: totes les parròquies
//   dist/encamp/       el POUP d'Encamp, el mateix que es publica a poupencamp.site
//
// S'executa després de build-data.mjs generat amb SITE_URL=https://urbacad.ad/encamp
// (npm run build:cf ho fa tot). public/ queda com sempre per a Vercel; aquí només es copia
// i s'hi canvia la marca. Cloudflare serveix els fitxers tal com són (wrangler.jsonc):
// /encamp/ua/X dona ua/X.html, i les redireccions i capçaleres van a _redirects i _headers.
import { cp, mkdir, readFile, writeFile, readdir, stat, rm } from 'node:fs/promises';
import { join } from 'node:path';
import { PARROQUIES, generaParroquia } from './parroquies.mjs';
import { generaCanillo } from './canillo/build.mjs';
import { generaOrdino } from './ordino/build.mjs';
import { generaMassana } from './massana/build.mjs';
import { generaAndorraLaVella } from './andorra-la-vella/build.mjs';
import { generaEscaldes } from './escaldes/build.mjs';
import { generaSantJulia } from './sant-julia/build.mjs';
import { PARRS, TE, aplicaActivacio, TONS as TONS_LLISTA, navGlobal, NAV_CSS, BAR_CSS, mapaAndorra, MAPA_CSS, MAPA_JS, CONTACTE_HTML, CONTACTE_CSS, CONTACTE_JS } from './portada.mjs';

const ARREL = new URL('..', import.meta.url).pathname;
const PUB = join(ARREL, 'public'), DIST = join(ARREL, 'dist'), ENC = join(DIST, 'encamp');
const MARCA = join(ARREL, 'static/urbacad');
const SITE = 'https://urbacad.ad';
// Cloudflare Web Analytics: urbacad.ad té el seu propi lloc (el de poupencamp.site és un altre)
const BEACON_VELL = '50c212e29eb14acda169a855d994416b', BEACON = '17116da1c55144a0851003045ac1b36f';
const MAX = 25 * 1024 * 1024;        // Cloudflare no serveix fitxers de més de 25 MiB
const VELL = 'https://www.poupencamp.site';

// què es publica de cada parròquia (data/activacio.json, es canvia des de /admin/parroquies)
const ACT = aplicaActivacio(JSON.parse(await readFile(join(ARREL, 'data', 'activacio.json'), 'utf8')).parroquies);

const html = await readFile(join(PUB, 'index.html'), 'utf8');
if (!html.includes('<base href="/encamp/">'))
  throw new Error('public/ no està generat per a /encamp: cal SITE_URL=https://urbacad.ad/encamp node scripts/build-data.mjs');

await rm(DIST, { recursive: true, force: true });
await mkdir(ENC, { recursive: true });

// 1. Encamp: tot public/, menys el que només té sentit a l'arrel d'un domini
const fora = new Set(['robots.txt']);
const grans = [];
await cp(PUB, ENC, { recursive: true, filter: async src => {
  const nom = src.slice(PUB.length + 1);
  if (fora.has(nom) || /^google[^/]*\.html$/.test(nom)) return false;
  const s = await stat(src);
  if (s.isFile() && s.size > MAX) { grans.push(nom); return false; }
  return true;
} });

// 2. la marca: la capçalera diu «Urbacad · Encamp», el menú porta a totes les parròquies
const simbol = (await readFile(join(MARCA, 'simbol.svg'), 'utf8'))
  .replace('<svg ', '<svg class="logo-u" aria-hidden="true" ');
const estil = '<style>.brand .logo-u{height:26px;width:auto;flex:none;margin-right:5px;align-self:center}</style>';
const marca = h => h
  .replaceAll(BEACON_VELL, BEACON)
  .replace(/<a class="brand" href="\.\/">[\s\S]*?<\/a>/, `<a class="brand" href="./">${simbol}<span>Urbacad <small>Encamp</small></span></a>`)
  .replace('<h2>Anar a</h2>', `<h2>Anar a</h2>
    <a class="gran" href="/">Totes les parròquies<span>Urbacad: urbanisme i cadastre d'Andorra</span></a>`)
  .replace('<b>POUP Encamp</b>', '<b>Urbacad · Encamp</b>')
  .replace('<meta property="og:site_name" content="POUP Encamp">', '<meta property="og:site_name" content="Urbacad">')
  .replace('</head>', estil + '\n</head>');
let n = 0;
async function recorre(dir) {
  for (const e of await readdir(dir, { withFileTypes: true })) {
    const p = join(dir, e.name);
    if (e.isDirectory()) { if (!/^(fitxes|planols|capes|figures|colors|annex04)$/.test(e.name)) await recorre(p); }
    else if (e.name.endsWith('.html')) {
      const h = await readFile(p, 'utf8'), m = marca(h);
      if (m !== h) { await writeFile(p, m); n++; }
    }
  }
}
await recorre(ENC);
// Encamp duia les icones velles de public/: les de la marca, com a la resta de la web
for (const f of ['favicon.svg', 'favicon-32.png', 'apple-touch-icon.png']) await cp(join(MARCA, f), join(ENC, f));

// 3. la portada d'Urbacad
for (const f of ['favicon.svg', 'favicon-32.png', 'apple-touch-icon.png', 'og.jpg', 'favicon.ico', 'icon-192.png', 'icon-512.png'])
  await cp(join(MARCA, f), join(DIST, f));
// el manifest: la icona que fan servir Google (resultats de cerca) i els mòbils
await writeFile(join(DIST, 'site.webmanifest'), JSON.stringify({ name: 'Urbacad', short_name: 'Urbacad', start_url: '/', display: 'browser',
  icons: [{ src: '/icon-192.png', sizes: '192x192', type: 'image/png' }, { src: '/icon-512.png', sizes: '512x512', type: 'image/png' }] }));
await cp(join(MARCA, 'simbol.svg'), join(DIST, 'urbacad.svg'));
// el logo sencer, amb el nom encavalcat al dibuix: els colors del text van per classe, per al mode fosc
const logo = (await readFile(join(MARCA, 'logo.svg'), 'utf8'))
  .replace('<path fill="#0b2a57" ', '<path class="l-urba" fill="#0b2a57" ')
  .replace('<path fill="#5e6063" ', '<path class="l-lema" fill="#5e6063" ');
const dades = JSON.parse(await readFile(join(PUB, 'data.json'), 'utf8'));
const nUA = (dades.ua || dades.unitats || []).length || 397;
// 3b. les parròquies que de moment només tenen el cadastre (scripts/parroquies.mjs)
const plantilla = await readFile(join(ENC, 'index.html'), 'utf8');
const fets = {};
for (const P of PARROQUIES.filter(P => !['ordino', 'massana', 'andorra-la-vella'].includes(P.id))) {   // aquestes ja tenen el POUP (scripts/<id>/build.mjs)
  const r = await generaParroquia(P, { ARREL, DIST, SITE, plantilla, encampData: dades,
    appFitxers: [join(PUB, 'app.js'), join(PUB, 'app.css'), ...['favicon.svg', 'favicon-32.png', 'apple-touch-icon.png'].map(f => join(MARCA, f))] });
  fets[P.nom] = r;
  console.log(`  ${P.nom}: ${r.parcelles} parcel·les i ${r.edificis} edificis`);
}
// 3c. Canillo: el POUPC sencer (scripts/canillo/build.mjs)
const can = await generaCanillo({ ARREL, DIST, SITE, plantilla, encampData: dades,
  appFitxers: [join(PUB, 'app.js'), join(PUB, 'app.css'), ...['favicon.svg', 'favicon-32.png', 'apple-touch-icon.png'].map(f => join(MARCA, f))] });
fets.Canillo = can;
console.log(`  Canillo: ${can.unitats} unitats d'actuació, ${can.dibuixades} amb perímetre`);
// 3d. Ordino: el POUP (revisió excepcional del 2025) amb el cadastre del Comú (scripts/ordino/build.mjs)
const ord = await generaOrdino({ ARREL, DIST, SITE, plantilla, encampData: dades,
  appFitxers: [join(PUB, 'app.js'), join(PUB, 'app.css'), ...['favicon.svg', 'favicon-32.png', 'apple-touch-icon.png'].map(f => join(MARCA, f))] });
fets.Ordino = ord;
// 3d bis. la Massana: la 2a revisió del POUP (aprovació provisional, en tràmit) amb el cadastre del Comú (scripts/massana/build.mjs)
const mas = await generaMassana({ ARREL, DIST, SITE, plantilla, encampData: dades,
  appFitxers: [join(PUB, 'app.js'), join(PUB, 'app.css'), ...['favicon.svg', 'favicon-32.png', 'apple-touch-icon.png'].map(f => join(MARCA, f))] });
fets['La Massana'] = mas;
console.log(`  La Massana: ${mas.unitats} unitats d'actuació (POUP en tràmit), ${mas.parcelles} parcel·les`);
// 3d ter. Andorra la Vella: el POUP (volums 3a, 3b i 4) amb el cadastre del Comú (scripts/andorra-la-vella/build.mjs)
const alv = await generaAndorraLaVella({ ARREL, DIST, SITE, plantilla, encampData: dades,
  appFitxers: [join(PUB, 'app.js'), join(PUB, 'app.css'), ...['favicon.svg', 'favicon-32.png', 'apple-touch-icon.png'].map(f => join(MARCA, f))] });
fets['Andorra la Vella'] = alv;
console.log(`  Andorra la Vella: ${alv.unitats} unitats d'actuació, ${alv.parcelles} parcel·les`);
// 3d quater. Escaldes-Engordany: el POUPEE consolidat (modificacions I a IX), sense cadastre (scripts/escaldes/build.mjs)
const esc_ = await generaEscaldes({ ARREL, DIST, SITE, plantilla, encampData: dades,
  appFitxers: [join(PUB, 'app.js'), join(PUB, 'app.css'), ...['favicon.svg', 'favicon-32.png', 'apple-touch-icon.png'].map(f => join(MARCA, f))] });
fets['Escaldes-Engordany'] = esc_;
console.log(`  Escaldes-Engordany: ${esc_.unitats} unitats d'actuació, ${esc_.dibuixades} amb perímetre (sense cadastre)`);
// 3d quinquies. Sant Julià de Lòria: el POUPSJL consolidat (text refós del 2021 i modificacions fins al 2025), sense cadastre
const sjl = await generaSantJulia({ ARREL, DIST, SITE, plantilla, encampData: dades,
  appFitxers: [join(PUB, 'app.js'), join(PUB, 'app.css'), ...['favicon.svg', 'favicon-32.png', 'apple-touch-icon.png'].map(f => join(MARCA, f))] });
fets['Sant Julià de Lòria'] = sjl;
console.log(`  Sant Julià de Lòria: ${sjl.unitats} unitats d'actuació (sense cadastre ni perímetres)`);
console.log(`  Ordino: ${ord.unitats} unitats d'actuació, ${ord.dibuixades} amb perímetre`);
// 3d sexies. l'activació: el que s'ha apagat des de /admin/parroquies no es publica. Sense pàgines a dist/, les adreces
//    responen 404 (404.html, amb noindex) i no surten als menús, a la portada ni als sitemaps: els cercadors les treuen de
//    l'índex sense que la resta de la web en surti perjudicada (no hi queda cap enllaç trencat).
const NOMS_PQ = Object.fromEntries(PARRS.map(p => [p[0], p[1]]));
for (const [pq, a] of Object.entries(ACT)) {
  const D = join(DIST, pq);
  try { await stat(D); } catch { continue; }
  if (!a.poup && !a.cadastre) {
    await rm(D, { recursive: true, force: true });
    for (const k of Object.keys(fets)) if (fets[k].id === pq) delete fets[k];
    console.log(`  ${NOMS_PQ[pq]}: desactivada (no es publica)`);
    continue;
  }
  const dj = join(D, 'data.json');
  const d = JSON.parse(await readFile(dj, 'utf8'));
  if (!a.cadastre && (d.capes || []).some(c => /^(parcelles|edificis|codis)$/.test(c.i))) {
    d.capes = d.capes.filter(c => !/^(parcelles|edificis|codis)$/.test(c.i));
    await writeFile(join(D, 'capes', 'cerca-buida.json'), '[]');
    if (d.mapa) d.mapa.cerca = 'capes/cerca-buida.json';
    if (d.T) d.T.cerca_placeholder = "Unitat d'actuació";
    console.log(`  ${NOMS_PQ[pq]}: sense el cadastre`);
  }
  if (!a.poup && (d.ua || []).length) {
    // només el cadastre: fora les unitats, les fitxes, les normes i les pàgines que en depenen
    d.ua = []; d.arts = {}; d.claus = {}; d.valors = {}; d.convenis = [];
    if (d.mapa) {
      // sense unitats el plànol s'encaixa amb mapa.bb: es calcula amb les unitats abans de treure-les
      if (!d.mapa.bb) { let b = [Infinity, Infinity, -Infinity, -Infinity];
        for (const ps of Object.values(d.mapa.ua || {})) for (const q of ps) { let x = 0, y = 0;
          for (let i = 0; i < q.length; i += 2) { x += q[i]; y += q[i + 1]; b = [Math.min(b[0], x), Math.min(b[1], y), Math.max(b[2], x), Math.max(b[3], y)]; } }
        if (isFinite(b[0])) d.mapa.bb = b; }
      d.mapa.ua = {}; d.mapa.n = 0; }
    if (d.T) Object.assign(d.T, { home_titol: `El cadastre ${d.parroquia?.de || 'de ' + NOMS_PQ[pq]}`,
      home_subtitol: 'Consulta les parcel·les i els edificis del cadastre del comú sobre el plànol.',
      cerca_placeholder: 'Codi de parcel·la, referència cadastral o adreça', cerca_ajuda: 'Busca una parcel·la o un edifici pel codi o la referència cadastral, o clica-la al plànol.' });
    for (const f of ['ua', 'fitxes', 'planols', 'figures', 'annex04', 'explora.html', 'esquema.html', 'cataleg.html', 'normes.pdf'])
      await rm(join(D, f), { recursive: true, force: true });
    const ih = join(D, 'index.html');
    let h = await readFile(ih, 'utf8');
    h = h.replace(/<a class="gran" href="(?:explora|esquema\.html|cataleg)">[\s\S]*?<\/a>/g, '')
      .replace(/<a href="ua\/[^"]*">([^<]*)<\/a>/g, '$1').replace(/<a href="explora[^"]*">[^<]*<\/a>/g, '');
    await writeFile(ih, h);
    await writeFile(join(D, 'sitemap.xml'), `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url><loc>${SITE}/${pq}/</loc></url>
</urlset>
`);
    console.log(`  ${NOMS_PQ[pq]}: sense el POUP (només el cadastre)`);
  }
  await writeFile(dj, JSON.stringify(d));
}
const cad = n => fets[n] ? [`/${fets[n].id}/`, `Cadastre · ${fets[n].parcelles.toLocaleString('ca')} parcel·les`] : [];
// 3e. el plànol d'Andorra de la portada (scripts/portada.mjs, dades de scripts/mapa-andorra.py)
const svgAndorra = mapaAndorra(JSON.parse(await readFile(join(ARREL, 'data/andorra/mapa.json'), 'utf8')));
const marcaNav = `<a class="gn-marca" href="/">${simbol.replace('class="logo-u"', 'class="gn-logo"')}<span>Urbacad</span></a>`;
const PARR = [
  ['Canillo', '/canillo/', `POUPC (text refós 2026) · ${can.unitats} unitats d'actuació`], ['Encamp', '/encamp/', `POUPE 2019 · ${nUA} unitats d'actuació`], ['Ordino', '/ordino/', `POUP 2025 · ${ord.unitats} unitats d'actuació`],
  ['La Massana', '/massana/', `POUP en tràmit (2a revisió) · ${mas.unitats} unitats d'actuació`], ['Andorra la Vella', '/andorra-la-vella/', `POUP · ${alv.unitats} unitats d'actuació`],
  ['Escaldes-Engordany', '/escaldes/', `POUPEE · ${esc_.unitats} unitats d'actuació`], ['Sant Julià de Lòria', '/sant-julia/', `POUPSJL · ${sjl.unitats} unitats d'actuació`]];
const PEU = `<footer>
  <p><strong>Web independent, feta a títol particular. No és una web oficial ni té cap valor administratiu: no substitueix
  cap certificat urbanístic ni cap consulta oficial. Pot contenir errors i no s'assumeix cap responsabilitat per l'ús que se'n faci.</strong></p>
  <p>Dades dels plans d'ordenació i urbanisme parroquials publicats al BOPA, dels cadastres dels comuns i de l'IDE del Govern d'Andorra
  (límits parroquials i nuclis). <a href="/contacte/">Contacte</a></p>
  <p class="autor"><svg viewBox="0 0 64 64" width="18" height="18" role="img" aria-label="JB">
    <circle cx="32" cy="32" r="32" fill="#f2b84b"/><text x="32" y="33" text-anchor="middle" dominant-baseline="central"
    font-family="Arial,Helvetica,sans-serif" font-weight="800" font-size="30" letter-spacing="-1" fill="#1a1405">JB</text></svg></p>
</footer>`;
const DESC = "Urbacad: el pla urbanístic (POUP) i el cadastre de les parròquies d'Andorra, en llenguatge planer. " +
  "Què diu el pla de cada unitat d'actuació i parcel·la, amb el plànol, les fitxes i la norma.";
await writeFile(join(DIST, 'index.html'), `<!doctype html>
<html lang="ca">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Urbacad · Urbanisme i cadastre d'Andorra: el POUP de cada parròquia</title>
<meta name="description" content="${DESC}">
<link rel="canonical" href="${SITE}/">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Urbacad">
<meta property="og:locale" content="ca_AD">
<meta property="og:title" content="Urbacad · Urbanisme i cadastre d'Andorra">
<meta property="og:description" content="${DESC}">
<meta property="og:url" content="${SITE}/">
<meta property="og:image" content="${SITE}/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{"token": "${BEACON}"}'></script>
<script type="application/ld+json">${JSON.stringify({ '@context': 'https://schema.org', '@type': 'WebSite', name: 'Urbacad',
  url: SITE + '/', inLanguage: 'ca', description: DESC }).replace(/</g, '\\u003c')}</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:opsz,wght@14..32,400..700&display=swap">
<style>
:root{--ground:#F6F8FA;--paper:#FFFFFF;--ink:#0D1B33;--ink-2:#4A5568;--ink-3:#7A8494;--line:#E1E6EC;
  --blau:#1F71B8;--cian:#1FB9D7;--blau-s:#E6F1FA;--blau-f:#1F5FAF;
  --gn-paper:var(--paper);--gn-line:var(--line);--gn-ink:var(--ink);--gn-ink3:var(--ink-3);--gn-hover:var(--blau-s);--gn-blau:var(--blau)}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--ground:#0E1420;--paper:#161E2C;--ink:#E8EDF5;
  --ink-2:#B3BCCB;--ink-3:#8590A2;--line:#273246;--blau:#7DB8EC;--cian:#5FD3EA;--blau-s:#15263B;--blau-f:#2F6FBF}}
:root[data-theme="dark"]{--ground:#0E1420;--paper:#161E2C;--ink:#E8EDF5;--ink-2:#B3BCCB;--ink-3:#8590A2;--line:#273246;
  --blau:#7DB8EC;--cian:#5FD3EA;--blau-s:#15263B;--blau-f:#2F6FBF}
*{box-sizing:border-box;margin:0}
body{background:var(--ground);color:var(--ink);font:16px/1.55 Inter,-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif}
.wrap{max-width:1040px;margin:0 auto;padding:0 16px}
.wrap{max-width:1240px}
.barra{position:sticky;top:0;z-index:50;background:color-mix(in srgb,var(--ground) 88%,transparent);backdrop-filter:blur(10px);
  -webkit-backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.heroi{display:grid;grid-template-columns:minmax(260px,330px) 1fr;gap:20px 44px;align-items:center;padding:28px 0 10px;
  grid-template-areas:"t m"}
.heroi-t{grid-area:t}.heroi .and{grid-area:m}
.lleg{list-style:none;padding:0;margin:22px 0 0;display:grid;gap:8px;font-size:14px;color:var(--ink-2)}
.lleg i{display:inline-block;width:14px;height:14px;border-radius:4px;margin-right:10px;vertical-align:-2px}
.logo{margin:0 0 16px;line-height:0}
.logo svg{width:min(330px,100%);height:auto}
@media (max-width:860px){.heroi{grid-template-columns:1fr;grid-template-areas:"t" "m";padding-top:22px}
  .lleg{display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:14px}}
.pagina{padding:40px 0 10px;max-width:760px}
.pagina h1{font-size:34px;letter-spacing:-.02em;margin-bottom:10px}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .l-urba{fill:#E8EDF5}:root:not([data-theme="light"]) .l-lema{fill:#B3BCCB}}
:root[data-theme="dark"] .l-urba{fill:#E8EDF5}:root[data-theme="dark"] .l-lema{fill:#B3BCCB}
.intro{font-size:18px;color:var(--ink-2);max-width:60ch}
h2{font-size:13px;text-transform:uppercase;letter-spacing:.08em;color:var(--ink-3);margin:28px 0 12px}
.parr{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px}
.heroi .parr{grid-template-columns:1fr}
@media (max-width:860px){.heroi .parr{grid-template-columns:repeat(auto-fill,minmax(230px,1fr))}}
.parr li>*{padding:13px 16px!important}
.parr i{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:8px;vertical-align:0}
.parr li>*{display:block;height:100%;padding:16px 18px;border:1px solid var(--line);border-radius:14px;background:var(--paper);
  text-decoration:none;color:inherit}
.parr b{display:block;font-size:18px;letter-spacing:-.01em}
.parr span{font-size:13.5px;color:var(--ink-3)}
.parr a{border-color:var(--blau);box-shadow:0 1px 2px rgba(13,27,51,.05),0 12px 26px -16px rgba(31,113,184,.5)}
.parr a b{color:var(--blau)}
.parr a span{color:var(--ink-2)}
.parr a:hover{background:var(--blau-s)}
.parr div{opacity:.72}
${NAV_CSS}
${BAR_CSS}
${MAPA_CSS}
${CONTACTE_CSS}
footer{margin:56px 0 48px;padding-top:16px;border-top:1px solid var(--line);font-size:12.5px;color:var(--ink-3)}
footer p{margin:0 0 6px;max-width:80ch}
footer .autor{margin-top:18px;line-height:0}
@media (max-width:560px){.intro{font-size:16.5px}header{padding-top:28px}}
</style>
</head>
<body>
<header class="barra"><div class="wrap">${navGlobal('inici', { marca: marcaNav })}</div></header>
<div class="wrap">
<main class="heroi">
  <div class="heroi-t">
    <h1 class="logo">${logo}<span class="vh">Urbacad · Andorra: urbanisme i cadastre</span></h1>
    <p class="intro">El pla urbanístic de cada parròquia (el POUP) i el cadastre, junts i en llenguatge planer.
    Clica una parròquia per veure-la sencera, o el nom d'un poble per anar-hi directament.</p>
    <ul class="lleg">
${[['poup', 'POUP i cadastre', TONS_LLISTA.encamp], ['nomespoup', 'POUP (sense cadastre)', '#6FA0DA'], ['cadastre', 'Cadastre', '#9CC0E8'], [null, 'Pròximament', '#D3E3F5']]
  .filter(([e]) => PARRS.some(p => e === 'poup' ? ['poup', 'tramit'].includes(p[2]) : e === 'nomespoup' ? ['nomespoup', 'tramitsol'].includes(p[2]) : p[2] === e))
  .map(([, t, c]) => `      <li><i style="background:${c}"></i>${t}</li>`).join('\n')}
    </ul>
  </div>
  <div class="and">${svgAndorra}<div class="and-tip"></div></div>
</main>
${PEU}
</div>
<div class="and-vel"></div>
<script>${MAPA_JS()}</script>
</body>
</html>
`);

// 3f. contacte: la mateixa capçalera i estil que la portada; el formulari envia a /api/contacte (src/worker.mjs)
{
  const port = await readFile(join(DIST, 'index.html'), 'utf8');
  const cap = port.slice(0, port.indexOf('<body>'))
    .replace(/<title>[^<]*<\/title>/, '<title>Contacte · Urbacad</title>')
    .replace(/<meta name="description" content="[^"]*">/, '<meta name="description" content="Escriu a Urbacad: dubtes sobre les dades, errors, suggeriments o col·laboracions.">')
    .replace(`<link rel="canonical" href="${SITE}/">`, `<link rel="canonical" href="${SITE}/contacte/">`)
    .replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>\n/, '');
  await mkdir(join(DIST, 'contacte'), { recursive: true });
  await writeFile(join(DIST, 'contacte', 'index.html'), `${cap}<body>
<header class="barra"><div class="wrap">${navGlobal('contacte', { marca: marcaNav })}</div></header>
<div class="wrap"><main class="pagina">${CONTACTE_HTML}</main>
${PEU}
</div>
<script>${CONTACTE_JS}</script>
</body>
</html>
`);
}

await writeFile(join(DIST, '404.html'), `<!doctype html><html lang="ca"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>No trobat · Urbacad</title>
<link rel="icon" href="/favicon.svg" type="image/svg+xml"><meta name="robots" content="noindex">
<style>body{margin:0;background:#F6F8FA;color:#0D1B33;font:16px/1.5 -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif}
main{max-width:640px;margin:0 auto;padding:64px 16px}a{color:#1F71B8}</style></head>
<body><main><h1>Aquesta pàgina no existeix</h1><p>Potser l'adreça és antiga o té un error.</p>
<p><a href="/">Urbacad: totes les parròquies</a></p></main></body></html>
`);

// 3b. administració: les eines internes es mouen a /admin/, que protegeix Cloudflare Access
//     (Zero Trust: només hi entren els correus autoritzats, amb el seu inici de sessió i 2FA).
//     A les carpetes públiques no en queda cap còpia.
const ADMIN = [
  ['encamp/recintes.html', 'encamp', 'Encamp · recintes del plànol', 'Assignar els recintes del plànol a les unitats d\'actuació del POUPE.'],
  ['canillo/recintes.html', 'canillo', 'Canillo · revisió dels perímetres', 'Validar els perímetres de les UA del POUPC dibuixats des dels plànols.'],
  ['ordino/recintes.html', 'ordino', 'Ordino · revisió dels perímetres', 'Validar els perímetres de les UA del POUP d\'Ordino dibuixats des dels plànols de les fitxes.'],
  ['ordino/editor.html', 'ordino', 'Ordino · editor de perímetres', 'Redibuixar a mà el perímetre de les UA que surten malament, amb el plànol de la fitxa al costat.'],
  ['ordino/encaix.html', 'ordino', 'Ordino · encaix sobre l\'ortofoto', 'Arrossegar unes quantes UA fins que quadrin amb l\'ortofoto: la desviació mesurada corregeix les UA.'],
  ['canillo/editor.html', 'canillo', 'Canillo · editor de perímetres', 'Redibuixar a mà el perímetre de les UA que surten malament (vèrtexs, peces noves), amb el plànol de la fitxa al costat.'],
  ['encamp/editor-taules.html', 'encamp', 'Encamp · editor de les taules', 'Editar els textos de la web i la normativa (claus, paràmetres, unitats, plans parcials, convenis…) i desar-los al repositori.'],
  ['canillo/encaix.html', 'canillo', 'Canillo · encaix sobre l\'ortofoto', 'Arrossegar unes quantes UA fins que quadrin amb l\'ortofoto: la desviació mesurada corregeix les UA i el cadastre.'],
];
const NOM_PARR = { encamp: 'Encamp', canillo: 'Canillo', ordino: 'Ordino' };
await mkdir(join(DIST, 'admin'), { recursive: true });
await mkdir(join(DIST, 'encamp'), { recursive: true });
await cp(join(ARREL, 'src', 'editor-taules.html'), join(DIST, 'encamp', 'editor-taules.html'));   // l'editor de les taules d'Encamp
for (const [orig, par] of ADMIN) {
  let html;
  try { html = await readFile(join(DIST, orig), 'utf8'); } catch { console.warn(`  admin: ${orig} no hi és (parròquia desactivada?)`); continue; }
  // els enllaços relatius (plànols, fitxes, ua/…) continuen apuntant a la parròquia
  if (!/<base\s/i.test(html)) html = html.replace(/<head>/i, `<head>\n<base href="/${par}/">`);
  html = html.replace(/<meta name="robots"[^>]*>/gi, '').replace(/<head>/i, '<head>\n<meta name="robots" content="noindex,nofollow">');
  // barra de navegació: tornar a la web, a l'índex d'administració i a les altres eines de la parròquia.
  // És una franja de 34 px al capdamunt; les eines que ocupen tota l'alçada la descompten.
  const aqui = orig.replace(/\.html$/, '');
  const germanes = ADMIN.filter(e => e[1] === par).map(([o, , t]) => { const u = o.replace(/\.html$/, '');
    return `<a href="/admin/${u}"${u === aqui ? ' aria-current="page"' : ''}>${t.split(' · ')[1]}</a>`; }).join('');
  const nav = `<nav class="adm-nav" aria-label="Administració"><a href="/">← Urbacad</a><a href="/admin/">Administració</a>`
    + `<a href="/${par}/">${NOM_PARR[par]} (web)</a><span></span>${germanes}</nav>`;
  const css = `<style>.adm-nav{height:34px;box-sizing:border-box;display:flex;align-items:center;gap:4px;padding:0 10px;overflow-x:auto;white-space:nowrap;
background:#0D1B33;color:#fff;font:500 13px/1 -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;position:relative;z-index:1000}
.adm-nav a{color:#C9D6E8;text-decoration:none;padding:6px 9px;border-radius:7px}.adm-nav a:hover{background:#22324F;color:#fff}
.adm-nav a[aria-current]{background:#2E4A75;color:#fff}.adm-nav span{flex:0 0 1px;height:18px;background:#3A4A66;margin:0 6px}</style>`;
  html = html.replace(/calc\(100vh - /g, 'calc(100vh - 34px - ').replace(/<\/head>/i, css + '\n</head>').replace(/<body([^>]*)>/i, `<body$1>\n${nav}`);
  await mkdir(join(DIST, 'admin', par), { recursive: true });
  await writeFile(join(DIST, 'admin', par, orig.split('/').pop()), html);
  await rm(join(DIST, orig));
}
await writeFile(join(DIST, 'admin', 'index.html'), `<!doctype html><html lang="ca"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Administració · Urbacad</title>
<meta name="robots" content="noindex,nofollow"><link rel="icon" href="/favicon.svg" type="image/svg+xml">
<style>:root{--fons:#F6F8FA;--text:#0D1B33;--card:#fff;--vora:#DDE3EA;--link:#1F71B8;--suau:#5B6B80}
@media (prefers-color-scheme:dark){:root{--fons:#0E141B;--text:#E6EDF5;--card:#151D26;--vora:#2A3542;--link:#6CB2F0;--suau:#9AA8B8}}
body{margin:0;background:var(--fons);color:var(--text);font:16px/1.5 -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif}
main{max-width:720px;margin:0 auto;padding:48px 16px}a{color:var(--link)}
ul{list-style:none;padding:0;display:grid;gap:12px}li{background:var(--card);border:1px solid var(--vora);border-radius:10px;padding:16px}
li a{font-weight:600;text-decoration:none}li p{margin:4px 0 0;color:var(--suau);font-size:14px}
h2{font-size:19px;margin:28px 0 10px;display:flex;align-items:baseline;gap:12px}h2 .web{font-size:14px;font-weight:500}main{padding-top:24px}
.adm-nav{height:34px;display:flex;align-items:center;gap:4px;padding:0 10px;overflow-x:auto;white-space:nowrap;background:#0D1B33;font:500 13px/1 -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif}
.adm-nav a{color:#C9D6E8;text-decoration:none;padding:6px 9px;border-radius:7px}.adm-nav a:hover{background:#22324F;color:#fff}
.adm-nav a[aria-current]{background:#2E4A75;color:#fff}.adm-nav span{flex:0 0 1px;height:18px;background:#3A4A66;margin:0 6px}</style></head>
<body><nav class="adm-nav" aria-label="Administració"><a href="/">← Urbacad</a><a href="/admin/" aria-current="page">Administració</a><span></span>${Object.entries(NOM_PARR).map(([p, n]) => `<a href="/${p}/">${n}</a>`).join('')}</nav><main><h1>Administració</h1><p style="color:var(--suau)">Eines internes d'Urbacad. Accés restringit.</p>
<h2>Tota la web</h2><ul><li><a href="/admin/parroquies/">Parròquies publicades</a><p>Activar o desactivar el POUP i el cadastre de cada parròquia.</p></li></ul>
${Object.entries(NOM_PARR).map(([par, nom]) => `<h2>${nom} <a class="web" href="/${par}/">web pública →</a></h2>
<ul>${ADMIN.filter(e => e[1] === par).map(([orig, , t, d]) => `<li><a href="/admin/${orig.replace(/\.html$/, '')}">${t.split(' · ')[1].replace(/^./, c => c.toUpperCase())}</a><p>${d}</p></li>`).join('')}</ul>`).join('\n')}
</main></body></html>
`);

// 3b bis. /admin/parroquies: activar o desactivar el POUP i el cadastre de cada parròquia (desa data/activacio.json al
//    repositori a través del worker; Cloudflare torna a muntar la web i el canvi es veu en uns minuts)
{
  const files = PARRS.map(([id, nom]) => ({ id, nom, te: TE(id) }));
  await mkdir(join(DIST, 'admin', 'parroquies'), { recursive: true });
  await writeFile(join(DIST, 'admin', 'parroquies', 'index.html'), `<!doctype html><html lang="ca"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Parròquies publicades · Administració · Urbacad</title>
<meta name="robots" content="noindex,nofollow"><link rel="icon" href="/favicon.svg" type="image/svg+xml">
<style>:root{--fons:#F6F8FA;--text:#0D1B33;--card:#fff;--vora:#DDE3EA;--link:#1F71B8;--suau:#5B6B80;--ok:#1d7a46}
@media (prefers-color-scheme:dark){:root{--fons:#0E141B;--text:#E6EDF5;--card:#151D26;--vora:#2A3542;--link:#6CB2F0;--suau:#9AA8B8;--ok:#5fc48c}}
body{margin:0;background:var(--fons);color:var(--text);font:16px/1.5 -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif}
main{max-width:760px;margin:0 auto;padding:24px 16px 48px}a{color:var(--link)}p.s{color:var(--suau);font-size:14.5px}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--vora);border-radius:10px;overflow:hidden;margin:18px 0}
th,td{padding:12px 14px;border-bottom:1px solid var(--vora);text-align:left}th{font-size:13px;color:var(--suau);font-weight:600}
td.c{text-align:center;width:120px}.na{color:var(--suau);font-size:13px}
.sw{position:relative;display:inline-block;width:46px;height:26px}.sw input{opacity:0;width:0;height:0}
.sw span{position:absolute;inset:0;background:#c5ccd6;border-radius:26px;cursor:pointer;transition:.2s}
.sw span:before{content:"";position:absolute;width:20px;height:20px;left:3px;top:3px;background:#fff;border-radius:50%;transition:.2s}
.sw input:checked+span{background:var(--ok)}.sw input:checked+span:before{transform:translateX(20px)}
.sw input:focus-visible+span{outline:2px solid var(--link);outline-offset:2px}
button{font:inherit;font-weight:600;padding:.6em 1.2em;border-radius:9px;border:1px solid #0b2a57;background:#0b2a57;color:#fff;cursor:pointer}
button:disabled{opacity:.5;cursor:default}#estat{margin-left:12px;font-size:14.5px}
.adm-nav{height:34px;display:flex;align-items:center;gap:4px;padding:0 10px;overflow-x:auto;white-space:nowrap;background:#0D1B33;font:500 13px/1 -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif}
.adm-nav a{color:#C9D6E8;text-decoration:none;padding:6px 9px;border-radius:7px}.adm-nav a:hover{background:#22324F;color:#fff}
.adm-nav a[aria-current]{background:#2E4A75;color:#fff}</style></head>
<body><nav class="adm-nav" aria-label="Administració"><a href="/">← Urbacad</a><a href="/admin/">Administració</a><a href="/admin/parroquies/" aria-current="page">Parròquies publicades</a></nav>
<main><h1>Parròquies publicades</h1>
<p class="s">Activa o desactiva el POUP i el cadastre de cada parròquia. En desar, el canvi es guarda al repositori i la web es torna a
publicar sola en uns minuts. El que es desactiva deixa de sortir als menús, a la portada i als sitemaps, i les seves adreces responen
«no trobat» (404, sense indexar): Google ho treu del cercador sense perjudicar la resta de la web. Quan es torna a activar, torna a sortir.</p>
<table><thead><tr><th>Parròquia</th><th class="c">POUP</th><th class="c">Cadastre</th></tr></thead><tbody id="cos">
${files.map(f => `<tr><td>${f.nom} <a href="/${f.id}/" class="na">web →</a></td>${['poup', 'cadastre'].map(k => `<td class="c">${f.te[k]
  ? `<label class="sw"><input type="checkbox" data-pq="${f.id}" data-k="${k}" aria-label="${k === 'poup' ? 'POUP' : 'Cadastre'} de ${f.nom}" disabled><span></span></label>`
  : '<span class="na">no n\'hi ha</span>'}</td>`).join('')}</tr>`).join('\n')}
</tbody></table>
<p><button id="desa" disabled>Desa i publica</button><span id="estat">Carregant…</span></p>
</main>
<script>(function(){const CAMI='data/activacio.json';let dades=null,sha=null;const est=document.getElementById('estat'),bt=document.getElementById('desa');
const caixes=[...document.querySelectorAll('input[data-pq]')];
fetch('/admin/api/fitxer?cami='+encodeURIComponent(CAMI),{cache:'no-store'}).then(r=>r.json()).then(j=>{if(j.error)throw new Error(j.error);
dades=JSON.parse(j.contingut);sha=j.sha;for(const c of caixes){const v=(dades.parroquies[c.dataset.pq]||{})[c.dataset.k];c.checked=v!==false;c.disabled=false;}
est.textContent='';}).catch(e=>{est.textContent='No s\\'ha pogut carregar: '+e.message;});
for(const c of caixes)c.addEventListener('change',()=>{bt.disabled=false;est.textContent='Hi ha canvis sense desar.';});
bt.onclick=async()=>{bt.disabled=true;est.textContent='Desant…';
for(const c of caixes){(dades.parroquies[c.dataset.pq]||(dades.parroquies[c.dataset.pq]={}))[c.dataset.k]=c.checked;}
const fora=caixes.filter(c=>!c.checked).map(c=>c.dataset.pq+' ('+c.dataset.k+')');
try{const r=await fetch('/admin/api/fitxer',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({cami:CAMI,sha,
contingut:JSON.stringify(dades,null,1)+'\\n',missatge:'Parròquies publicades: '+(fora.length?'desactivat '+fora.join(', '):'tot activat')})});
const j=await r.json();if(!r.ok)throw new Error(j.error||r.status);sha=j.sha;est.textContent='Desat. La web es tornarà a publicar en uns minuts.';}
catch(e){bt.disabled=false;est.textContent='Error en desar: '+e.message;}};})();</script>
</body></html>
`);
}

// 3g. una sola web: a les pàgines de cada parròquia, la capçalera és la mateixa barra que a la portada
//     (logo → portada, Inici · Parròquies · Contacte) i el que hi havia al menú de l'hamburguesa (les
//     seccions de la parròquia) passa a una barra de pestanyes dins la pàgina. El cercador d'unitats del
//     menú es treu: ja hi és a la pàgina.
{
  const css = `<style>${NAV_CSS}${BAR_CSS}
:root{--gn-paper:var(--paper);--gn-line:var(--line);--gn-ink:var(--ink);--gn-ink3:var(--ink-3);--gn-hover:var(--surface);--gn-blau:var(--accent)}
header.top .topline{gap:10px}header.top .ubar-nom,header.top .chips{display:none!important}
@media print{.pqnav{display:none!important}}
.pqnav-bopa{margin-left:auto;align-self:center;font-size:.78rem;color:#6b7480;white-space:nowrap;padding-left:1em}
.pqnav-bopa-m{display:none}@media(max-width:760px){.pqnav .pqnav-bopa{display:none}.pqnav-bopa-m{display:block;padding:4px 16px;border-bottom:1px solid #e6e9ee;background:#fafbfc}.pqnav-bopa-m .pqnav-bopa{padding:0;margin:0;white-space:normal}}
@media print{.pqnav-bopa-m{display:none}}
@view-transition{navigation:auto}
::view-transition-old(root),::view-transition-new(root){animation-duration:.32s}</style>`;
  const marcaPq = `<a class="gn-marca" href="/">${simbol.replace('class="logo-u"', 'class="gn-logo"')}<span>Urbacad</span></a>`;
  // la pestanya activa segons l'adreça (la web de la parròquia canvia de vista sense recarregar)
  const jsPq = `<script>(function(){const n=document.getElementById('pqnav');if(!n)return;
function marca(){const p=location.pathname.replace(/^\\/[^/]+\\//,'');for(const a of n.querySelectorAll('a')){const v=a.dataset.v;
const on=v==='inici'?p===''||p==='index.html':p.startsWith(v);if(on)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');}}
for(const f of ['pushState','replaceState']){const o=history[f];history[f]=function(){const r=o.apply(this,arguments);marca();return r;};}
addEventListener('popstate',marca);marca();})();</script>`;
  // «Última actualització: DD-MM-AAAA (BOPA núm. N)» de cada parròquia (norma/ultim-bopa.json)
  const UB = JSON.parse(await readFile(join(ARREL, 'norma', 'ultim-bopa.json'), 'utf8')).parroquies;
  const actualitzacio = pq => { const u = UB[pq] || {};
    if (!u.data) return '<span class="pqnav-bopa">Última actualització: pendent de registrar el BOPA</span>';
    const [a, m, d] = u.data.split('-');
    return `<span class="pqnav-bopa" title="${(u.que || '').replace(/"/g, '&quot;')}">Última actualització: ${d}-${m}-${a}${u.num ? ` (BOPA núm. ${u.num})` : ''}</span>`; };
  let n = 0;
  async function posaMenu(dir, pq, nom) {
    for (const e of await readdir(dir, { withFileTypes: true })) {
      const p = join(dir, e.name);
      if (e.isDirectory()) { if (!/^(fitxes|planols|capes|figures|colors|annex04|static)$/.test(e.name)) await posaMenu(p, pq, nom); continue; }
      if (!e.name.endsWith('.html')) continue;
      const h = await readFile(p, 'utf8');
      if (!h.includes('<header class="top">') || h.includes('class="gn"')) continue;
      // les seccions de la parròquia, del menú vell
      const menu = (h.match(/<div class="menuwrap" id="menuwrap" hidden>[\s\S]*?<main id="app"/) || [''])[0];
      const pestanyes = [...menu.matchAll(/<a class="gran" href="([^"]+)">([^<]+)<span>/g)]
        .filter(([, href]) => href !== '/' && !href.startsWith('/contacte'))
        .map(([, href, t]) => { const v = href === './' ? 'inici' : href.replace(/\.html$/, '');
          return `<a href="${href}" data-v="${v}">${href === './' ? 'Plànol i cercador' : t.trim()}</a>`; }).join('');
      const m = h
        .replace(/<header class="top">[\s\S]*?<\/header>/, `<header class="top"><div class="wrap topline">${navGlobal(pq, { marca: marcaPq })}
    <b class="ubar-nom" id="ubar-nom" hidden></b><span class="chips" id="ubar-claus"></span></div></header>`)
        .replace(/<div class="menuwrap" id="menuwrap" hidden>[\s\S]*?(<main id="app")/,
          `<nav class="pqnav" id="pqnav" aria-label="${nom}"><div class="wrap"><span class="pqnav-n">${nom}</span>${pestanyes}${actualitzacio(pq)}</div></nav><div class="pqnav-bopa-m">${actualitzacio(pq)}</div>\n\n$1`)
        .replace('</head>', css + '\n</head>')
        .replace('</body>', jsPq + '\n</body>');
      await writeFile(p, m); n++;
    }
  }
  for (const [pq, nom] of PARRS) { try { await stat(join(DIST, pq)); } catch { continue; } await posaMenu(join(DIST, pq), pq, nom); }
  console.log(`  Capçalera comuna a ${n} pàgines de les parròquies`);
}

// 3h. l'avís d'entrada a totes les pàgines (no a l'administració): cal acceptar-lo per veure la web. Es recorda amb una
//     cookie de sessió (urbacad_avis): torna a sortir cada cop que s'obre el navegador, però no en navegar per dins.
{
  const AVIS_HEAD = `<link rel="manifest" href="/site.webmanifest">
<script>if(!/(^|; )urbacad_avis=1/.test(document.cookie)&&!/bot|crawl|spider|slurp|Googlebot|Google-InspectionTool|bingpreview|Lighthouse|facebookexternalhit|Twitterbot|LinkedInBot/i.test(navigator.userAgent))document.documentElement.classList.add('avis-pendent')</script>
<style>.avis-pendent body>*:not(.avis){visibility:hidden}.avis-pendent body{overflow:hidden}
.avis{position:fixed;inset:0;z-index:9999;display:flex;align-items:center;justify-content:center;padding:16px;background:rgba(11,42,87,.55);font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.avis-c{background:#fff;color:#1b2430;max-width:620px;width:100%;max-height:calc(100vh - 32px);overflow:auto;border-radius:14px;padding:26px 26px 20px;box-shadow:0 20px 60px rgba(0,0,0,.3)}
.avis-c h2{margin:0 0 .6em;font-size:1.3rem;color:#0b2a57}.avis-c p{margin:0 0 .8em}
.avis-b{display:flex;gap:10px;flex-wrap:wrap;justify-content:flex-end;margin-top:1.2em}
.avis-b button{font:inherit;font-weight:600;border-radius:9px;padding:.65em 1.1em;cursor:pointer;border:1px solid #0b2a57}
.avis-ok{background:#0b2a57;color:#fff}.avis-no{background:#fff;color:#0b2a57}
.avis-buit{padding:3em 1.5em;text-align:center;color:#444;font:16px/1.5 system-ui,sans-serif}</style>`;
  const AVIS_BODY = `<script>(function(){if(!document.documentElement.classList.contains('avis-pendent'))return;
var d=document.createElement('div');d.className='avis';d.setAttribute('role','dialog');d.setAttribute('aria-modal','true');d.setAttribute('aria-labelledby','avis-t');
d.innerHTML='<div class="avis-c"><h2 id="avis-t">Avís abans d\u2019entrar</h2>'+
'<p>Urbacad és un projecte personal i independent. No és una web oficial i no té cap relació amb el Govern d\u2019Andorra ni amb cap comú.</p>'+
'<p>La informació d\u2019aquesta web s\u2019ha elaborat a partir de documents públics: els publicats al Butlletí Oficial del Principat d\u2019Andorra (BOPA) i a les webs dels comuns. S\u2019ha reorganitzat i resumit en llenguatge planer, i en aquest procés hi pot haver errors, omissions o textos que ja no estiguin vigents.</p>'+
'<p>Per això, aquesta web <strong>no s\u2019ha de considerar en cap cas una font d\u2019informació fiable ni actualitzada</strong>. No té valor jurídic ni administratiu, no substitueix el text oficial publicat al BOPA, ni els certificats, informes o consultes del comú corresponent. Abans de prendre cap decisió, consulteu sempre les fonts oficials.</p>'+
'<p>En continuar, declareu que ho heu llegit i que ho accepteu.</p>'+
'<div class="avis-b"><button type="button" class="avis-no">Tancar</button><button type="button" class="avis-ok">He llegit l\u2019avís i l\u2019accepto</button></div></div>';
document.body.appendChild(d);var ok=d.querySelector('.avis-ok');ok.focus();
ok.onclick=function(){document.cookie='urbacad_avis=1; path=/; SameSite=Lax'+(location.protocol==='https:'?'; Secure':'');
document.documentElement.classList.remove('avis-pendent');d.remove();};
d.querySelector('.avis-no').onclick=function(){document.documentElement.classList.remove('avis-pendent');
document.body.innerHTML='<p class="avis-buit">No heu acceptat l\u2019avís. Per consultar la web, torneu a carregar la pàgina i accepteu-lo.</p>';};
})();</script>`;
  let nAvis = 0;
  async function posaAvis(dir) {
    for (const e of await readdir(dir, { withFileTypes: true })) {
      const p = join(dir, e.name);
      if (e.isDirectory()) { if (!/^(admin|fitxes|planols|capes|figures|colors|annex04|static)$/.test(e.name)) await posaAvis(p); continue; }
      if (!e.name.endsWith('.html')) continue;
      let h = await readFile(p, 'utf8');
      if (h.includes('urbacad_avis') || !h.includes('</head>') || !h.includes('</body>')) continue;
      h = h.replace('</head>', AVIS_HEAD + '\n</head>').replace(/<\/body>(?![\s\S]*<\/body>)/, AVIS_BODY + '\n</body>');
      await writeFile(p, h); nAvis++;
    }
  }
  await posaAvis(DIST);
  console.log(`  Avís d'entrada a ${nAvis} pàgines`);
}

// 4. cercadors: el sitemap de l'arrel apunta al de cada parròquia
await writeFile(join(DIST, 'sitemap-arrel.xml'), `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>${SITE}/</loc><priority>1.0</priority></url><url><loc>${SITE}/contacte/</loc><priority>0.3</priority></url></urlset>
`);
await writeFile(join(DIST, 'sitemap.xml'), `<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<sitemap><loc>${SITE}/sitemap-arrel.xml</loc></sitemap>
${ACT.encamp.poup || ACT.encamp.cadastre ? `<sitemap><loc>${SITE}/encamp/sitemap.xml</loc></sitemap>` : ''}
${Object.values(fets).map(r => `<sitemap><loc>${SITE}/${r.id}/sitemap.xml</loc></sitemap>`).join('\n')}
</sitemapindex>
`);
await writeFile(join(DIST, 'robots.txt'), `User-agent: *
Allow: /
Disallow: /admin/

Sitemap: ${SITE}/sitemap.xml
`);

// 5. redireccions: les adreces antigues de les unitats (data/redireccions-encamp.json) i les de
//    poupencamp.site escrites sobre urbacad.ad (el domini poupencamp.site redirigeix a urbacad.ad/encamp des de Cloudflare)
const antigues = JSON.parse(await readFile(join(ARREL, 'data', 'redireccions-encamp.json'), 'utf8'));
const red = antigues.ua.map(r => `/encamp${r.de} /encamp${r.a} 301`);
// Cloudflare no serveix fitxers de més de 25 MiB: abans anaven a la còpia de Vercel, que ja no existeix
if (grans.length) console.warn(`  ATENCIÓ: fitxers de més de 25 MiB que no es publiquen: ${grans.join(', ')}`);
red.push('/encamp/recintes.html /admin/encamp/recintes 301', '/encamp/recintes /admin/encamp/recintes 301',
  '/canillo/recintes.html /admin/canillo/recintes 301', '/canillo/recintes /admin/canillo/recintes 301', '/recintes.html /admin/encamp/recintes 301');
red.push('/ua/* /encamp/ua/:splat 301', '/explora /encamp/explora 301', '/esquema.html /encamp/esquema.html 301');
await writeFile(join(DIST, '_redirects'), red.join('\n') + '\n');

await writeFile(join(DIST, '_headers'), `/admin/*
  Cache-Control: private, no-store
  X-Robots-Tag: noindex, nofollow
  X-Frame-Options: DENY
  Referrer-Policy: no-referrer
/encamp/planols/*
  Cache-Control: public, max-age=31536000, immutable
/encamp/capes/*
  Cache-Control: public, max-age=31536000, immutable
/encamp/app.*
  Cache-Control: public, max-age=31536000, immutable
/encamp/fitxes/*
  Cache-Control: public, max-age=86400
  Content-Disposition: inline
/encamp/data.json
  Cache-Control: public, max-age=0, must-revalidate
`);

console.log(`dist/: portada d'Urbacad i ${n} pàgines d'Encamp amb la marca` +
  (grans.length ? ` · fora per mida (enllaçats a ${VELL}): ${grans.join(', ')}` : ''));
