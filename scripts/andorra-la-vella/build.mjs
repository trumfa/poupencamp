// La web del POUP d'Andorra la Vella (urbacad.ad/andorra-la-vella): la mateixa aplicació que les altres parròquies, amb
// la norma de norma/andorra-la-vella/ (normes del volum 3a, fitxes del 3b, ordinacions 4a i 4b) i el cadastre del Comú.
// La vigència dels documents (juliol i setembre del 2026) és pendent de confirmar: es diu a cada fitxa.
//
// Llegeix norma/andorra-la-vella/, data/andorra-la-vella/cadastre/ i static/andorra-la-vella/ (plànols de les fitxes,
// scripts/andorra-la-vella/actius.py), i escriu dist/andorra-la-vella/. La crida scripts/cloudflare.mjs.
// Encara no hi ha perímetres de les unitats al plànol: vindran dels plànols normatius (volum 2b).
import { cp, mkdir, readFile, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import { aMercator, formesDeGeoJSON } from '../geo.mjs';

const v8 = t => createHash('sha1').update(t).digest('hex').slice(0, 8);
const esc = t => String(t ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const fmt = n => n == null ? '' : Math.round(n).toLocaleString('ca-ES').replace(/\s/g, '.');
const FASE = "Revisió del POUP (normes de setembre del 2026, fitxes de juliol del 2026)";
const AVIS = "Versió dels documents de juliol i setembre del 2026: cal confirmar si és el text vigent (no hi consta la data d'aprovació definitiva ni el BOPA).";
const FONT_CAD = "Comú d'Andorra la Vella · cadastre";
const VISOR = 'https://sit.andorralavella.ad/cadastre/';
const TIPUS = { PA: "Polígon d'actuació (sòl urbà)", SUNC: 'UA de sòl urbà no consolidat', SUBLE: 'UA de sòl urbanitzable' };
const DRIVE = '1SyzUvHphsm44Qs9xbOTqaEhwMZc44Kck';
const SLUG = 'andorra-la-vella';

export async function generaAndorraLaVella({ ARREL, DIST, SITE, plantilla, encampData, appFitxers }) {
  const N = p => join(ARREL, 'norma', SLUG, p);
  const OUT = join(DIST, SLUG);
  const llegeix = async p => JSON.parse(await readFile(p, 'utf8'));
  const fitxes = await llegeix(N('fitxes.json'));
  const articles = await llegeix(N('articles.json'));
  const { claus: CLAUS } = await llegeix(N('claus.json'));
  await mkdir(join(OUT, 'capes'), { recursive: true });

  // ---------------------------------------------------------------- normes i claus de zona
  const DOC = "POUP d'Andorra la Vella · Normes urbanístiques (volum 3a)";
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
    posa('B7', 1, "L'àmbit", [f.titol ? `${f.titol}.` : '', f.descripcio, f.ubicacio ? `Ubicació: ${f.ubicacio}.` : ''].filter(Boolean).join(' '));
    posa('B7', 2, 'Objectius', (f.objectius || []).join(' '));
    const sis = (f.sistemes || []).map(x => `${x.clau}: ${fmt(x.sup)} m² (${x.pct})`);
    const zon = (f.zones || []).map(x => `${x.clau}: ${fmt(x.sup)} m² (${x.pct})`);
    if (sis.length) posa('B3', 1, 'Sòl públic (sistemes)', sis.join('; ') + (f.total_sistemes_m2 ? `. En total, ${fmt(f.total_sistemes_m2)} m².` : '.'));
    if (zon.length) posa('B3', 2, "Sòl d'aprofitament privat (zones)", zon.join('; ') + (f.total_zones_m2 ? `. En total, ${fmt(f.total_zones_m2)} m².` : '.'));
    const ed = [f.index_edificabilitat_neta ? `Índex d'edificabilitat neta: ${f.index_edificabilitat_neta} m² de sostre per m² de sòl` : '',
      f.sostre_maxim_m2 ? `Sostre màxim edificable: ${fmt(f.sostre_maxim_m2)} m²` : '',
      f.habitatges_maxim != null ? `Màxim ${f.habitatges_maxim} habitatges${f.habitatges_socials_minim ? ` (com a mínim ${f.habitatges_socials_minim} de socials)` : ''}` : ''].filter(Boolean);
    if (ed.length) posa('B3', 3, 'Edificabilitat', ed.join('. ') + '.');
    posa('B3', 4, 'Cessió obligatòria', f.cessio_pct);
    const BL = { "Condicions de l’ordenació": ['B7', 5], "Condicions de l’edificació": ['B4', 1], "Condicions particulars de l’edificació": ['B4', 2],
      'Condicions ambientals, patrimonials i paisatgístiques': ['B8', 1], 'Condicions de gestió i execució': ['B7', 6],
      "Paràmetres i condicions d’ordenació, edificació i execució": ['B7', 4] };
    for (const [sec, cont] of Object.entries(f.condicions || {})) {
      const [bl, o] = BL[sec] || ['B7', 9];
      for (const [et, txt] of Object.entries(cont)) posa(bl, o, et === '_' ? sec : et, txt);
    }
    if ((f.tramitacio || []).length) posa('B7', 3, 'Tramitació del pla parcial', f.tramitacio.join(' · '));
    const zones = [...new Set((f.zones || []).map(z => z.clau))];
    // la clau de la zona: tal qual (Z3m), sense el subíndex (Z6.1 → Z6), sense les lletres finals (Z4HS → Z4) o sense «m…» (Z3m.2 → Z3)
    const base = c => [c, c.replace(/[.\d]+$/, ''), c.replace(/[A-Za-z]+$/, ''), c.replace(/m.*$/, ''), c.replace(/^(Z\d+).*$/, '$1')].find(k => claus[k]) || null;
    const sz = [...new Set(zones.map(base).filter(Boolean))].map(c => ({ c, n: claus[c].n }));
    const textUsos = sz.map(z => (valors[z.c].find(v => v.p === 'Usos') || {}).no || '').join(' ');
    const us = USOS.filter(([, rx]) => rx.test(textUsos)).map(([k]) => k);
    const sup = f.superficie_m2;
    const tf = TIPUS[f.cls] || "Unitat d'actuació";
    const res = [`${tf}${sup ? ` de ${fmt(sup)} m²` : ''}${f.titol ? `: ${f.titol}` : ''}.`, f.apartat ? `${f.apartat}.` : '',
      zones.length ? `Zones: ${zones.join(', ')}.` : ''].filter(Boolean);
    const av = [{ to: 'info', x: AVIS }];
    if (f.tramitacio) av.push({ to: 'info', x: 'Unitat amb pla parcial aprovat: el que val és el pla parcial (vegeu-ne la tramitació).' });
    else if (f.cls === 'SUBLE') av.push({ to: 'atencio', x: 'Sòl urbanitzable: abans de construir-hi cal aprovar un pla parcial i fer la reparcel·lació i la urbanització de la unitat.' });
    else if (f.cls === 'SUNC') av.push({ to: 'atencio', x: "Sòl urbà no consolidat: abans d'edificar cal un pla parcial i completar la urbanització i les cessions de la unitat." });
    const cls = f.cls === 'PA' ? 'SUC' : f.cls;
    ua.push({ id: f.id, n: f.nom, tf,
      fx: [{ idf: f.id, m: 'POUP', v: '3b', vig: true, b: FASE, fase: FASE, pg: (f.pagines || []).join(', '), loc: false, pdf: DRIVE }],
      parts: [{ vol: '3b', idf: f.id, np: f.nom, cls, tf, sup: sup ? fmt(sup) : '', cob: '', edif: '',
        z: [], sz, clau: zones.join(' / '), raw: { o: '', u: '', g: '' }, av, pr, res, um: '', us }] });
  }
  ua.sort((a, b) => a.n.localeCompare(b.n, 'ca', { numeric: true }));

  // ---------------------------------------------------------------- el cadastre del Comú
  const CAPES = [
    { i: 'parcelles', n: 'Parcel·les del cadastre', c: '#8C6A4F', o: 20, m: 2, p: true, k: true, e: false, cerca: ['codi', 'referència cadastral', 'adreça', 'nom'] },
    { i: 'edificis', n: 'Edificis del cadastre', c: '#55606E', o: 21, m: 3, p: true, k: true, e: false, cerca: ['codi', 'referència cadastral', 'adreça', 'nom'] },
    { i: 'codis', n: 'Codis cadastrals', c: '#3B3F45', o: 30, m: 30, p: true, k: false, e: true, a: ['parcelles'] },
  ];
  const geo = {};
  for (const c of CAPES) geo[c.i] = JSON.parse(await readFile(join(ARREL, 'data', SLUG, 'cadastre', `${c.i}.geojson`), 'utf8'));
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  const amplia = c => { if (typeof c[0] === 'number') { const [x, y] = aMercator(c[0], c[1]);
    if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; } else c.forEach(amplia); };
  geo.parcelles.features.forEach(f => amplia(f.geometry.coordinates));
  const o = [Math.round((x0 + x1) / 2), Math.round((y0 + y1) / 2)];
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
    capes.push({ i: c.i, n: c.n, c: c.c, o: c.o, p: c.p, m: c.m, a: c.a || [], k: c.k, f: FONT_CAD, e: c.e, u: `capes/${c.i}.json?v=${v8(cos)}` });
    if (!c.cerca) continue;
    for (const ft of geo[c.i].features) {
      const pr = ft.properties || {}, g = ft.geometry || {};
      const an = g.type === 'Polygon' ? g.coordinates[0] : g.type === 'MultiPolygon' ? g.coordinates[0][0] : null;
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
    home_titol: "El POUP d'Andorra la Vella",
    home_subtitol: "Consulta què diu el Pla d'Ordenació i Urbanisme Parroquial d'Andorra la Vella sobre cada unitat d'actuació, en llenguatge planer i amb el cadastre del Comú. " + AVIS,
    cerca_placeholder: "Unitat (PA-, PP-NC-, PP-SUR-), codi de parcel·la o adreça",
    cerca_ajuda: "Busca la unitat pel codi (per exemple «PP-NC-02» o «PP-SUR-12»), o una parcel·la o un edifici. Les unitats encara no surten dibuixades al plànol.",
    peu_credits: "Projecte independent · Dades del POUP d'Andorra la Vella (volums 3a, 3b i 4, juliol i setembre del 2026) i del cadastre del Comú d'Andorra la Vella",
    ua_intro: '', avis_bopa: "L'únic text vàlid és el publicat oficialment al BOPA.",
    btn_fitxa_bopa: 'Fitxes originals (PDF)',
    planol_nota: "Plànol de la fitxa (POUP d'Andorra la Vella, volum 3b).",
    historic_nota: AVIS };
  const nUA = ua.length;
  const titol = "POUP Andorra la Vella · Unitats d'actuació, normes i cadastre";
  const desc = `Què diu el POUP d'Andorra la Vella de cada una de les ${nUA} unitats d'actuació (PA, PP-NC, PP-SUR), amb la fitxa, les claus de zona i el cadastre del Comú.`;
  const glossari = [
    ["Unitat d'actuació (UA)", "L'àmbit en què el pla divideix el sòl per desenvolupar-lo. Cada unitat té una fitxa amb la superfície, les zones, les cessions i les condicions."],
    ["Polígon d'actuació (PA)", "Un tros de sòl urbà on cal completar la urbanització o fer cessions abans d'edificar."],
    ['PP-NC i PP-SUR', "Unitats que es desenvolupen amb un pla parcial: en sòl urbà no consolidat (NC) o en sòl urbanitzable (SUR)."],
    ['Cessió', "La part del terreny que s'ha de donar al Comú quan es desenvolupa la unitat."],
    ['Edificabilitat neta', "Els metres quadrats de sostre que es poden construir per cada metre quadrat de sòl privat."],
  ].map(([t, d]) => ({ t, d }));
  const data = { pool: [], cfg: { site_url: `${SITE}/${SLUG}`, normativa_pdf: 'normes.pdf' }, T,
    blocs: encampData.blocs, params, claus, variants: {}, valors, arts, ua, convenis: [], glossari,
    mapa: { o, ua: {}, n: 0, bb, nucli, cerca: `capes/cerca.json?v=${v8(cosCerca)}` }, capes,
    parroquia: { id: SLUG, nom: 'Andorra la Vella', de: "d'Andorra la Vella", pla: 'POUP', informe: null, visor: VISOR, font: FONT_CAD, titol, desc },
    generat: new Date().toISOString() };
  await writeFile(join(OUT, 'data.json'), JSON.stringify(data));

  // ---------------------------------------------------------------- fitxers i pàgines
  for (const f of appFitxers) await cp(f, join(OUT, f.split('/').pop()));
  const ST = join(ARREL, 'static', SLUG);
  if (existsSync(ST)) await cp(ST, OUT, { recursive: true });
  const ld = (t, u, d) => `<script type="application/ld+json">${JSON.stringify({ '@context': 'https://schema.org', '@type': 'WebPage',
    name: t, url: u, inLanguage: 'ca', description: d, isPartOf: { '@type': 'WebSite', name: 'Urbacad', url: SITE + '/' },
    about: { '@type': 'AdministrativeArea', name: 'Andorra la Vella', containedInPlace: { '@type': 'Country', name: 'Andorra' } } }).replace(/</g, '\\u003c')}</script>`;
  const pagina = (t, d, cami, pre) => plantilla
    .replace('<base href="/encamp/">', '<base href="/andorra-la-vella/">')
    .replace(/<title>[^<]*<\/title>/, `<title>${esc(t)}</title>`)
    .replace(/(<meta name="description" content=")[^"]*/, `$1${esc(d)}`)
    .replace(/(<link rel="canonical" href=")[^"]*/, `$1${SITE}/${SLUG}${cami}`)
    .replace(/(<meta property="og:title" content=")[^"]*/, `$1${esc(t)}`)
    .replace(/(<meta property="og:description" content=")[^"]*/, `$1${esc(d)}`)
    .replace(/(<meta property="og:url" content=")[^"]*/, `$1${SITE}/${SLUG}${cami}`)
    .replace(/(<meta property="og:image" content=")[^"]*/, `$1${SITE}/og.jpg`)
    .replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>/g, '')
    .replace('</head>', ld(t, `${SITE}/${SLUG}${cami}`, d) + '\n</head>')
    .replace('<span>Urbacad <small>Encamp</small></span>', '<span>Urbacad <small>Andorra la Vella</small></span>')
    .replace('<b>Urbacad · Encamp</b>', "<b>Urbacad · Andorra la Vella</b>")
    .replace(/\s*<a class="gran" href="esquema\.html">[\s\S]*?<\/a>/, '')
    .replace(/<div class="pre">[\s\S]*?<\/div><\/main>/, `<div class="pre">${pre}</div></main>`);
  const llista = ua.map(u => `<li><a href="ua/${encodeURIComponent(u.id)}">${esc(u.n)}</a></li>`).join('');
  await writeFile(join(OUT, 'index.html'), pagina(titol, desc, '/', `<h1>El POUP d'Andorra la Vella</h1><p>${esc(T.home_subtitol)}</p>
<h2>Unitats d'actuació</h2><ul>${llista}</ul><p><a href="/">Totes les parròquies</a></p>`));
  const dExp = "Filtra les unitats d'actuació del POUP d'Andorra la Vella per classificació, zona i usos.";
  await writeFile(join(OUT, 'explora.html'), pagina("Explora el POUP d'Andorra la Vella", dExp, '/explora',
    `<h1>Explora el pla</h1><p>${esc(dExp)}</p><p><a href="./">Tornar al plànol i al cercador</a></p>`));
  await mkdir(join(OUT, 'ua'), { recursive: true });
  for (const u of ua) {
    const P = u.parts[0];
    const t = `${u.n} · Unitat d'actuació · POUP Andorra la Vella`;
    const d = `${u.n} (Andorra la Vella): ${u.tf.toLowerCase()}${P.sup ? ', ' + P.sup + ' m²' : ''}${P.clau ? ', zones ' + P.clau : ''}. Què diu el POUP d'Andorra la Vella.`.slice(0, 300);
    const cos = `<p><a href="./">← Totes les unitats</a></p><h1>${esc(u.n)}</h1><p><em>${esc(AVIS)}</em></p>
${P.res.map(r => `<p>${esc(r)}</p>`).join('')}
${P.pr.map(x => `<h2>${esc(x.et)}</h2><p>${esc(x.pl)}</p>`).join('\n')}
<p><img src="planols/${esc(u.id)}.webp" alt="Plànol de la unitat ${esc(u.n)}" width="600" loading="lazy"></p>`;
    await writeFile(join(OUT, 'ua', `${u.id}.html`), pagina(t, d, '/ua/' + encodeURIComponent(u.id), cos));
  }
  const url = c => `<url><loc>${SITE}/${SLUG}${c}</loc></url>`;
  await writeFile(join(OUT, 'sitemap.xml'), `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${[url('/'), url('/explora'), ...ua.map(u => url('/ua/' + encodeURIComponent(u.id)))].join('\n')}
</urlset>
`);
  return { id: SLUG, nom: 'Andorra la Vella', unitats: nUA, dibuixades: 0, parcelles: geo.parcelles.features.length };
}
