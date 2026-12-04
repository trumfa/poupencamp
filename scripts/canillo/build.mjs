// La web del POUP de Canillo (urbacad.ad/canillo): la mateixa aplicació que Encamp, amb les dades
// que surten del text refós de la modificació 5 del POUPC (BOPA núm. 33 del 2026).
//
// Llegeix data/canillo/ (fitxes.json, articles.json, claus.json, recintes.geojson, cadastre/) i
// static/canillo/ (PDF de les fitxes i de les normes, plànols en imatge), i escriu dist/canillo/:
// data.json, les capes, una pàgina estàtica per unitat (per als cercadors), index.html, explora.html
// i sitemap.xml. La crida scripts/cloudflare.mjs amb la pàgina d'Encamp com a plantilla.
//
// Com s'han fet les dades d'entrada: scripts/canillo/*.py (README, apartat «Canillo»).
import { cp, mkdir, readFile, writeFile, readdir } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import { aMercator, simplifica, deltes, formesDeGeoJSON } from '../geo.mjs';
import { campDeCorreccio, corregeixGeoJSON } from './ajust.mjs';

const v8 = t => createHash('sha1').update(t).digest('hex').slice(0, 8);
const esc = t => String(t ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const fmt = n => n == null ? '' : Math.round(n).toLocaleString('ca-ES').replace(/\s/g, '.');
const BOPA = "BOPA núm. 33, 1 d'abril del 2026";
const DOC = 'POUPC · Normes urbanístiques (text refós, modificació 5)';

// apartats de la fitxa → apartats de la web (bloc, ordre, títol)
const AP = {
  'ÀMBIT': ['B7', 1, "L'àmbit"], 'OBJECTIUS': ['B7', 2, 'Objectius'],
  'Sistema viari': ['B7', 3, 'Carrers i accessos'], 'Cessió': ['B7', 4, 'Cessions'], 'Cessions': ['B7', 4, 'Cessions'],
  'CONDICIONS DE GESTIÓ': ['B7', 5, 'Gestió'], 'Altres condicions': ['B7', 6, 'Altres condicions'],
  'Condicions d’ordenació i de l’edificació': ['B4', 1, "Ordenació de l'edificació (fitxa)"],
  'Condicions d’ordenació i edificació': ['B4', 1, "Ordenació de l'edificació (fitxa)"],
  'Condicions d’edificació': ['B4', 2, "Condicions d'edificació (fitxa)"],
  'Condicions d’ús': ['B2', 1, "Usos (fitxa)"],
  "Pla sectorial d'infraestructures energètiques d'Andorra": ['B8', 5, 'Línia elèctrica (PSIEA)'],
  'RISCOS': ['B8', 1, 'Riscos naturals'], 'HIDROGRAFIA': ['B8', 2, 'Rius i torrents'],
  'PATRIMONI CULTURAL': ['B8', 3, 'Patrimoni cultural'], 'FACTORS AMBIENTALS': ['B8', 4, 'Medi ambient'],
  'FACTORS AMBIENTALS, RISCOS I HIDROLOGIA': ['B8', 4, 'Medi ambient i riscos'],
  'ALTRES DETERMINACIONS': ['B7', 7, 'Altres determinacions'], 'OBSERVACIONS': ['B7', 8, 'Observacions'],
};
// el paràgraf genèric dels factors ambientals és el mateix a totes les fitxes: només es deixa el que és propi
const generic = t => t.replace(/Per al correcte desenvolupament[^.]*?(?:ambiental|biològica i de sostenibilitat ambiental)\./, '').trim();

const USOS = [
  ['habitatge', /habitatge|unifamiliar|plurifamiliar|plurihabitatge|unihabitatge/i], ['residencial', /residencial/i],
  ['hoteler', /hoteler|hotel\b|aparthotel/i], ['oficines', /oficines/i], ['comercial', /comer[çc]/i],
  ['restauracio', /restauraci/i], ['educatiu', /educatiu/i], ['cultural', /cultural/i], ['recreatiu', /recreatiu/i],
  ['esportiu', /esportiu/i], ['sanitari', /sanitari/i], ['social', /\bsocial\b/i], ['magatzem', /magatzem/i],
  ['aparcament', /aparcament/i], ['tallers', /tallers/i], ['estacions', /estació de servei|estacions de servei/i],
  ['rural', /\brural\b|agrícola/i], ['industrial', /ind[uú]stria/i],
];
const TIPUS = { PA: "Polígon d'actuació", SUC: 'UA de sòl urbà consolidat', SUNC: 'UA de sòl urbà no consolidat', SUBLE: 'UA de sòl urbanitzable' };

export async function generaCanillo({ ARREL, DIST, SITE, plantilla, encampData, appFitxers }) {
  // la norma (articles, claus, fitxes) és a norma/canillo/ (vegeu norma/INSTRUCCIONS.md); la resta, a data/canillo/
  const D_ = p => /^(articles|claus|fitxes)\.json$/.test(p) ? join(ARREL, 'norma', 'canillo', p) : join(ARREL, 'data', 'canillo', p);
  const OUT = join(DIST, 'canillo');
  const llegeix = async p => JSON.parse(await readFile(D_(p), 'utf8'));
  const fitxes = await llegeix('fitxes.json'), articles = await llegeix('articles.json');
  const { claus: CLAUS } = await llegeix('claus.json');
  // modificacions en tràmit (norma/canillo/document.json, estat_tramit): avís a les fitxes i claus afectades
  const DOCJ = JSON.parse(await readFile(join(ARREL, 'norma', 'canillo', 'document.json'), 'utf8'));
  const TRAMIT = DOCJ.estat_tramit || [];
  // plans parcials, reparcel·lacions, convenis i equivalents de la cessió (norma/canillo/taules/, scripts/canillo/gestio.py)
  const taula = async n => { const f = join(ARREL, 'norma', 'canillo', 'taules', n + '.json'); return existsSync(f) ? JSON.parse(await readFile(f, 'utf8')).files : []; };
  const perUA = rows => rows.reduce((m, r) => { if (r.id_ua) (m[r.id_ua] ||= []).push(r); return m; }, {});
  const DVS = await taula('definicio_volumetrica'), DVUA = perUA(DVS);
  const PPS = perUA(await taula('plans_parcials')), GEST = perUA(await taula('gestio')), EQUIV = perUA(await taula('equivalents'));
  // l'ordinació de la clau 7 (construccions provisionals en sòl urbanitzable), norma/canillo/ordinacio-clau-7/
  const D7 = join(ARREL, 'norma', 'canillo', 'ordinacio-clau-7');
  const ORD7 = existsSync(join(D7, 'articles.json')) ? JSON.parse(await readFile(join(D7, 'articles.json'), 'utf8')) : [];
  const ORD7_DOC = ORD7.length ? JSON.parse(await readFile(join(D7, 'document.json'), 'utf8')) : null;
  const refTramit = t => { const f = DOCJ.fonts.find(x => x.id === t.per) || {}; const b = f.bopa || {};
    return `La modificació ${t.per.replace(/^M0?/, '')} del POUPC, en tràmit (BOPA núm. ${b.num} del ${b.data ? b.data.split('-').reverse().map(Number).join('-') : ''})`; };
  const recintes = existsSync(D_('recintes.geojson')) ? await llegeix('recintes.geojson') : { features: [] };
  // la correcció mesurada a mà sobre l'ortofoto (data/canillo/encaix.json, vegeu ajust.mjs): s'aplica
  // a tot el que es dibuixa; l'eina d'encaix treballa sobre les posicions originals
  const recintesOrig = JSON.parse(JSON.stringify(recintes));
  const camp = campDeCorreccio(D_('encaix.json'));
  if (camp) console.log(`  Canillo: correcció de posició amb ${camp.n} mesures (mitjana ${camp.mitjana.map(v => v.toFixed(1)).join(', ')} m, escala ${((camp.escala - 1) * 100).toFixed(2)} %, gir ${camp.gir.toFixed(2)}°)`);
  const idDeNom = Object.fromEntries(fitxes.map(f => [f.nom, f.id]));
  corregeixGeoJSON(recintes, camp, f => idDeNom[f.properties.fitxa]);
  // els perímetres dibuixats a mà a l'editor (/admin/canillo/editor, data/canillo/perimetres-manuals.json):
  // ja són en la posició final, substitueixen els automàtics i es dibuixen sempre
  const recintesAuto = JSON.parse(JSON.stringify(recintes));
  const manuals = existsSync(D_('perimetres-manuals.json')) ? await llegeix('perimetres-manuals.json') : {};
  const nomDeId = Object.fromEntries(fitxes.map(f => [f.id, f.nom]));
  const areaGeo = a => { const k = Math.cos(a[0][1] * Math.PI / 180) ** 2; const p = a.map(c => aMercator(c[0], c[1])); let s = 0;
    for (let i = 0; i < p.length; i++) { const [x1, y1] = p[i], [x2, y2] = p[(i + 1) % p.length]; s += x1 * y2 - x2 * y1; } return Math.abs(s) / 2 * k; };
  const ambManual = new Set(Object.keys(manuals).filter(id => manuals[id] && manuals[id].peces && manuals[id].peces.length && nomDeId[id]));
  recintes.features = recintes.features.filter(f => !ambManual.has(idDeNom[f.properties.fitxa]));
  for (const id of ambManual) for (const a of manuals[id].peces) {
    const an = a[0][0] === a[a.length - 1][0] && a[0][1] === a[a.length - 1][1] ? a : [...a, a[0]];
    recintes.features.push({ type: 'Feature', properties: { etiqueta: nomDeId[id], fitxa: nomDeId[id], subunitat: null, manual: true,
      superficie_dibuix: Math.round(areaGeo(an.slice(0, -1)) * 10) / 10 }, geometry: { type: 'Polygon', coordinates: [an] } });
  }
  if (ambManual.size) console.log(`  Canillo: ${ambManual.size} unitats amb el perímetre dibuixat a mà`);
  await mkdir(join(OUT, 'capes'), { recursive: true });

  // ---------------------------------------------------------------- normes
  const arts = {};
  for (const a of articles) arts['Article ' + a.n] = { t: a.titol, d: DOC, b: BOPA, u: '', p: String(a.pagina - 5), x: a.apartats };
  const artOrd7 = n => typeof n === 'number' ? `Ordinació clau 7, art. ${n}` : `Ordinació clau 7, ${n}`;
  for (const a of ORD7) arts[artOrd7(a.n)] = { t: a.titol, d: "Ordinació de les construccions provisionals en clau 7 (26-3-2026)",
    b: "BOPA núm. 33, 1 d'abril del 2026", u: ORD7_DOC.fonts[0].url, p: String(a.pagina), x: a.apartats };
  const claus = {}, valors = {};
  for (const [c, k] of Object.entries(CLAUS)) {
    const coef = (k.valors.find(v => v.p === "Coeficient màxim d'edificabilitat" && /0,80/.test(v.pl)) ? '0,80' : '');
    claus[c] = { n: k.n, f: k.f, a: k.a, t: k.t, co: coef };
    valors[c] = k.valors.map(v => ({ p: v.p, pl: v.pl, no: v.no, a: v.a, r: '', im: [] }));
  }
  const params = { ...encampData.params,
    "Sistema d'ordenació": { b: 'B4', o: 5, et: "Com s'ordena l'edifici", aj: '' },
    'Cessions': { b: 'B7', o: 50, et: 'Terreny que cal cedir', aj: 'El percentatge del terreny de la unitat que passa a ser públic quan es desenvolupa.' } };
  params['Alçades reguladores'] = { ...params['Alçades reguladores'], et: 'Alçada màxima (plantes)' };

  // ---------------------------------------------------------------- unitats
  const ua = [];
  for (const f of fitxes) {
    const cls = f.classificacio, sz = (f.claus || []).filter(c => CLAUS[c]).map(c => ({ c, n: CLAUS[c].n }));
    const pr = [];
    const posa = (k, text) => {
      const [b, o, et] = AP[k] || []; if (!b || !text) return;
      const t = k.startsWith('FACTORS') ? generic(text) : text;
      // les frases que només remeten a la clau ja surten a «Les teves claus»: no es repeteixen
      if (/^Es regularà segons els usos definits en la clau/i.test(t) && t.length < 160) return;
      if (/^L'edificació en aquest(a|es) unitat(s)? d'actuació es regularà segons [^.]*\.?\s*S'identifica en els plànols d'ordenació amb la clau [\d.]+\.?$/i.test(t)) return;
      if (t && t.length > 3) pr.push({ b, o, et, aj: '', pl: t, nk: null, c: '', niv: 'fitxa' });
    };
    for (const [k, t] of Object.entries(f.apartats || {})) posa(k, t);
    for (const [k, t] of Object.entries(f.condicions || {})) posa(k, t);
    const sup = f.superficie_m2;
    const nomsClaus = sz.map(z => `${z.c} (${z.n.toLowerCase()})`);
    const res = [
      `${TIPUS[f.cls] || 'Unitat d\'actuació'}${sup ? ` de ${fmt(sup)} m²` : ''}${f.cls === 'PA' ? ' en sòl urbà consolidat' : ''}.`,
      nomsClaus.length ? `L'edificació es regula per la clau ${nomsClaus.join(' i ')} de les normes urbanístiques.`
        : (/plànols d'ordenació/i.test(JSON.stringify(f.condicions || {})) ? "L'edificació es regula per les zones que marquen els plànols d'ordenació (sèrie O.4)." : ''),
      (f.apartats || {}).OBJECTIUS ? f.apartats.OBJECTIUS.split(/(?<=\.)\s/)[0] : '',
    ].filter(Boolean);
    const av = [];
    if (cls === 'SUBLE' || cls === 'SUBLEc') av.push({ to: 'atencio', x: "Sòl urbanitzable: abans de construir-hi cal aprovar un pla parcial i fer la reparcel·lació i la urbanització de la unitat." });
    if (cls === 'SUNC') av.push({ to: 'atencio', x: "Sòl urbà no consolidat: abans d'edificar cal completar la urbanització i les cessions de la unitat (normalment, amb un pla parcial)." });
    if (f.cls === 'PA') av.push({ to: 'info', x: "Polígon d'actuació: les parcel·les ja són sòl urbà, però cal completar la urbanització i fer les cessions que diu la fitxa." });
    if (/gran moviment del Forn/i.test(JSON.stringify(f.apartats || {}))) av.push({ to: 'atencio', x: "Dins de l'àmbit de l'estudi del gran moviment del Forn: cal tenir-ne en compte les restriccions per edificar." });
    if (f.pla_parcial && !(PPS[f.id] || []).some(p => p.estat === 'aprovat')) av.push({ to: 'info', x: 'La unitat ja té un pla parcial aprovat: valen les condicions més restrictives entre el pla parcial i la clau.' });
    if (f.superficie_nota) av.push({ to: 'info', x: f.superficie_nota });
    // gestió: plans parcials, reparcel·lacions i convenis publicats al BOPA
    for (const p of PPS[f.id] || []) {
      const aprovat = p.estat === 'aprovat';
      pr.push({ b: 'B7', o: 9, et: 'Pla parcial', aj: '', nk: null, c: '', niv: 'fitxa',
        pl: `${aprovat ? `Pla parcial aprovat pel decret del ${p.decret}` : `Pla parcial en informació pública (edicte del ${p.decret})`} (BOPA núm. ${p.bopa_num}, ${p.bopa_data}), ${p.ambit}. ${p.nota || ''}`.trim() });
      av.push(aprovat ? { to: 'info', x: `Aquesta unitat ja té el pla parcial aprovat (BOPA núm. ${p.bopa_num}, ${p.bopa_data}). Abans d'edificar cal la reparcel·lació i la urbanització que preveu el pla.` }
                      : { to: 'atencio', x: `El pla parcial d'aquesta unitat és en informació pública (BOPA núm. ${p.bopa_num}, ${p.bopa_data}): encara no és aprovat.` });
    }
    for (const g of GEST[f.id] || [])
      pr.push({ b: 'B7', o: 10, et: g.tipus[0].toUpperCase() + g.tipus.slice(1), aj: '', nk: null, c: '', niv: 'fitxa',
        pl: `${g.que} ${/conveni/.test(g.tipus) ? `Edicte d'informació pública del ${g.decret}` : `Aprovada pel decret del ${g.decret}`} (BOPA núm. ${g.bopa_num}, ${g.bopa_data}). ${g.obligacions || ''}`.trim() });
    const dv = DVUA[f.id] || [];
    if (dv.length) pr.push({ b: 'B4', o: 8, et: 'Definició volumètrica aprovada', aj: "Ordinació del Comú que fixa el volum d'un projecte concret, en lloc dels paràmetres generals de la clau.", nk: null, c: '', niv: 'fitxa', art: 'Article 108',
      pl: dv.map(d => `${d.projecte}${d.lloc ? ` (${d.lloc}${d.parceles ? ', parcel·les ' + d.parceles.split(' ').join(' i ') : ''})` : ''}: edicte del ${d.edicte}, BOPA núm. ${d.bopa_num} (${d.bopa_data}).`).join(' ') });
    const eq = EQUIV[f.id] || [];
    if (eq.length) pr.push({ b: 'B7', o: 11, et: 'Equivalent econòmic de la cessió', aj: "Quan el Comú accepta que la cessió es pagui en diners en lloc de terreny, aquest és el preu per m² de sostre.", nk: null, c: '', niv: 'fitxa', art: 'Article 124',
      pl: (eq.some(e => e.nom_2024 !== f.nom) ? `Al decret hi surt com a «${[...new Set(eq.map(e => e.nom_2024))].join('», «')}». ` : '')
        + eq.map(e => `${eq.length > 1 ? `clau ${e.clau_2024}: ` : ''}${e.eur_m2_sostre} €/m² de sostre`).join('; ')
        + `. Decret del ${eq[0].decret} (BOPA núm. ${eq[0].bopa_num}, ${eq[0].bopa_data})${eq.length > 1 ? '; les claus són les de la revisió del 2023' : ''}.` });
    // construccions provisionals en sòl urbanitzable amb clau 7: l'ordinació del 2026
    if (ORD7.length && /^SUBLE/.test(cls) && (f.claus || []).some(c => /^7/.test(c))) {
      pr.push({ b: 'B4', o: 9, et: 'Construccions provisionals (clau 7)', aj: "Regles de l'ordinació del 26-3-2026 per a les bordes i construccions provisionals en zona de protecció.", nk: null, c: '', niv: 'fitxa', art: artOrd7(5),
        pl: "Parcel·la de 6.000 a 12.000 m²: fins a 100 m² d'ocupació (un volum, o principal i annex); de més de 12.000 m²: fins a 150 m². Alçada màxima de 7 m fins al carener, planta baixa i sota coberta (i un soterrani del tot enterrat). A 4 m de tots els límits de la parcel·la. Coberta de pissarra a dues aigües (40-45 %), façanes de pedra, fusteries de fusta. No es poden obrir accessos nous ni fer murs de tanca nous; el prat s'ha de mantenir. Les construccions anteriors al 1980 no es poden ampliar ni enderrocar." });
    }
    for (const t of TRAMIT) {
      const kc = (f.claus || []).filter(c => (t.claus || []).includes(c));
      if ((t.fitxes || []).includes(f.nom)) av.push({ to: 'atencio', x: `${refTramit(t)}, canvia aquesta fitxa. Encara no és definitiva: fins aleshores val la fitxa vigent. ${t.suspensio || ''}`.trim() });
      else if (kc.length) av.push({ to: 'atencio', x: `${refTramit(t)}, canvia condicions ${kc.length > 1 ? 'de les claus' : 'de la clau'} ${kc.join(' i ')}. Encara no és definitiva. ${t.suspensio || ''}`.trim() });
    }
    // els usos: els de la clau (o claus) de la unitat, més els que la fitxa hi afegeix
    const textUsos = sz.map(z => (CLAUS[z.c].valors.find(v => v.p === 'Usos') || {}).no || '').join(' ') + ' ' + ((f.condicions || {})['Condicions d’ús'] || '');
    const us = USOS.filter(([, rx]) => rx.test(textUsos)).map(([k]) => k);
    const pagines = [...new Set([...(f.planol ? [f.planol] : []), ...f.pagines])].sort((a, b) => a - b);
    ua.push({ id: f.id, n: f.nom, tf: TIPUS[f.cls] || '',
      fx: [{ idf: f.id, m: 'M05', v: f.vol, vig: true, b: BOPA, fase: 'Aprovació definitiva (text refós)', pg: pagines.join(', '), loc: true }],
      parts: [{ vol: f.vol, idf: f.id, np: f.nom, cls, tf: TIPUS[f.cls] || '', sup: sup ? fmt(sup) : '', cob: '', edif: '',
        z: [], sz, clau: (f.claus || []).join(' / '),
        raw: { o: (f.condicions || {})['Condicions d’ordenació i de l’edificació'] || '', u: (f.condicions || {})['Condicions d’ús'] || '',
               g: (f.apartats || {})['CONDICIONS DE GESTIÓ'] || '' },
        av, pr, res, um: '', us }] });
  }
  ua.sort((a, b) => a.n.localeCompare(b.n, 'ca', { numeric: true }));

  // ---------------------------------------------------------------- plànol
  const perFitxa = {};
  const nomAId = Object.fromEntries(fitxes.map(f => [f.nom, f.id]));
  // Un perímetre que surt molt més gran o molt més petit que la fitxa vol dir que l'ompliment s'ha
  // escapat o s'ha quedat curt: val més no dibuixar la unitat que dibuixar-la malament.
  const supDibuix = {}, supFitxa = Object.fromEntries(fitxes.map(f => [f.id, f.superficie_m2]));
  for (const r of recintes.features) { const id = nomAId[r.properties.fitxa]; if (id) supDibuix[id] = (supDibuix[id] || 0) + r.properties.superficie_dibuix; }
  const dubtoses = new Set(Object.keys(supDibuix).filter(id => supFitxa[id] && (supDibuix[id] / supFitxa[id] > 1.4 || supDibuix[id] / supFitxa[id] < 0.4)));
  // la revisió feta a recintes.html (data/canillo/revisio.json) mana: «correcte» es dibuixa encara que no
  // quadri, «malament» no es dibuixa
  const revisio = existsSync(D_('revisio.json')) ? await llegeix('revisio.json') : {};
  const amaga = id => ambManual.has(id) ? false : revisio[id] && revisio[id].v === 'malament' ? true
    : revisio[id] && revisio[id].v === 'correcte' ? false : dubtoses.has(id);
  for (const r of recintes.features) {
    const id = nomAId[r.properties.fitxa]; if (!id || amaga(id)) continue;
    (perFitxa[id] ||= []).push(r.geometry.coordinates[0]);
  }
  if (dubtoses.size) console.log(`  Canillo: sense dibuixar per dubtoses (superfície molt diferent de la fitxa): ${[...dubtoses].join(', ')}`);
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  const geoCadOrig = JSON.parse(await readFile(D_('cadastre/parcelles.geojson'), 'utf8'));
  const geoCad = corregeixGeoJSON(JSON.parse(JSON.stringify(geoCadOrig)), camp);
  const amplia = c => { if (typeof c[0] === 'number') { const [x, y] = aMercator(c[0], c[1]);
    if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; } else c.forEach(amplia); };
  geoCad.features.forEach(f => amplia(f.geometry.coordinates));
  const o = [Math.round((x0 + x1) / 2), Math.round((y0 + y1) / 2)];
  const mapaUa = {};
  for (const [id, anells] of Object.entries(perFitxa))
    mapaUa[id] = anells.map(a => deltes(simplifica(a.slice(0, -1).map(c => aMercator(c[0], c[1])), 0.8), o)).filter(d => d.length >= 6);

  // capes: el cadastre del plànol O.7 (parcel·les i codis) i el cercador
  const FONT_CAD = "POUPC, plànol O.7: cadastre a 13/09/2020";
  const CAPES = [
    { i: 'parcelles', n: 'Parcel·les (plànol O.7 del POUPC, setembre del 2020)', c: '#8C6A4F', o: 20, m: 2, p: false, k: true, e: false, cerca: ['codi'] },
    { i: 'codis', n: 'Codis cadastrals', c: '#3B3F45', o: 30, m: 30, p: true, k: false, e: true, a: ['parcelles'] },
  ];
  const capes = [], cerca = [];
  for (const c of CAPES) {
    const g = corregeixGeoJSON(JSON.parse(await readFile(D_(`cadastre/${c.i}.geojson`), 'utf8')), camp);
    // les parcel·les amb una ordinació de definició volumètrica ho diuen a la finestra
    if (c.i === 'parcelles') for (const ft of g.features) {
      const d = DVS.find(d => (d.parceles || '').split(' ').includes(ft.properties.codi));
      if (d) ft.properties['definició volumètrica'] = `${d.projecte.split(':')[0]}. Edicte del ${d.edicte} (BOPA núm. ${d.bopa_num})`;
    }
    const cos = JSON.stringify(formesDeGeoJSON(g, o, c.i));
    await writeFile(join(OUT, 'capes', `${c.i}.json`), cos);
    capes.push({ i: c.i, n: c.n, c: c.c, o: c.o, p: c.p, m: c.m, a: c.a || [], k: c.k, f: FONT_CAD, e: c.e, u: `capes/${c.i}.json?v=${v8(cos)}` });
    if (c.cerca) for (const ft of g.features) {
      const an = ft.geometry.coordinates[0], pr = ft.properties;
      const lon = an.reduce((s, p) => s + p[0], 0) / an.length, lat = an.reduce((s, p) => s + p[1], 0) / an.length;
      const [mx, my] = aMercator(lon, lat);
      cerca.push([c.i, pr.codi, `${pr.codi} · ${pr.tipus || ''}`, Math.round(mx - o[0]), Math.round(my - o[1])]);
    }
  }
  const cosCerca = JSON.stringify(cerca);
  await writeFile(join(OUT, 'capes', 'cerca.json'), cosCerca);

  // ---------------------------------------------------------------- textos
  const T = { ...encampData.T,
    home_titol: 'El POUP de Canillo',
    home_subtitol: "Consulta què diu el Pla d'Ordenació i Urbanisme Parroquial de Canillo (POUPC) sobre qualsevol unitat d'actuació, en llenguatge planer i amb l'article de la norma a cada punt."
      + (TRAMIT.length ? ' La modificació 6 és en tràmit (aprovació provisional, BOPA núm. 116 del 14-10-2026) i comporta la suspensió de les llicències que no s\'hi ajustin en els àmbits afectats: es detalla a cada fitxa afectada.' : ''),
    cerca_placeholder: 'Unitat (PA, SUC, SUNC, SUBLE) o codi de parcel·la',
    cerca_ajuda: "Busca la unitat pel codi (per exemple «SUBLE 12» o «PA-22») o el codi cadastral de la parcel·la (1P…): el plànol t'hi portarà i et dirà de quina unitat és.",
    peu_credits: 'Projecte independent · Dades del POUP de Canillo (text refós de la modificació 5, BOPA núm. 33 del 2026)',
    ua_intro: '', avis_bopa: "L'únic text vàlid és el publicat al BOPA.",
    planol_nota: 'Plànol de la fitxa urbanística (modificació 5 del POUPC, BOPA núm. 33 del 2026).',
    historic_nota: "El POUPC (revisió del 2023) s'ha modificat cinc vegades; la modificació 5 és un text refós que substitueix totes les anteriors. La modificació 6 és en tràmit (aprovació provisional del 8-10-2026, BOPA núm. 116)." };
  const nUA = ua.length, nDib = Object.keys(mapaUa).length;
  const titol = "POUP Canillo · Pla urbanístic de Canillo (POUPC): unitats d'actuació i plànol";
  const desc = `Consulta el POUPC, el pla d'ordenació i urbanisme de Canillo: què diu de cada una de les ${nUA} unitats d'actuació, amb el plànol, les claus i l'article de la norma a cada punt.`;
  const glossari = [
    ["Unitat d'actuació (UA)", "L'àmbit en què el pla divideix el sòl urbà i urbanitzable. Cada unitat té una fitxa amb la superfície, la clau i les condicions per desenvolupar-la."],
    ["Polígon d'actuació (PA)", "Un tros de sòl urbà consolidat on encara cal completar la urbanització o fer cessions abans d'obtenir la condició de solar."],
    ['Clau', "El número que identifica la zona al plànol (1 casc antic, 2 i 3 urbana, 4 eixample, 5 residencial, 6 suburbana, 7 protecció) i que diu quins paràmetres s'hi apliquen."],
    ['Sòl urbà consolidat (SUC)', 'Sòl que ja té carrers i serveis: s\'hi pot construir directament amb llicència.'],
    ['Sòl urbà no consolidat (SUNC)', 'Sòl urbà on falta urbanització o cessions: cal un planejament o projecte previ.'],
    ['Sòl urbanitzable (SUBLE)', 'Sòl que es pot urbanitzar, però abans cal un pla parcial que l\'ordeni.'],
    ['Pla parcial', "El document que ordena una unitat de sòl urbanitzable: carrers, parcel·les, cessions i edificabilitat."],
    ['Cessió', "La part del terreny que el propietari ha de donar al Comú (per a carrers, places o equipaments) quan es desenvolupa la unitat."],
    ['Sotacoberta (SC)', "L'espai sota la teulada, que es compta a part de les plantes pis."],
    ['Ocupació', "La part de la parcel·la que pot cobrir l'edifici, vist des de dalt."],
  ].map(([t, d]) => ({ t, d }));
  const data = { pool: [], cfg: { site_url: `${SITE}/canillo`, normativa_pdf: 'normes.pdf' }, T,
    blocs: encampData.blocs, params, claus, variants: {}, valors, arts, ua, convenis: [], glossari,
    mapa: { o, ua: mapaUa, n: nDib, cerca: `capes/cerca.json?v=${v8(cosCerca)}` }, capes,
    parroquia: { id: 'canillo', nom: 'Canillo', de: 'de Canillo', pla: 'POUPC', informe: null, visor: null,
                 font: FONT_CAD, titol, desc },
    generat: new Date().toISOString() };
  await writeFile(join(OUT, 'data.json'), JSON.stringify(data));

  // ---------------------------------------------------------------- fitxers
  for (const f of appFitxers) await cp(f, join(OUT, f.split('/').pop()));
  const ST = join(ARREL, 'static', 'canillo');
  if (existsSync(ST)) await cp(ST, OUT, { recursive: true });

  // ---------------------------------------------------------------- pàgines
  const ld = (t, u, d) => `<script type="application/ld+json">${JSON.stringify({ '@context': 'https://schema.org', '@type': 'WebPage',
    name: t, url: u, inLanguage: 'ca', description: d, isPartOf: { '@type': 'WebSite', name: 'Urbacad', url: SITE + '/' },
    about: { '@type': 'AdministrativeArea', name: 'Canillo', containedInPlace: { '@type': 'Country', name: 'Andorra' } } }).replace(/</g, '\\u003c')}</script>`;
  const pagina = (t, d, cami, pre) => plantilla
    .replace('<base href="/encamp/">', '<base href="/canillo/">')
    .replace(/<title>[^<]*<\/title>/, `<title>${esc(t)}</title>`)
    .replace(/(<meta name="description" content=")[^"]*/, `$1${esc(d)}`)
    .replace(/(<link rel="canonical" href=")[^"]*/, `$1${SITE}/canillo${cami}`)
    .replace(/(<meta property="og:title" content=")[^"]*/, `$1${esc(t)}`)
    .replace(/(<meta property="og:description" content=")[^"]*/, `$1${esc(d)}`)
    .replace(/(<meta property="og:url" content=")[^"]*/, `$1${SITE}/canillo${cami}`)
    .replace(/(<meta property="og:image" content=")[^"]*/, `$1${SITE}/og.jpg`)
    .replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>/g, '')
    .replace('</head>', ld(t, `${SITE}/canillo${cami}`, d) + '\n</head>')
    .replace('<span>Urbacad <small>Encamp</small></span>', '<span>Urbacad <small>Canillo</small></span>')
    .replace('<b>Urbacad · Encamp</b>', '<b>Urbacad · Canillo</b>')
    .replace(/\s*<a class="gran" href="esquema\.html">[\s\S]*?<\/a>/, '')
    .replace(/<div class="pre">[\s\S]*?<\/div><\/main>/, `<div class="pre">${pre}</div></main>`);
  const llista = ua.map(u => `<li><a href="ua/${encodeURIComponent(u.id)}">${esc(u.n)}</a></li>`).join('');
  await writeFile(join(OUT, 'index.html'), pagina(titol, desc, '/', `<h1>El POUP de Canillo</h1><p>${esc(T.home_subtitol)}</p>
<h2>Unitats d'actuació</h2><ul>${llista}</ul><p><a href="/">Totes les parròquies</a></p>`));
  const dExp = "Pinta el plànol de Canillo segons la classificació del sòl, la clau, el nombre de plantes, la parcel·la mínima, l'ocupació o els usos admesos de cada unitat d'actuació del POUPC.";
  await writeFile(join(OUT, 'explora.html'), pagina('Explora el POUPC · Mapa de paràmetres urbanístics de Canillo', dExp, '/explora',
    `<h1>Explora el pla</h1><p>${esc(dExp)}</p><p><a href="./">Tornar al plànol i al cercador</a></p>`));
  await mkdir(join(OUT, 'ua'), { recursive: true });
  const CLSN = { SUC: 'sòl urbà consolidat', SUNC: 'sòl urbà no consolidat', SUBLE: 'sòl urbanitzable', SUBLEc: 'sòl urbanitzable condicionat' };
  for (const u of ua) {
    const P = u.parts[0], f = fitxes.find(x => x.id === u.id);
    const t = `${u.n} · Unitat d'actuació · POUPC Canillo`;
    const d = `${u.n} (Canillo): ${CLSN[P.cls] || P.cls}${P.sup ? ', ' + P.sup + ' m²' : ''}${P.clau ? ', clau ' + P.clau : ''}. Què s'hi pot construir segons el POUPC (pla urbanístic de Canillo): usos, plantes, ocupació, parcel·la mínima i plànol.`.slice(0, 300);
    const cos = `<p><a href="./">← Totes les unitats</a></p><h1>${esc(u.n)}</h1>
<p>${esc(u.tf)} del Pla d'Ordenació i Urbanisme Parroquial de Canillo (POUPC).</p>
<dl><dt>Classificació</dt><dd>${esc(CLSN[P.cls] || P.cls)}</dd>${P.sup ? `<dt>Superfície</dt><dd>${esc(P.sup)} m²</dd>` : ''}${P.clau ? `<dt>Clau</dt><dd>${esc(P.clau)}</dd>` : ''}</dl>
${P.res.map(r => `<p>${esc(r)}</p>`).join('')}
${Object.entries(f.apartats || {}).map(([k, v]) => `<h2>${esc(k.charAt(0) + k.slice(1).toLowerCase())}</h2><p>${esc(v)}</p>`).join('\n')}
<p><img src="planols/${esc(u.id)}.webp" alt="Plànol de la unitat ${esc(u.n)}" width="600" loading="lazy"></p>`;
    await writeFile(join(OUT, 'ua', `${u.id}.html`), pagina(t, d, '/ua/' + encodeURIComponent(u.id), cos));
  }
  // la pàgina de revisió dels perímetres (no s'indexa): totes les unitats, amb els recintes tal com
  // han sortit dels plànols (també els que no es dibuixen) i l'estat de cadascuna
  const anellsDe = {}, subsDe = {};
  for (const r of recintes.features) { const id = nomAId[r.properties.fitxa]; if (!id) continue;
    (anellsDe[id] ||= []).push(r.geometry.coordinates[0].map(c => [+c[0].toFixed(6), +c[1].toFixed(6)]));
    if (r.properties.subunitat) (subsDe[id] ||= []).push(r.properties.subunitat); }
  const rev = fitxes.map(f => {
    const dib = supDibuix[f.id] || 0, sup = f.superficie_m2;
    const dif = dib && sup ? (dib / sup - 1) * 100 : null;
    const estat = !anellsDe[f.id] ? 'sense' : dubtoses.has(f.id) ? 'amagada' : dif != null && Math.abs(dif) >= 5 ? 'desviada' : 'be';
    return { id: f.id, n: f.nom, cls: f.classificacio, sup, dib: dib || null, dif, estat, anells: anellsDe[f.id] || [], subs: subsDe[f.id] || [] };
  }).sort((a, b) => a.n.localeCompare(b.n, 'ca', { numeric: true }));
  const pagRev = await readFile(join(ARREL, 'src', 'canillo-recintes.html'), 'utf8');
  await writeFile(join(OUT, 'recintes.html'), pagRev.replace('__DADES__', () =>
    JSON.stringify({ ua: rev, rev: revisio }).replace(/</g, '\\u003c')));
  // l'eina d'encaix (/admin/canillo/encaix): les UA i les parcel·les en la posició original, en metres
  // Web Mercator relatius a «o» (0,1 m), i 20 UA ben repartides per començar (les més allunyades entre si)
  const encaix = existsSync(D_('encaix.json')) ? await llegeix('encaix.json') : {};
  const aRel = a => a.map(c => { const [x, y] = aMercator(c[0], c[1]); return [Math.round((x - o[0]) * 10) / 10, Math.round((y - o[1]) * 10) / 10]; });
  const uaE = {};
  for (const r of recintesOrig.features) { const id = nomAId[r.properties.fitxa]; if (!id) continue; (uaE[id] ||= []).push(aRel(r.geometry.coordinates[0])); }
  const centre = an => { const p = an.flat(); return [p.reduce((s, q) => s + q[0], 0) / p.length, p.reduce((s, q) => s + q[1], 0) / p.length]; };
  const bones = rev.filter(u => u.estat === 'be' && uaE[u.id]).map(u => ({ id: u.id, c: centre(uaE[u.id]) }));
  const tria = bones.length ? [bones[0]] : [];
  while (tria.length < Math.min(20, bones.length)) {
    let millor = null, dm = -1;
    for (const b of bones) { if (tria.includes(b)) continue;
      const d = Math.min(...tria.map(t => Math.hypot(t.c[0] - b.c[0], t.c[1] - b.c[1]))); if (d > dm) { dm = d; millor = b; } }
    tria.push(millor);
  }
  const dadesE = { o, ua: rev.filter(u => uaE[u.id]).map(u => ({ id: u.id, n: u.n, a: uaE[u.id] })), suggerides: tria.map(t => t.id), encaix };
  const parcE = geoCadOrig.features.map(f => aRel(f.geometry.coordinates[0]));
  await mkdir(join(DIST, 'admin', 'canillo'), { recursive: true });
  await writeFile(join(DIST, 'admin', 'canillo', 'encaix-parcelles.json'), JSON.stringify(parcE));
  const pagE = await readFile(join(ARREL, 'src', 'canillo-encaix.html'), 'utf8');
  await writeFile(join(OUT, 'encaix.html'), pagE.replace('__DADES__', () => JSON.stringify(dadesE).replace(/</g, '\\u003c')));

  // l'editor de perímetres (/admin/canillo/editor): la forma automàtica (ja corregida) de cada UA, els dibuixos
  // a mà i el cadastre corregit, en metres Web Mercator relatius a «o»
  const autoDe = {};
  for (const r of recintesAuto.features) { const id = nomAId[r.properties.fitxa]; if (id) (autoDe[id] ||= []).push(aRel(r.geometry.coordinates[0]).slice(0, -1)); }
  const dadesEd = { o, manuals, parcelles: '/admin/canillo/editor-parcelles.json',
    ua: rev.map(u => ({ id: u.id, n: u.n, sup: u.sup, dif: u.dif, a: autoDe[u.id] || [], rev: (revisio[u.id] || {}).v || '', nota: (revisio[u.id] || {}).nota || '',
      planol: `planols/${encodeURIComponent(u.id)}.webp`, pdf: `fitxes/${encodeURIComponent(u.id)}.pdf`, web: `ua/${encodeURIComponent(u.id)}` })) };
  await writeFile(join(DIST, 'admin', 'canillo', 'editor-parcelles.json'), JSON.stringify(geoCad.features.map(f => aRel(f.geometry.coordinates[0]))));
  const pagEd = await readFile(join(ARREL, 'src', 'canillo-editor.html'), 'utf8');
  await writeFile(join(OUT, 'editor.html'), pagEd.replace('__DADES__', () => JSON.stringify(dadesEd).replace(/</g, '\\u003c')));

  const url = c => `<url><loc>${SITE}/canillo${c}</loc></url>`;
  await writeFile(join(OUT, 'sitemap.xml'), `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${[url('/'), url('/explora'), ...ua.map(u => url('/ua/' + encodeURIComponent(u.id)))].join('\n')}
</urlset>
`);
  return { id: 'canillo', nom: 'Canillo', unitats: nUA, dibuixades: nDib };
}
