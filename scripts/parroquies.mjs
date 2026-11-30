// Les parròquies d'urbacad.ad que encara no tenen el POUP carregat: un plànol amb el cadastre del
// Comú (parcel·les, edificis i codis), el cercador de parcel·les i la finestra de cada element amb
// l'informe del Comú. És la mateixa aplicació que Encamp (app.js), amb un data.json sense unitats
// d'actuació i amb D.parroquia, que diu quina parròquia és i d'on surt l'informe.
//
// La crida scripts/cloudflare.mjs, que li passa la pàgina d'Encamp ja feta com a plantilla.
// Les dades són a data/<id>/cadastre/ (scripts/cadastre-comu.mjs i cadastre-arcgis.mjs).
import { cp, mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import { aMercator, formesDeGeoJSON } from './geo.mjs';

const TG = p => `https://tecnogeows-documents.s3.amazonaws.com/storage-${p}-ad/{tipus}/{codi}.pdf`;
export const PARROQUIES = [
  { id: 'ordino', nom: 'Ordino', de: "d'Ordino", informe: TG('ordino'),
    font: "Comú d'Ordino · cadastre", visor: 'https://citymap.tecnogeows.com/user/100787719185501516655/map/5ugkge9p2BZdzGnmvKtyGM' },
  { id: 'massana', nom: 'La Massana', de: 'de la Massana', informe: TG('massana'),
    font: 'Comú de la Massana · cadastre', visor: 'https://citymap.tecnogeows.com/user/101541732748033251548/map/HoDWdfW73RaK4Pu8b1HuVS' },
  // l'informe d'Andorra la Vella es genera al moment des del visor del Comú: no té adreça fixa
  { id: 'andorra-la-vella', nom: 'Andorra la Vella', de: "d'Andorra la Vella", informe: null,
    font: "Comú d'Andorra la Vella · cadastre", visor: 'https://sit.andorralavella.ad/cadastre/' },
];

// Com es dibuixa i es busca cada capa: el mateix que la pestanya «capes» del full per a Encamp
const CAPES = [
  { i: 'parcelles', n: 'Parcel·les del cadastre', c: '#8C6A4F', o: 20, m: 2, p: true, k: true, e: false,
    cerca: ['codi', 'referència cadastral', 'adreça', 'nom'] },
  { i: 'edificis', n: 'Edificis del cadastre', c: '#55606E', o: 21, m: 3, p: true, k: true, e: false,
    cerca: ['codi', 'referència cadastral', 'adreça', 'nom'] },
  { i: 'codis', n: 'Codis cadastrals', c: '#3B3F45', o: 30, m: 30, p: true, k: false, e: true, a: ['parcelles'] },
];

const esc = t => String(t ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const v8 = t => createHash('sha1').update(t).digest('hex').slice(0, 8);

export async function generaParroquia(P, { ARREL, DIST, SITE, plantilla, encampData, appFitxers }) {
  const SRC = join(ARREL, 'data', P.id, 'cadastre');
  const OUT = join(DIST, P.id);
  await mkdir(join(OUT, 'capes'), { recursive: true });
  const geo = {};
  for (const c of CAPES) geo[c.i] = JSON.parse(await readFile(join(SRC, `${c.i}.geojson`), 'utf8'));
  // sense nom (Andorra la Vella), el codi fa de nom: és el que surt a la finestra i el que lliga el cercador
  for (const k of ['parcelles', 'edificis'])
    for (const f of geo[k].features) if (f.properties && !f.properties.nom && f.properties.codi) f.properties.nom = f.properties.codi;

  // l'origen i la caixa de la parròquia, de les parcel·les (en Web Mercator, com Encamp)
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  const recorre = c => { if (typeof c[0] === 'number') { const [x, y] = aMercator(c[0], c[1]);
    if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; } else c.forEach(recorre); };
  for (const f of geo.parcelles.features) recorre(f.geometry.coordinates);
  const o = [Math.round((x0 + x1) / 2), Math.round((y0 + y1) / 2)];
  const bb = [x0 - o[0], y0 - o[1], x1 - o[0], y1 - o[1]].map(Math.round);
  // la vista inicial: on hi ha més edificis (el poble, no les muntanyes)
  const primer = c => (Array.isArray(c) && c.length ? (typeof c[0] === 'number' ? c : primer(c[0])) : null);
  const ex = geo.edificis.features.map(f => primer(f.geometry && f.geometry.coordinates)).filter(Boolean)
    .map(c => aMercator(c[0], c[1])).sort((a, b) => a[0] - b[0]);
  const q = (l, t) => l[Math.floor(t * (l.length - 1))];
  const ys = ex.map(e => e[1]).sort((a, b) => a - b);
  const nucli = ex.length > 20
    ? [q(ex, .1)[0] - o[0] - 300, q(ys, .1) - o[1] - 300, q(ex, .9)[0] - o[0] + 300, q(ys, .9) - o[1] + 300].map(Math.round)
    : bb;

  const capes = [], cerca = [];
  for (const c of CAPES) {
    const f = formesDeGeoJSON(geo[c.i], o, c.i);
    const cos = JSON.stringify(f);
    await writeFile(join(OUT, 'capes', `${c.i}.json`), cos);
    capes.push({ i: c.i, n: c.n, c: c.c, o: c.o, p: c.p, m: c.m, a: c.a || [], k: c.k, f: P.font, e: c.e,
                 u: `capes/${c.i}.json?v=${v8(cos)}` });
    if (!c.cerca) continue;
    for (const ft of geo[c.i].features) {
      const pr = ft.properties || {}, g = ft.geometry || {};
      const an = g.type === 'Polygon' ? g.coordinates[0] : g.type === 'MultiPolygon' ? g.coordinates[0][0] : null;
      if (!an || !an.length) continue;
      const lon = an.reduce((s, p) => s + p[0], 0) / an.length, lat = an.reduce((s, p) => s + p[1], 0) / an.length;
      const [mx, my] = aMercator(lon, lat);
      const txt = [...new Set(c.cerca.map(k => pr[k]).filter(Boolean).map(String))];
      if (!txt.length) continue;
      cerca.push([c.i, String(pr.nom || txt[0]), txt.join(' · '), Math.round(mx - o[0]), Math.round(my - o[1])]);
    }
  }
  const cosCerca = JSON.stringify(cerca);
  await writeFile(join(OUT, 'capes', 'cerca.json'), cosCerca);

  const nP = geo.parcelles.features.length, nE = geo.edificis.features.length;
  const titol = `Cadastre ${P.de} · Parcel·les i edificis · Urbacad`;
  const desc = `El cadastre ${P.de} al plànol: busca una parcel·la o un edifici pel codi, la referència cadastral o ` +
    `l'adreça i obre'n les dades i l'informe del Comú. ${nP.toLocaleString('ca')} parcel·les i ${nE.toLocaleString('ca')} edificis.`;
  const T = { ...encampData.T,
    home_titol: `El cadastre ${P.de}`,
    home_subtitol: `Les parcel·les i els edificis del cadastre del Comú ${P.de} al plànol. El pla urbanístic (POUP) de la parròquia s'hi afegirà més endavant.`,
    cerca_placeholder: "Codi de parcel·la o d'edifici, referència cadastral o adreça",
    cerca_ajuda: "Escriu el codi de la parcel·la o de l'edifici, la referència cadastral de l'escriptura o l'adreça: el plànol t'hi portarà.",
    peu_credits: `Projecte independent · Cadastre del Comú ${P.de}` };
  const data = { pool: [], cfg: { site_url: `${SITE}/${P.id}` }, T, blocs: {}, params: {}, claus: {}, variants: {},
    valors: {}, arts: {}, ua: [], convenis: [], glossari: [],
    mapa: { o, ua: {}, bb, nucli, cerca: `capes/cerca.json?v=${v8(cosCerca)}` }, capes,
    parroquia: { id: P.id, nom: P.nom, informe: P.informe, visor: P.visor, font: P.font, titol, desc },
    generat: new Date().toISOString() };
  await writeFile(join(OUT, 'data.json'), JSON.stringify(data));
  for (const f of appFitxers) await cp(f, join(OUT, f.split('/').pop()));

  // la pàgina: la d'Encamp, amb la parròquia, sense el contingut estàtic de les unitats ni el que
  // només té sentit amb el POUP (Explora, «Qui regula què», canviar d'unitat)
  const url = `${SITE}/${P.id}/`;
  const ld = { '@context': 'https://schema.org', '@type': 'WebPage', name: titol, url, inLanguage: 'ca', description: desc,
    isPartOf: { '@type': 'WebSite', name: 'Urbacad', url: SITE + '/' },
    about: { '@type': 'AdministrativeArea', name: P.nom, containedInPlace: { '@type': 'Country', name: 'Andorra' } } };
  let h = plantilla
    .replace('<base href="/encamp/">', `<base href="/${P.id}/">`)
    .replace(/<title>[^<]*<\/title>/, `<title>${esc(titol)}</title>`)
    .replace(/(<meta name="description" content=")[^"]*/, `$1${esc(desc)}`)
    .replace(/(<link rel="canonical" href=")[^"]*/, `$1${url}`)
    .replace(/(<meta property="og:title" content=")[^"]*/, `$1${esc(titol)}`)
    .replace(/(<meta property="og:description" content=")[^"]*/, `$1${esc(desc)}`)
    .replace(/(<meta property="og:url" content=")[^"]*/, `$1${url}`)
    .replace(/(<meta property="og:image" content=")[^"]*/, `$1${SITE}/og.jpg`)
    .replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>/g, '')
    .replace('</head>', `<script type="application/ld+json">${JSON.stringify(ld).replace(/</g, '\\u003c')}</script>\n</head>`)
    .replace('<span>Urbacad <small>Encamp</small></span>', `<span>Urbacad <small>${esc(P.nom)}</small></span>`)
    .replace('<b>Urbacad · Encamp</b>', `<b>Urbacad · ${esc(P.nom)}</b>`)
    .replace(/<a class="gran" href="\.\/">Pàgina inicial<span>[^<]*<\/span><\/a>/,
      `<a class="gran" href="./">El cadastre ${esc(P.de)}<span>Buscar una parcel·la o un edifici, o triar-la al plànol</span></a>`)
    .replace(/\s*<a class="gran" href="explora">[\s\S]*?<\/a>/, '')
    .replace(/\s*<a class="gran" href="esquema\.html">[\s\S]*?<\/a>/, '')
    .replace(/\s*<h2>Canviar d'unitat<\/h2>[\s\S]*?<ul id="menu-llista" role="listbox"><\/ul>/,
      '\n    <ul id="menu-llista" role="listbox" hidden></ul><input id="menu-q" type="hidden">')
    .replace(/<div class="pre">[\s\S]*?<\/div><\/main>/, `<div class="pre"><h1>El cadastre ${esc(P.de)}</h1>
<p>${esc(T.home_subtitol)}</p><p>${esc(desc)}</p>
<p><a href="${esc(P.visor)}">Visor de cadastre del Comú ${esc(P.de)}</a> · <a href="/">Totes les parròquies</a></p></div></main>`);
  for (const [a, b] of [['<base href="/encamp/">', 'base'], ['<div class="pre"><h1>El POUP', 'contingut d\'Encamp']])
    if (h.includes(a)) throw new Error(`${P.id}: la plantilla ha canviat (${b})`);
  await writeFile(join(OUT, 'index.html'), h);
  await writeFile(join(OUT, 'sitemap.xml'), `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>${url}</loc><priority>0.9</priority></url></urlset>
`);
  return { id: P.id, nom: P.nom, parcelles: nP, edificis: nE };
}
