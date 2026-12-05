// La web del POUP d'Ordino (urbacad.ad/ordino): la mateixa aplicació que Encamp i Canillo, amb les
// fitxes de la revisió excepcional del POUP d'Ordino (volum II, aprovació definitiva d'octubre del
// 2025, amb la 1a modificació del febrer del 2026) i el cadastre del Comú d'Ordino com a capes.
//
// Llegeix data/ordino/ (fitxes.json, recintes.geojson, cadastre/, revisio.json, encaix.json) i
// static/ordino/ (PDF i plànols de les fitxes), i escriu dist/ordino/. La crida scripts/cloudflare.mjs.
// Com s'han fet les dades: scripts/ordino/*.py (README, apartat «Ordino»).
import { cp, mkdir, readFile, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import { aMercator, simplifica, deltes, formesDeGeoJSON } from '../geo.mjs';
import { campDeCorreccio, corregeixGeoJSON } from '../canillo/ajust.mjs';

const v8 = t => createHash('sha1').update(t).digest('hex').slice(0, 8);
const esc = t => String(t ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const fmt = n => n == null ? '' : Math.round(n).toLocaleString('ca-ES').replace(/\s/g, '.');
const APROV = "Aprovació definitiva, BOPA núm. 130 del 3-11-2025";
const MOD1 = "1a modificació, BOPA núm. 46 del 13-5-2026";
const MOD2 = "2a modificació (BOPA núm. 141 del 2-12-2026)";
const TG = 'https://tecnogeows-documents.s3.amazonaws.com/storage-ordino-ad/{tipus}/{codi}.pdf';
const VISOR = 'https://citymap.tecnogeows.com/user/100787719185501516655/map/5ugkge9p2BZdzGnmvKtyGM';
const FONT_CAD = "Comú d'Ordino · cadastre";

const TIPUS = { PAU: "Polígon d'actuació urbanística", SUC: 'UA de sòl urbà consolidat (pla parcial executat)',
  SUNC: 'UA de sòl urbà no consolidat', SUBLE: 'UA de sòl urbanitzable' };
const HAB = { 'urbà': 'hàbitat urbà', rural: 'hàbitat rural' };
// apartats de la fitxa → blocs de la web (bloc, ordre, títol)
const AP = {
  'Sistema viari': ['B7', 3, 'Carrers i accessos'], 'Cessió': ['B7', 4, 'Cessions'],
  'Edificació': ['B4', 1, "L'edificació (fitxa)"], 'Determinacions específiques': ['B4', 2, 'Determinacions específiques'],
  "Sistema d'actuació": ['B7', 5, 'Com es desenvolupa'], 'Condicions de desenvolupament': ['B7', 6, 'Condicions per desenvolupar-la'],
  "Delimitació definitiva de l'àmbit": ['B7', 7, "Delimitació definitiva de l'àmbit"], 'Convenis': ['B7', 8, 'Convenis'],
  'Riscos': ['B8', 1, 'Riscos naturals'], 'Hidrografia': ['B8', 2, 'Rius i torrents'], 'Patrimoni': ['B8', 3, 'Patrimoni cultural'],
  'Factors ambientals i de paisatge': ['B8', 4, 'Medi ambient i paisatge'],
};
const apartat = k => AP[k] || (/^Cessió/.test(k) ? ['B7', 4, 'Cessions (' + k.replace(/^Cessió\s*/, '').trim() + ')'] : null);
const pct = s => s ? s.replace(/\s/g, '') : '';

export async function generaOrdino({ ARREL, DIST, SITE, plantilla, encampData, appFitxers }) {
  // la norma (articles, claus, fitxes) és a norma/ordino/ (vegeu norma/INSTRUCCIONS.md); la resta, a data/ordino/
  const D_ = p => /^(articles|claus|fitxes)\.json$/.test(p) ? join(ARREL, 'norma', 'ordino', p) : join(ARREL, 'data', 'ordino', p);
  const OUT = join(DIST, 'ordino');
  const llegeix = async p => JSON.parse(await readFile(D_(p), 'utf8'));
  // les fitxes eliminades per una modificació (derogada) queden a la norma però no es publiquen
  const fitxes = (await llegeix('fitxes.json')).filter(f => !f.derogada);
  const articles = existsSync(D_('articles.json')) ? await llegeix('articles.json') : [];
  const { claus: CLAUS } = existsSync(D_('claus.json')) ? await llegeix('claus.json') : { claus: {} };
  // el catàleg de béns protegits i els convenis de l'annex 2 (norma/ordino/cataleg.json i convenis.json, BOPA núm. 130)
  const N_ = p => join(ARREL, 'norma', 'ordino', p);
  const CAT = existsSync(N_('cataleg.json')) ? JSON.parse(await readFile(N_('cataleg.json'), 'utf8')).bens : [];
  const CONV = existsSync(N_('convenis.json')) ? JSON.parse(await readFile(N_('convenis.json'), 'utf8')).convenis : [];
  // l'estudi ambiental estratègic (norma/ordino/ambiental.json): els noms dels codis d'hàbitat que citen les fitxes
  const AMB = existsSync(N_('ambiental.json')) ? JSON.parse(await readFile(N_('ambiental.json'), 'utf8')) : { habitats: {} };
  const catUA = {}, convUA = {};
  for (const b of CAT) for (const u of b.ua || []) (catUA[u] ||= []).push(b);
  for (const c of CONV) for (const u of c.ua || []) (convUA[u] ||= []).push(c);
  const punts = (l, props) => ({ type: 'FeatureCollection', features: l.filter(b => b.lon).map(b => ({ type: 'Feature', properties: props(b),
    geometry: { type: 'Point', coordinates: [b.lon, b.lat] } })) });
  const dataCurta = d => d ? d.split('-').reverse().map(Number).join('-') : 'sense data';
  const descConveni = c => `núm. ${(c.ids || [c.id]).join(' i ')} (${dataCurta(c.data)}): ${c.tipus || 'conveni'}${c.a_favor_de ? ` a favor del ${c.a_favor_de}` : ''}${c.finalitat ? `, per a ${c.finalitat}` : ''}${c.nota ? `. ${c.nota.replace(/\.$/, '')}` : ''}`;
  const recintes = existsSync(D_('recintes.geojson')) ? await llegeix('recintes.geojson') : { features: [] };
  const recintesOrig = JSON.parse(JSON.stringify(recintes));
  const camp = campDeCorreccio(D_('encaix.json'));
  if (camp) console.log(`  Ordino: correcció de posició amb ${camp.n} mesures`);
  const idDeNom = Object.fromEntries(fitxes.map(f => [f.nom, f.id]));
  corregeixGeoJSON(recintes, camp, f => idDeNom[f.properties.fitxa]);
  // els perímetres dibuixats a mà (/admin/ordino/editor, data/ordino/perimetres-manuals.json): en la posició
  // final, substitueixen els automàtics i es dibuixen sempre
  const recintesAuto = JSON.parse(JSON.stringify(recintes));
  const manuals = existsSync(D_('perimetres-manuals.json')) ? await llegeix('perimetres-manuals.json') : {};
  const nomDeId = Object.fromEntries(fitxes.map(f => [f.id, f.nom]));
  const areaGeo = a => { const k = Math.cos(a[0][1] * Math.PI / 180) ** 2; const p = a.map(c => aMercator(c[0], c[1])); let s = 0;
    for (let i = 0; i < p.length; i++) { const [x1, y1] = p[i], [x2, y2] = p[(i + 1) % p.length]; s += x1 * y2 - x2 * y1; } return Math.abs(s) / 2 * k; };
  const ambManual = new Set(Object.keys(manuals).filter(id => manuals[id] && manuals[id].peces && manuals[id].peces.length && nomDeId[id]));
  recintes.features = recintes.features.filter(f => !ambManual.has(idDeNom[f.properties.fitxa]));
  for (const id of ambManual) for (const a of manuals[id].peces) {
    const an = a[0][0] === a[a.length - 1][0] && a[0][1] === a[a.length - 1][1] ? a : [...a, a[0]];
    recintes.features.push({ type: 'Feature', properties: { etiqueta: nomDeId[id], fitxa: nomDeId[id], manual: true,
      superficie_dibuix: Math.round(areaGeo(an.slice(0, -1)) * 10) / 10 }, geometry: { type: 'Polygon', coordinates: [an] } });
  }
  if (ambManual.size) console.log(`  Ordino: ${ambManual.size} unitats amb el perímetre dibuixat a mà`);
  await mkdir(join(OUT, 'capes'), { recursive: true });

  // ---------------------------------------------------------------- normes i claus de zona
  const DOC = "POUP d'Ordino · Normes urbanístiques (vol. I, text refós de la 1a modificació, amb la 2a modificació)";
  const arts = {};
  for (const a of articles) arts['Article ' + a.n] = { t: a.titol, d: DOC, b: MOD1, u: '', p: String(a.pagina), x: a.apartats };
  // les ordinacions del catàleg comunal (norma/ordino/cataleg-ordinacions/, BOPA núm. 130): «Catàleg, art. N»
  const ORDCAT = existsSync(N_('cataleg-ordinacions/articles.json')) ? JSON.parse(await readFile(N_('cataleg-ordinacions/articles.json'), 'utf8')) : [];
  const artCat = n => `Catàleg, art. ${n}`;
  for (const a of ORDCAT) arts[artCat(a.n)] = { t: a.titol, d: "POUP d'Ordino · Ordinacions del catàleg comunal", b: APROV,
    u: 'https://www.bopa.ad/Documents/Detall?doc=QOU_2025_10_22_10_54_34', p: String(a.pagina), x: a.apartats };
  // l'article del catàleg que regula cada categoria de bé (7: BIC i BI; 8: EPA; 9: inventari comunal)
  const ART_CAT = { BIC: 7, BI: 7, EPA: 8, IC: 9 };
  const claus = {}, valors = {};
  for (const [c, k] of Object.entries(CLAUS)) {
    if (!k.valors.length) continue;
    claus[c] = { n: k.n, f: k.f, a: k.a, t: k.t, co: '' };
    valors[c] = k.valors.map(v => ({ p: v.p, pl: v.pl, no: v.no, a: v.a, r: '', im: [] }));
  }
  const params = { ...encampData.params,
    "Sistema d'ordenació": { b: 'B4', o: 5, et: "Com s'ordena l'edifici", aj: '' },
    'Profunditat edificable': { b: 'B4', o: 35, et: 'Profunditat edificable', aj: "Fins a quina distància del carrer pot arribar l'edifici." },
    'Cessions': { b: 'B3', o: 50, et: 'Terreny que cal cedir', aj: 'La part del terreny de la unitat que passa a ser pública quan es desenvolupa.' } };
  const USOS = [
    ['habitatge', /habitatge|unifamiliar|plurifamiliar/i], ['residencial', /residencial/i], ['hoteler', /hoteler|hotel\b|aparthotel/i],
    ['oficines', /oficines/i], ['comercial', /comer[çc]/i], ['restauracio', /restauraci/i], ['educatiu', /educatiu|docent/i],
    ['cultural', /cultural/i], ['recreatiu', /recreatiu/i], ['esportiu', /esportiu/i], ['sanitari', /sanitari/i], ['social', /\bsocial\b/i],
    ['magatzem', /magatzem/i], ['aparcament', /aparcament/i], ['tallers', /tallers/i], ['rural', /\brural\b|agrícola|ramader/i], ['industrial', /ind[uú]stri/i],
  ];
  const netaClau = c => String(c || '').replace(/[*\/\s]+$/g, '').trim();

  // ---------------------------------------------------------------- unitats
  const ua = [];
  for (const f of fitxes) {
    const cls = f.cls === 'PAU' ? 'SUC' : f.cls;
    const pr = [];
    const posa = (b, o, et, pl) => { if (pl && pl.trim().length > 3) pr.push({ b, o, et, aj: '', pl: pl.trim(), nk: null, c: '', niv: 'fitxa' }); };
    posa('B7', 1, "L'àmbit", [f.descripcio, f.ambit_territorial ? `Àmbit territorial: ${f.ambit_territorial}.` : ''].filter(Boolean).join(' '));
    posa('B7', 2, 'Objectius', (f.objectius || []).join(' '));
    // la taula de sistemes i zones
    const T = f.taula || {}, tot = f.totals || {};
    const sis = (T.sistemes || []).filter(s => s.sup).map(s => `${s.nom.replace(/^Sistema d['’]?/, '').replace(/^Sistema de /, '')} (${s.codi}): ${fmt(s.sup)} m²${s.pct ? ` (${pct(s.pct)})` : ''}`);
    const zon = (T.zones || []).filter(z => z.sup).map(z => `${z.nom.replace(/\s+/g, ' ')} (${z.codi}): ${fmt(z.sup)} m²${z.pct ? ` (${pct(z.pct)})` : ''}`);
    if (sis.length || tot.total_public) posa('B3', 1, 'Sòl públic (sistemes)', `${sis.join('; ')}.${tot.total_public ? ` En total, ${fmt(tot.total_public)} m² (${pct(tot.pct_public)}) de sòl públic estimat.` : ''}`);
    if (zon.length) posa('B3', 2, "Sòl d'aprofitament privat (zones)", `${zon.join('; ')}.${tot.total_privat ? ` En total, ${fmt(tot.total_privat)} m² (${pct(tot.pct_privat)}).` : ''}`);
    const P = f.parametres || {};
    const ed = Object.entries(P).filter(([k]) => /^Edificabilitat neta/.test(k)).map(([k, v]) => `${k}: ${v}`);
    if (P['Sostre màxim estimat']) ed.push(`Sostre màxim estimat: ${P['Sostre màxim estimat']}`);
    if (P["Densitat màxima d'habitatges"] && !/^\s*m²/.test(P["Densitat màxima d'habitatges"])) ed.push(`Densitat màxima: un habitatge per cada ${P["Densitat màxima d'habitatges"].replace('/hab', '')}`);
    posa('B3', 3, 'Edificabilitat', ed.length ? ed.join('. ') + '.' : (P['Edificabilitat (text)'] || ''));
    const cessio = (T.sistemes || []).find(s => /^P-E-A/.test(s.codi));
    if (cessio && cessio.pct_ch) posa('B3', 4, 'Cessió de sistemes', `${pct(cessio.pct_ch)} del sòl (sense comptar comunicacions ni sistema hidrològic): ${fmt(cessio.sup)} m² per a espais lliures, equipaments o aparcaments.`);
    posa('B2', 1, "Usos (fitxa)", [P["Condicions d'ús (text)"], P["Percentatge mínim d'usos no habitatge dins l'àmbit"] ? `Percentatge mínim d'usos que no siguin habitatge dins l'àmbit: ${P["Percentatge mínim d'usos no habitatge dins l'àmbit"].replace(/\s+/g, ' ')}.` : ''].filter(Boolean).join(' '));
    for (const [sec, cont] of Object.entries(f.seccions || {}))
      for (const [k, v] of Object.entries(cont)) {
        if (k === '_text') { posa(/RISCOS/.test(sec) ? 'B8' : 'B7', 9, 'Altres determinacions', v.join(' ')); continue; }
        const a = apartat(k); if (a) posa(a[0], a[1], a[2], v);
      }
    // els apartats ambientals de la fitxa remeten a les ordinacions del catàleg que els regulen (art. 13: valors ambientals; 15: rius)
    for (const p of pr) { if (p.et === 'Medi ambient i paisatge' && arts[artCat(13)]) p.art = artCat(13); if (p.et === 'Rius i torrents' && arts[artCat(15)]) p.art = artCat(15); }
    const fa = (f.seccions?.['PROTECCIONS I RISCOS'] || {})['Factors ambientals i de paisatge'] || '';
    const codisHab = [...new Set([...fa.matchAll(/hàbitats? [^;.]*?codis? ([\d ,i]+)/g)].flatMap(m => m[1].match(/\d+/g) || []))].filter(c => AMB.habitats[c]);
    if (codisHab.length) posa('B8', 4.5, 'Els hàbitats citats', codisHab.map(c => `${c}: ${AMB.habitats[c]}`).join('; ') +
      ". (Codis de la cartografia d'hàbitats; noms de l'annex VII de l'Estudi ambiental estratègic del POUP.)");
    if (/estudi d'impacte ambiental/i.test(fa)) posa('B8', 4.6, "L'estudi d'impacte ambiental del pla parcial",
      "Ha de recollir les recomanacions de l'apartat 7 de l'Estudi ambiental estratègic del POUP (BOPA núm. 130 del 2025): protecció de la flora amenaçada i dels arbres singulars (inventaris florístics, excavacions lluny dels arbres), conservació del sòl agrícola, fauna, connectors ecològics i prevenció d'inundacions, i traçat de la xarxa viària.");
    const bc = catUA[f.nom] || [];
    if (bc.length) {
      posa('B8', 3.5, 'Béns del catàleg dins la unitat', bc.map(b => `${b.nom} (núm. ${b.codi}${b.categoria ? ', ' + b.categoria : ''}${b.nivell ? ', ' + b.nivell.toLowerCase().replace('nivell', 'protecció de nivell') : ''})`).join('; ') + '. Les intervencions en aquests béns han de seguir les ordinacions del catàleg comunal (articles 7 a 11).');
      const ac = [...new Set(bc.map(b => ART_CAT[b.categoria]).filter(Boolean))][0];
      if (ac && arts[artCat(ac)]) pr[pr.length - 1].art = artCat(ac);
    }
    const cv = convUA[f.nom] || [];
    if (cv.length) posa('B7', 8.5, "Convenis signats (annex 2 de la memòria)", (cv.length > 1 ? 'Convenis ' : 'Conveni ') + cv.map(descConveni).join('; ') + '.');
    const zones = [...new Set((T.zones || []).map(z => netaClau(z.codi)).filter(Boolean))];
    const sz = zones.filter(c => claus[c]).map(c => ({ c, n: claus[c].n }));
    const textUsos = sz.map(z => (valors[z.c].find(v => v.p === 'Usos') || {}).no || '').join(' ');
    const us = USOS.filter(([, rx]) => rx.test(textUsos)).map(([k]) => k);
    const sup = f.superficie_m2;
    const res = [
      `${TIPUS[f.cls]}${f.habitat ? ` (${HAB[f.habitat]})` : ''}${sup ? ` de ${fmt(sup)} m²` : ''}${f.ambit_territorial ? `, a ${f.ambit_territorial}` : ''}.`,
      zones.length ? `Sòl privat qualificat com a ${(T.zones || []).filter(z => z.codi).map(z => `${z.codi} (${z.nom.replace(/\s+/g, ' ').toLowerCase()})`).join(' i ')}.` : '',
      (f.objectius || [])[0] ? f.objectius[0].split(/(?<=\.)\s/)[0] : '',
    ].filter(Boolean);
    const av = [];
    if (f.cls === 'SUBLE') av.push({ to: 'atencio', x: 'Sòl urbanitzable: abans de construir-hi cal aprovar un pla parcial i fer la reparcel·lació i la urbanització de la unitat.' });
    if (f.cls === 'SUNC') av.push({ to: 'atencio', x: "Sòl urbà no consolidat: abans d'edificar cal un pla parcial i completar la urbanització i les cessions de la unitat." });
    if (f.cls === 'PAU') av.push({ to: 'info', x: "Polígon d'actuació urbanística: les parcel·les són sòl urbà, però cal completar la urbanització i fer les cessions que diu la fitxa." });
    if (zones.some(z => /^ZU[12]$/.test(z))) av.push({ to: 'info', x: `${MOD2}: a les zones ZU1 i ZU2, una casa unifamiliar pot modificar el terreny natural (croquis 5) si l'alçada màxima es redueix 3 m respecte de la de la clau.` });
    if (f.substitueix) av.push({ to: 'info', x: `Fitxa modificada per la ${MOD1}: substitueix la de l'aprovació definitiva.` });
    if (/risc geològic|allau|esllavissad|arrossegall/i.test(JSON.stringify(f.seccions || {}))) av.push({ to: 'atencio', x: 'La fitxa assenyala riscos naturals a la unitat: mira l\'apartat «Riscos naturals».' });
    const mod = f.origen.startsWith('1a modificació');
    ua.push({ id: f.id, n: f.nom, tf: TIPUS[f.cls],
      fx: [{ idf: f.id, m: mod ? 'M01' : 'POUP', v: 'II', vig: true, b: mod ? MOD1 : APROV, fase: mod ? MOD1 : APROV,
             pg: [...f.pagines, f.planol].filter(Boolean).join(', '), loc: true }],
      parts: [{ vol: 'II', idf: f.id, np: f.nom, cls, tf: TIPUS[f.cls], sup: sup ? fmt(sup) : '', cob: '', edif: '',
        z: [], sz, clau: zones.join(' / '),
        raw: { o: (f.seccions?.["DETERMINACIONS FONAMENTALS DE L'ORDENACIÓ"] || {}).Edificació || '', u: P["Condicions d'ús (text)"] || '',
               g: (f.seccions?.["CONDICIONS DE GESTIÓ I EXECUCIÓ"] || {})["Sistema d'actuació"] || '' },
        av, pr, res, um: '', us }] });
  }
  ua.sort((a, b) => a.n.localeCompare(b.n, 'ca', { numeric: true }));

  // ---------------------------------------------------------------- plànol
  const perFitxa = {}, supDibuix = {};
  const nomAId = Object.fromEntries(fitxes.map(f => [f.nom, f.id]));
  const supFitxa = Object.fromEntries(fitxes.map(f => [f.id, f.superficie_m2]));
  for (const r of recintes.features) { const id = nomAId[r.properties.fitxa]; if (id) supDibuix[id] = (supDibuix[id] || 0) + r.properties.superficie_dibuix; }
  const dubtoses = new Set(Object.keys(supDibuix).filter(id => supFitxa[id] && (supDibuix[id] / supFitxa[id] > 1.4 || supDibuix[id] / supFitxa[id] < 0.4)));
  const revisio = existsSync(D_('revisio.json')) ? await llegeix('revisio.json') : {};
  const amaga = id => ambManual.has(id) ? false : revisio[id] && revisio[id].v === 'malament' ? true : revisio[id] && revisio[id].v === 'correcte' ? false : dubtoses.has(id);
  for (const r of recintes.features) { const id = nomAId[r.properties.fitxa]; if (!id || amaga(id)) continue; (perFitxa[id] ||= []).push(r.geometry.coordinates[0]); }
  if (dubtoses.size) console.log(`  Ordino: sense dibuixar per dubtoses: ${[...dubtoses].join(', ')}`);

  // el cadastre del Comú (com scripts/parroquies.mjs): parcel·les, edificis i codis, amb l'informe del Comú
  const CAPES = [
    { i: 'parcelles', n: 'Parcel·les del cadastre', c: '#8C6A4F', o: 20, m: 2, p: true, k: true, e: false, cerca: ['codi', 'referència cadastral', 'adreça', 'nom'] },
    { i: 'edificis', n: 'Edificis del cadastre', c: '#55606E', o: 21, m: 3, p: true, k: true, e: false, cerca: ['codi', 'referència cadastral', 'adreça', 'nom'] },
    { i: 'cataleg', n: 'Béns del catàleg comunal', c: '#B3412B', o: 35, m: 6, p: true, k: false, e: false, cerca: ['codi', 'nom'],
      f: "POUP d'Ordino, revisió excepcional (BOPA núm. 130 del 2025): catàleg comunal de béns protegits" },
    { i: 'convenis', n: 'Convenis urbanístics', c: '#6B4FA0', o: 36, m: 6, p: true, k: false, e: false, cerca: ['conveni'],
      f: "POUP d'Ordino, revisió excepcional (BOPA núm. 130 del 2025): annex 2 de la memòria, convenis" },
    { i: 'codis', n: 'Codis cadastrals', c: '#3B3F45', o: 30, m: 30, p: true, k: false, e: true, a: ['parcelles'] },
  ];
  const geo = {
    cataleg: punts(CAT, b => ({ nom: b.nom, codi: b.codi, tipus: b.tipus || '', categoria: b.categoria || '', 'protecció': b.nivell || '' })),
    convenis: punts(CONV, c => ({ nom: `Conveni núm. ${(c.ids || [c.id]).join(' i ')}`, conveni: `Conveni ${(c.ids || [c.id]).join(' i ')}`,
      data: dataCurta(c.data), tipus: c.tipus || '', 'a favor de': c.a_favor_de || '', finalitat: c.finalitat || '', tram: c.tram || '',
      'parcel·les': (c['parcel·les'] || []).join(', ') })),
  };
  for (const c of CAPES) geo[c.i] ||= JSON.parse(await readFile(D_(`cadastre/${c.i}.geojson`), 'utf8'));
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  const amplia = c => { if (typeof c[0] === 'number') { const [x, y] = aMercator(c[0], c[1]);
    if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; } else c.forEach(amplia); };
  geo.parcelles.features.forEach(f => amplia(f.geometry.coordinates));
  const o = [Math.round((x0 + x1) / 2), Math.round((y0 + y1) / 2)];
  const mapaUa = {};
  for (const [id, anells] of Object.entries(perFitxa))
    mapaUa[id] = anells.map(a => deltes(simplifica(a.slice(0, -1).map(c => aMercator(c[0], c[1])), 0.8), o)).filter(d => d.length >= 6);
  const capes = [], cerca = [];
  for (const c of CAPES) {
    const cos = JSON.stringify(formesDeGeoJSON(geo[c.i], o, c.i));
    await writeFile(join(OUT, 'capes', `${c.i}.json`), cos);
    capes.push({ i: c.i, n: c.n, c: c.c, o: c.o, p: c.p, m: c.m, a: c.a || [], k: c.k, f: c.f || FONT_CAD, e: c.e, u: `capes/${c.i}.json?v=${v8(cos)}` });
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
    home_titol: "El POUP d'Ordino",
    home_subtitol: "Consulta què diu el Pla d'Ordenació i Urbanisme Parroquial d'Ordino (revisió excepcional del 2025) sobre qualsevol unitat d'actuació, en llenguatge planer, amb el plànol i el cadastre del Comú.",
    cerca_placeholder: "Unitat (PAU, SUNC, SUBLE), codi de parcel·la o adreça",
    cerca_ajuda: "Busca la unitat pel codi (per exemple «SUBLE 14b», «SUNC 02A» o «PAU B»), o una parcel·la o un edifici pel codi, la referència cadastral o l'adreça.",
    peu_credits: "Projecte independent · Dades del POUP d'Ordino (revisió excepcional, BOPA núm. 130 del 2025, amb la 1a i la 2a modificació, BOPA núm. 46 i 141 del 2026) i del cadastre del Comú d'Ordino",
    ua_intro: '', avis_bopa: "L'únic text vàlid és el publicat oficialment.",
    btn_fitxa_bopa: 'Fitxa original (PDF)',
    planol_nota: "Plànol de qualificació de la fitxa (POUP d'Ordino, volum II).",
    historic_nota: "La revisió excepcional del POUP d'Ordino es va aprovar definitivament el novembre del 2025 (BOPA núm. 130). La 1a modificació (BOPA núm. 46 del 2026) en refon les normes, uneix les UA 14a i 14b i modifica la 14c; la 2a modificació (BOPA núm. 141 del 2026) permet modificar el terreny per a cases unifamiliars a les zones ZU1 i ZU2." };
  const nUA = ua.length, nDib = Object.keys(mapaUa).length;
  const titol = "POUP Ordino · Pla urbanístic d'Ordino: unitats d'actuació, plànol i cadastre";
  const desc = `Consulta el POUP d'Ordino (revisió excepcional del 2025): què diu de cada una de les ${nUA} unitats d'actuació (PAU, SUNC i SUBLE), amb el plànol, la fitxa i el cadastre del Comú.`;
  const glossari = [
    ["Unitat d'actuació (UA)", "L'àmbit en què el pla divideix el sòl urbà no consolidat i l'urbanitzable. Cada unitat té una fitxa amb la superfície, les zones, les cessions i les condicions per desenvolupar-la."],
    ["Polígon d'actuació urbanística (PAU)", "Un tros de sòl urbà consolidat on encara cal completar la urbanització o fer cessions abans d'obtenir la condició de solar."],
    ['Hàbitat urbà i hàbitat rural', "El POUP d'Ordino separa les unitats dels nuclis (hàbitat urbà) de les de baixa densitat al territori (hàbitat rural, zones de protecció rural ZP)."],
    ['Sòl urbà no consolidat (SUNC)', "Sòl urbà on falta urbanització o cessions: cal un pla parcial abans d'edificar."],
    ['Sòl urbanitzable (SUBLE)', "Sòl que es pot urbanitzar, però abans cal un pla parcial que l'ordeni."],
    ['Pla parcial', "El document que ordena una unitat: carrers, parcel·les, cessions i edificabilitat."],
    ['Cessió', "La part del terreny que s'ha de donar al Comú (carrers, espais lliures, equipaments, aparcaments) quan es desenvolupa la unitat."],
    ['Edificabilitat neta', "Els metres quadrats de sostre que es poden construir per cada metre quadrat de sòl privat (m²st/m²s)."],
  ].map(([t, d]) => ({ t, d }));
  const data = { pool: [], cfg: { site_url: `${SITE}/ordino`, normativa_pdf: 'normes.pdf' }, T,
    blocs: encampData.blocs, params, claus, variants: {}, valors, arts, ua, convenis: [], glossari,
    mapa: { o, ua: mapaUa, n: nDib, cerca: `capes/cerca.json?v=${v8(cosCerca)}` }, capes,
    parroquia: { id: 'ordino', nom: 'Ordino', de: "d'Ordino", pla: 'POUP', informe: TG, visor: VISOR, font: FONT_CAD, titol, desc },
    generat: new Date().toISOString() };
  await writeFile(join(OUT, 'data.json'), JSON.stringify(data));

  // ---------------------------------------------------------------- fitxers
  for (const f of appFitxers) await cp(f, join(OUT, f.split('/').pop()));
  const ST = join(ARREL, 'static', 'ordino');
  if (existsSync(ST)) await cp(ST, OUT, { recursive: true });

  // ---------------------------------------------------------------- pàgines
  const ld = (t, u, d) => `<script type="application/ld+json">${JSON.stringify({ '@context': 'https://schema.org', '@type': 'WebPage',
    name: t, url: u, inLanguage: 'ca', description: d, isPartOf: { '@type': 'WebSite', name: 'Urbacad', url: SITE + '/' },
    about: { '@type': 'AdministrativeArea', name: 'Ordino', containedInPlace: { '@type': 'Country', name: 'Andorra' } } }).replace(/</g, '\\u003c')}</script>`;
  const pagina = (t, d, cami, pre) => plantilla
    .replace('<base href="/encamp/">', '<base href="/ordino/">')
    .replace(/<title>[^<]*<\/title>/, `<title>${esc(t)}</title>`)
    .replace(/(<meta name="description" content=")[^"]*/, `$1${esc(d)}`)
    .replace(/(<link rel="canonical" href=")[^"]*/, `$1${SITE}/ordino${cami}`)
    .replace(/(<meta property="og:title" content=")[^"]*/, `$1${esc(t)}`)
    .replace(/(<meta property="og:description" content=")[^"]*/, `$1${esc(d)}`)
    .replace(/(<meta property="og:url" content=")[^"]*/, `$1${SITE}/ordino${cami}`)
    .replace(/(<meta property="og:image" content=")[^"]*/, `$1${SITE}/og.jpg`)
    .replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>/g, '')
    .replace('</head>', ld(t, `${SITE}/ordino${cami}`, d) + '\n</head>')
    .replace('<span>Urbacad <small>Encamp</small></span>', '<span>Urbacad <small>Ordino</small></span>')
    .replace('<b>Urbacad · Encamp</b>', '<b>Urbacad · Ordino</b>')
    .replace(/\s*<a class="gran" href="esquema\.html">[\s\S]*?<\/a>/, '')
    .replace(/<div class="pre">[\s\S]*?<\/div><\/main>/, `<div class="pre">${pre}</div></main>`);
  const llista = ua.map(u => `<li><a href="ua/${encodeURIComponent(u.id)}">${esc(u.n)}</a></li>`).join('');
  await writeFile(join(OUT, 'index.html'), pagina(titol, desc, '/', `<h1>El POUP d'Ordino</h1><p>${esc(T.home_subtitol)}</p>
<h2>Unitats d'actuació</h2><ul>${llista}</ul><p><a href="${esc(VISOR)}">Visor de cadastre del Comú d'Ordino</a> · <a href="/">Totes les parròquies</a></p>`));
  const dExp = "Pinta el plànol d'Ordino segons la classificació del sòl de cada unitat d'actuació del POUP (PAU, SUNC, SUBLE).";
  await writeFile(join(OUT, 'explora.html'), pagina("Explora el POUP d'Ordino · Mapa de les unitats d'actuació", dExp, '/explora',
    `<h1>Explora el pla</h1><p>${esc(dExp)}</p><p><a href="./">Tornar al plànol i al cercador</a></p>`));
  await mkdir(join(OUT, 'ua'), { recursive: true });
  for (const u of ua) {
    const P = u.parts[0], f = fitxes.find(x => x.id === u.id);
    const t = `${u.n} · Unitat d'actuació · POUP Ordino`;
    const d = `${u.n} (Ordino${f.ambit_territorial && f.ambit_territorial !== 'Ordino' ? ', ' + f.ambit_territorial : ''}): ${u.tf.toLowerCase()}${P.sup ? ', ' + P.sup + ' m²' : ''}${P.clau ? ', zones ' + P.clau : ''}. Què diu el POUP d'Ordino: cessions, edificabilitat, condicions i plànol.`.slice(0, 300);
    const cos = `<p><a href="./">← Totes les unitats</a></p><h1>${esc(u.n)}</h1>
<p>${esc(u.tf)} del Pla d'Ordenació i Urbanisme Parroquial d'Ordino.</p>
${P.res.map(r => `<p>${esc(r)}</p>`).join('')}
${P.pr.map(x => `<h2>${esc(x.et)}</h2><p>${esc(x.pl)}</p>`).join('\n')}
<p><img src="planols/${esc(u.id)}.webp" alt="Plànol de la unitat ${esc(u.n)}" width="600" loading="lazy"></p>`;
    await writeFile(join(OUT, 'ua', `${u.id}.html`), pagina(t, d, '/ua/' + encodeURIComponent(u.id), cos));
  }
  // les eines d'administració (/admin/ordino/…): les mateixes de Canillo, amb les dades d'Ordino
  const perOrdino = h => h.replace(/canillo/g, 'ordino').replace(/Canillo/g, 'Ordino').replace(/Fitxa del BOPA/g, 'Fitxa original')
    .replace(/modificació 5 del POUPC/g, "POUP d'Ordino, volum II").replace(/POUPC/g, "POUP d'Ordino");
  const anellsDe = {};
  for (const r of recintes.features) { const id = nomAId[r.properties.fitxa]; if (id) (anellsDe[id] ||= []).push(r.geometry.coordinates[0].map(c => [+c[0].toFixed(6), +c[1].toFixed(6)])); }
  const rev = fitxes.map(f => {
    const dib = supDibuix[f.id] || 0, sup = f.superficie_m2;
    const dif = dib && sup ? (dib / sup - 1) * 100 : null;
    const estat = !anellsDe[f.id] ? 'sense' : dubtoses.has(f.id) ? 'amagada' : dif != null && Math.abs(dif) >= 5 ? 'desviada' : 'be';
    return { id: f.id, n: f.nom, cls: f.cls, sup, dib: dib || null, dif, estat, anells: anellsDe[f.id] || [], subs: [] };
  }).sort((a, b) => a.n.localeCompare(b.n, 'ca', { numeric: true }));
  await writeFile(join(OUT, 'recintes.html'), perOrdino(await readFile(join(ARREL, 'src', 'canillo-recintes.html'), 'utf8'))
    .replace('__DADES__', () => JSON.stringify({ ua: rev, rev: revisio }).replace(/</g, '\\u003c')));
  const encaix = existsSync(D_('encaix.json')) ? await llegeix('encaix.json') : {};
  const aRel = a => a.map(c => { const [x, y] = aMercator(c[0], c[1]); return [Math.round((x - o[0]) * 10) / 10, Math.round((y - o[1]) * 10) / 10]; });
  const uaE = {};
  for (const r of recintesOrig.features) { const id = nomAId[r.properties.fitxa]; if (id) (uaE[id] ||= []).push(aRel(r.geometry.coordinates[0])); }
  const centre = an => { const p = an.flat(); return [p.reduce((s, q) => s + q[0], 0) / p.length, p.reduce((s, q) => s + q[1], 0) / p.length]; };
  const bones = rev.filter(u => u.estat === 'be' && uaE[u.id]).map(u => ({ id: u.id, c: centre(uaE[u.id]) }));
  const tria = bones.length ? [bones[0]] : [];
  while (tria.length < Math.min(20, bones.length)) {
    let millor = null, dm = -1;
    for (const b of bones) { if (tria.includes(b)) continue;
      const dd = Math.min(...tria.map(t => Math.hypot(t.c[0] - b.c[0], t.c[1] - b.c[1]))); if (dd > dm) { dm = dd; millor = b; } }
    tria.push(millor);
  }
  await mkdir(join(DIST, 'admin', 'ordino'), { recursive: true });
  await writeFile(join(DIST, 'admin', 'ordino', 'encaix-parcelles.json'), JSON.stringify(geo.parcelles.features
    .filter(f => f.geometry && f.geometry.type === 'Polygon').map(f => aRel(f.geometry.coordinates[0]))));
  await writeFile(join(OUT, 'encaix.html'), perOrdino(await readFile(join(ARREL, 'src', 'canillo-encaix.html'), 'utf8'))
    .replace('__DADES__', () => JSON.stringify({ o, ua: rev.filter(u => uaE[u.id]).map(u => ({ id: u.id, n: u.n, a: uaE[u.id] })),
      suggerides: tria.map(t => t.id), encaix }).replace(/</g, '\\u003c')));

  // l'editor de perímetres (/admin/ordino/editor): el mateix de Canillo
  const autoDe = {};
  for (const r of recintesAuto.features) { const id = nomAId[r.properties.fitxa]; if (id) (autoDe[id] ||= []).push(aRel(r.geometry.coordinates[0]).slice(0, -1)); }
  const dadesEd = { o, manuals, parcelles: '/admin/ordino/editor-parcelles.json',
    ua: rev.map(u => ({ id: u.id, n: u.n, sup: u.sup, dif: u.dif, a: autoDe[u.id] || [], rev: (revisio[u.id] || {}).v || '', nota: (revisio[u.id] || {}).nota || '',
      planol: `planols/${encodeURIComponent(u.id)}.webp`, pdf: `fitxes/${encodeURIComponent(u.id)}.pdf`, web: `ua/${encodeURIComponent(u.id)}` })) };
  await writeFile(join(DIST, 'admin', 'ordino', 'editor-parcelles.json'), JSON.stringify(geo.parcelles.features
    .filter(f => f.geometry && f.geometry.type === 'Polygon').map(f => aRel(f.geometry.coordinates[0]).slice(0, -1))));
  await writeFile(join(OUT, 'editor.html'), perOrdino(await readFile(join(ARREL, 'src', 'canillo-editor.html'), 'utf8'))
    .replace('__DADES__', () => JSON.stringify(dadesEd).replace(/</g, '\\u003c')));

  const url = c => `<url><loc>${SITE}/ordino${c}</loc></url>`;
  await writeFile(join(OUT, 'sitemap.xml'), `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${[url('/'), url('/explora'), ...ua.map(u => url('/ua/' + encodeURIComponent(u.id)))].join('\n')}
</urlset>
`);
  return { id: 'ordino', nom: 'Ordino', unitats: nUA, dibuixades: nDib, parcelles: geo.parcelles.features.length };
}
