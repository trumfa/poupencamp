/**
 * Llegeix el full de càlcul del POUPE i escriu public/data.json.
 * No té cap dependència: només Node 18 o superior.
 *
 *   node scripts/build-data.mjs
 */
import { writeFile, mkdir, readFile, readdir } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
const require_fs = { readFileSync };
import { FULL, PESTANYES } from './config.mjs';
import { aMercator, formesDeGeoJSON } from './geo.mjs';

const ARREL = new URL('..', import.meta.url).pathname;

/* ------------------------------------------------------------------ CSV */
function parseCSV(text) {
  const files = [];
  let camp = '', fila = [], dins = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (dins) {
      if (c === '"') {
        if (text[i + 1] === '"') { camp += '"'; i++; } else dins = false;
      } else camp += c;
    } else if (c === '"') dins = true;
    else if (c === ',') { fila.push(camp); camp = ''; }
    else if (c === '\n') { fila.push(camp); files.push(fila); fila = []; camp = ''; }
    else if (c !== '\r') camp += c;
  }
  if (camp || fila.length) { fila.push(camp); files.push(fila); }
  return files;
}

function aObjectes(files) {
  if (!files.length) return [];
  const caps = files[0].map(c => (c || '').trim());
  return files.slice(1)
    .map(f => Object.fromEntries(caps.map((c, i) => [c, (f[i] ?? '').trim()])))
    .filter(o => Object.values(o).some(v => v !== ''));
}

// Mode local: si POUPE_CSV apunta a una carpeta, llegeix <carpeta>/<pestanya>.csv
// en comptes d'anar als fulls de càlcul. Serveix per treballar sense connexió.
const LOCAL = process.env.POUPE_CSV || '';

// Per defecte, les pestanyes es llegeixen dels JSON del repositori (norma/encamp/taules i norma/encamp/web, vegeu
// scripts/encamp/full-a-json.mjs): són la font. Amb POUPE_FULL=1 es llegeixen encara del full de càlcul de Google.
const DES_DEL_FULL = !!process.env.POUPE_FULL;
const PESTANYES_BD = new Set(PESTANYES.bd);

async function pestanya(id, nom) {
  if (!LOCAL && !DES_DEL_FULL) {
    const { readFile } = await import('node:fs/promises');
    const j = JSON.parse(await readFile(`${ARREL}norma/encamp/${PESTANYES_BD.has(nom) ? 'taules' : 'web'}/${nom}.json`, 'utf8'));
    return comprova(nom, j.files.map(f => Object.fromEntries(j.columnes.map(c => [c, f[c] ?? '']))));
  }
  if (LOCAL) {
    const { readFile } = await import('node:fs/promises');
    return comprova(nom, aObjectes(parseCSV(await readFile(`${LOCAL}/${nom}.csv`, 'utf8'))));
  }
  // headers=1 és imprescindible: sense això Google endevina quantes files són
  // capçalera, i quan una columna és del tot buida s'equivoca i desplaça els noms.
  const url = `https://docs.google.com/spreadsheets/d/${id}/gviz/tq?tqx=out:csv&headers=1&sheet=${encodeURIComponent(nom)}`;
  const r = await fetch(url);
  if (!r.ok) throw new Error(`No s'ha pogut llegir «${nom}» (${r.status}). El full està compartit amb enllaç?`);
  const t = await r.text();
  if (t.startsWith('<')) throw new Error(`«${nom}» ha tornat HTML: el full no és públic o la pestanya no existeix.`);
  return comprova(nom, aObjectes(parseCSV(t)));
}

// Cada pestanya ha de portar la seva columna clau. Comprovar-ho en llegir-la és
// important per una raó concreta: quan demanes a Google una pestanya que no existeix,
// no et dona error — et torna la primera del full. Sense aquesta comprovació, el build
// es passa mitja hora treballant amb les dades equivocades i falla molt més enllà.
const CLAU = {
  documents: 'id_document', fitxes: 'id_fitxa', unitats: 'id_ua', recintes: 'id_recinte',
  articles: 'article', apartats: 'id_apartat', claus: 'clau', claus_parametres: 'id_valor',
  proteccions: 'nom', config: 'clau', textos: 'id_text', blocs: 'id_bloc',
  parametres: 'parametre_bd', avisos: 'id_avis', glossari: 'terme', capes: 'id_capa', convenis: 'id_conveni',
};

function comprova(nom, files) {
  const clau = CLAU[nom];
  if (!clau || !files.length) return files;
  const cols = Object.keys(files[0]);
  if (cols.includes(clau)) return files;
  throw new Error(
    `La pestanya «${nom}» no té la columna «${clau}».\n`
    + `  Columnes llegides: ${cols.join(', ')}\n\n`
    + `  Quan es demana una pestanya que no existeix, Google no dona error: torna la\n`
    + `  primera del full. Si les columnes de sobre són d'una altra pestanya, el més\n`
    + `  probable és que «${nom}» no hi sigui, i això vol dir una d'aquestes dues coses:\n\n`
    + `    · el FULL de scripts/config.mjs encara apunta al full vell\n`
    + `    · la pestanya es diu d'una altra manera (van en minúscula i sense accents)\n\n`
    + `  Per veure què arriba: node scripts/mira-pestanya.mjs ${nom}`);
}

async function llegeixFull(id, noms) {
  const out = {};
  for (const n of noms) { out[n] = await pestanya(id, n); process.stdout.write(`  ${n}: ${out[n].length}\n`); }
  return out;
}

/* -------------------------------------------------------------- utilitats */
const NUM = '(\\d+(?:[.,]\\d+)?)';
const CLASSIF = { SUC: 'sòl urbà consolidat', SUCc: 'sòl urbà consolidat', SUNC: 'sòl urbà no consolidat',
                  SUBLE: 'sòl urbanitzable', SNU: 'sòl no urbanitzable', SNUBLE: 'sòl no urbanitzable' };

const normClau = c => {
  c = (c || '').trim();
  if (!c) return '';
  const m = c.match(/^(\d+|Z[A-Za-z]|[A-Za-z]{1,3})([A-Za-z])?$/);
  if (!m) return c;
  return (m[1] || '').toUpperCase() + (m[2] ? m[2].toUpperCase() : '');
};

function parseClaus(camp) {
  const out = [], vistos = new Set();
  for (const tros of (camp || '').split(/[;,]\s*(?![^()]*\))/)) {
    const m = tros.match(/\(Clau\s+([^)]+)\)/);
    if (!m) continue;
    const brut = m[1].trim();
    const nom = tros.slice(0, m.index).trim();
    let codis;
    if (brut.includes('/')) {
      const arrel = (brut.match(/^(\d+)/) || [])[1] || '';
      codis = brut.split('/').map(x => {
        x = x.trim();
        return /^\d/.test(x) ? normClau(x) : arrel + x.toUpperCase();
      });
    } else codis = [normClau(brut)];
    for (const c of codis) {
      if (c && !vistos.has(c)) { vistos.add(c); out.push({ c, n: nom || c }); }
    }
  }
  return out;
}

const triplet = seg => [
  (seg.match(new RegExp('ARPFM\\)\\s*de l[’\']edificació és de\\s*' + NUM)) || [])[1] || null,
  (seg.match(new RegExp('ARM\\)\\s*de l[’\']edificació fins a carener és de\\s*' + NUM)) || [])[1] || null,
  // «(AM) de l'edifici de 12 m» o «(AM) de l'edificació fins a carener és de 18,50 m»
  (seg.match(new RegExp('\\bAM\\)\\s*de l[’\']edific(?:i|ació)(?:\\s+fins\\s+al?\\s+carener)?(?:\\s+dels\\s+edificis\\s+no\\s+catalogats\\s+o\\s+ressenyats)?\\s*(?:és\\s+)?de\\s*' + NUM)) || [])[1] || null,
];

// Els usos que es reconeixen als textos (de la subzona o de la fitxa), amb el nom que es mostra
const USOS_DEF = [
  ['habitatge', 'habitatge', /habitatge|unifamiliar|plurifamiliar|plurihabitatge/i],
  ['residencial', 'residencial', /residencial/i], ['hoteler', 'hoteler', /hoteler|hotel\b/i],
  ['oficines', 'oficines', /oficines/i], ['comercial', 'comercial', /comercial/i],
  ['restauracio', 'restauració', /restauraci|restaurant|\bbar\b/i], ['educatiu', 'educatiu', /educatiu/i],
  ['cultural', 'cultural', /cultural/i], ['recreatiu', 'recreatiu', /recreatiu/i],
  ['esportiu', 'esportiu', /esportiu/i], ['sanitari', 'sanitari', /(?<!socio)sanitari/i],
  ['sociosanitari', 'sociosanitari', /sociosanitari/i], ['social', 'social', /\bsocial\b/i],
  ['religios', 'religiós', /religi/i], ['magatzem', 'magatzem', /magatzem/i],
  ['aparcament', 'estacionament i aparcament', /aparcament|estacionament|garatge/i],
  ['tallers', 'tallers de reparació de vehicles', /tallers/i], ['estacions', 'estacions de servei', /estacions de servei|gasolinera/i],
  ['rural', 'rural', /\brural\b/i], ['industrial', 'industrial', /industrial/i],
  ['energetic', 'energètic', /energètic/i],
  // els de les àrees diferenciades del sòl no urbanitzable
  ['terciari', 'activitats terciàries', /terci[àa]ri/i],
  ['primari', 'agrícola, ramader, forestal (primari)', /prim[àa]ri|agr[íi]col|ramader|forestal/i],
  ['proteccio', 'protecció i espais naturals', /protecci|espais naturals/i],
  ['refugi', 'refugi', /refugi/i], ['abocador', 'abocador', /abocador/i],
  ['telecom', 'antenes i telecomunicacions', /antenes|telecomunicaci/i],
  ['equipaments', 'equipaments i serveis tècnics', /equipament|serveis tècnics/i],
  ['discoteques', 'discoteques', /discot/i],
];
const USOS_RE = Object.fromEntries(USOS_DEF.map(([k, , re]) => [k, re]));
const USOS_NOM = Object.fromEntries(USOS_DEF.map(([k, n]) => [k, n]));
const usosDe = txt => { txt = txt.replace(/protecci[óo]\s+cultural/gi, 'protecció'); return USOS_DEF.filter(([k, , re]) => re.test(txt)).map(([k]) => k); };

function alcades(ordenacio, zones) {
  if (!ordenacio) return [];
  const parts = ordenacio.split(/En\s+Zona\s+Urban[a]?\s+/);
  let out;
  if (parts.length > 1) {
    out = parts.slice(1).map(seg => {
      const l = (seg[0] || '').toUpperCase();
      const z = zones.find(x => x.c.endsWith(l));
      return { z: `Zona Urbana ${l}`, c: z ? z.c : '', t: triplet(seg) };
    });
  } else {
    const z = zones[0];
    out = [{ z: z ? z.n : '', c: z ? z.c : '', t: triplet(ordenacio) }];
  }
  return out.filter(o => o.t.some(Boolean));
}

const llista = xs => {
  xs = xs.filter(Boolean);
  return xs.length <= 1 ? (xs[0] || '') : xs.slice(0, -1).join(', ') + ' i ' + xs[xs.length - 1];
};

/* ------------------------------------------------------------------ build */
if (DES_DEL_FULL && /^POSA_AQUI/.test(FULL))
  throw new Error("Falta l'identificador del full a scripts/config.mjs.");
console.log(`Llegint les pestanyes de la base de dades (${LOCAL ? 'CSV de ' + LOCAL : DES_DEL_FULL ? 'full de càlcul' : 'norma/encamp/'})…`);
const F = await llegeixFull(FULL, PESTANYES.bd);
console.log('Llegint les pestanyes de contingut…');
const C = await llegeixFull(FULL, PESTANYES.contingut);

const cfg = Object.fromEntries(C.config.map(r => [r.clau, r.valor]));
// El domini on viu la web: per defecte www.poupencamp.site, però es pot sobreescriure amb
// una fila «site_url» a la pestanya config si mai es canvia de domini —
// afecta el sitemap, el robots.txt i les etiquetes canonical/OG de cada pàgina.
// Per a urbacad.ad, la mateixa web es genera dins de /encamp: SITE_URL=https://urbacad.ad/encamp
// (vegeu scripts/cloudflare.mjs). El camí del domini (BASE) va al <base href> de cada pàgina.
const SITE_URL = (process.env.SITE_URL || cfg.site_url || 'https://www.poupencamp.site').replace(/\/+$/, '');
const BASE = new URL(SITE_URL).pathname.replace(/\/+$/, '');
cfg.site_url = SITE_URL;

// Interruptor de publicació: mentre s'entra una modificació al full, una fila
// «publicar = NO» a config impedeix que la web es publiqui a mitges. Només atura el
// desplegament de producció de Vercel: si el build falla, Vercel manté la web d'abans.
// En local, a les previsualitzacions i a GitHub Actions el build continua i ho avisa.
if (String(cfg.publicar || '').trim().toUpperCase() === 'NO') {
  if (process.env.VERCEL_ENV === 'production') {
    console.error('\nPublicació congelada: la pestanya config diu «publicar = NO».\n'
      + 'La web es queda com estava. Quan acabis la modificació, posa «publicar = SÍ»\n'
      + 'i torna a desplegar (Vercel → Deployments → Redeploy).');
    process.exit(1);
  }
  console.log('\nAtenció: config diu «publicar = NO». Aquest build no es publicaria a producció.\n');
}
// El codi que Google Search Console dona per verificar que la web és nostra.
const GSC = 'm1JT_tYLSNe8D89NeUJS8_EbtFD4OOxd0ptXz24ElNg';
const T = Object.fromEntries(C.textos.map(r => [r.id_text, r.text_ca]));
/* --------- versions de la norma

   Com a les fitxes, una modificació no esborra el text d'abans: la fila vella es queda
   amb «vigent = NO» i «vigent_fins_a», i se n'afegeix una de nova amb el mateix
   identificador i la «modificacio» que la va introduir. Una fila sense la columna
   «vigent», o amb la casella buida, compta com a vigent: el full d'abans funciona igual.
   Aquí es separen: tot el que ve a continuació treballa només amb les vigents, i les
   antigues queden a HIST perquè la fitxa pugui ensenyar la redacció anterior.        */
const VERSIONADES = { articles: 'article', apartats: 'id_apartat',
                      claus: 'clau', claus_parametres: 'id_valor' };
const HIST = {};
const esAntiga = r => String(r.vigent || '').trim().toUpperCase() === 'NO';
{
  const n = {};
  for (const [t, k] of Object.entries(VERSIONADES)) {
    HIST[t] = {};
    for (const r of F[t].filter(esAntiga)) (HIST[t][String(r[k] || '').trim()] ||= []).push(r);
    n[t] = F[t].length - (F[t] = F[t].filter(r => !esAntiga(r))).length;
  }
  const tot = Object.values(n).reduce((a, b) => a + b, 0);
  if (tot) console.log(`Versions anteriors de la norma: ${Object.entries(n)
    .filter(([, v]) => v).map(([t, v]) => `${v} a ${t}`).join(', ')}`);
}
// la redacció anterior d'una fila, la més recent primer
const anteriors = (t, id) => (HIST[t][String(id || '').trim()] || []).slice().reverse();

const fmt = (id, vars) => Object.entries(vars)
  .reduce((s, [k, v]) => s.split('{' + k + '}').join(String(v)), T[id] || '');

const blocs = C.blocs.filter(b => b.visible === 'SÍ')
  .sort((a, b) => Number(a.ordre) - Number(b.ordre))
  .map(b => ({ id: b.id_bloc, t: b.titol_public, s: b.subtitol, o: Number(b.ordre) }));

const params = {};
for (const p of C.parametres)
  if (p.visible === 'SÍ' && p.id_bloc)
    params[p.parametre_bd] = { b: p.id_bloc, o: Number(p.ordre), et: p.etiqueta_publica, aj: p.ajuda_curta };

const claus = {};
const variants = {};          // clau mare -> règims alternatius (la subzona 11: 11A i 11B)
for (const c of F.claus) {
  if (c.visible !== 'SÍ') continue;
  const codi = String(c.clau);
  claus[codi] = { n: c.nom_public || c.denominacio_oficial, f: c.frase_planera,
                  a: c.article, t: c.tipus, co: c.coef_edificabilitat || '' };
  const mare = String(c.clau_mare || '').trim();
  if (mare) (variants[mare] ||= []).push(codi);
}

const valors = {};
const valorsCrus = {};        // les files que s'haurien de publicar, ho facin o no, per clau
// Els paràmetres que la pestanya «parametres» amaga a posta (els «Apartat N» dels articles
// de sòl no urbanitzable, que són descripció i no regla) no compten: no és cap error.
const amagats = new Set(C.parametres.filter(p => p.visible === 'NO').map(p => p.parametre_bd));
for (const v of F.claus_parametres) {
  if (v.clau && !amagats.has(v.parametre_bd))
    valorsCrus[String(v.clau)] = (valorsCrus[String(v.clau)] || 0) + 1;
  if (v.visible !== 'SÍ' || !params[v.parametre_bd]) continue;
  const val = { p: v.parametre_bd, pl: v.text_planer, no: v.valor_original,
                a: v.article, r: (v.remet_a || '').trim(),
                // dibuixos de l'annex: camins dins de public/, separats per «;»
                im: (v.imatge || '').split(';').map(x => x.trim()).filter(Boolean) };
  // si una modificació l'ha canviat, quina ho va fer i què deia abans
  const ant = anteriors('claus_parametres', v.id_valor);
  if (ant.length) {
    val.m = (v.modificacio || '').trim();
    val.h = ant.map(o => ({ m: (o.modificacio || '').trim(), f: (o.vigent_fins_a || '').trim(),
                            no: o.valor_original }));
  }
  (valors[String(v.clau)] ||= []).push(val);
}


const arts = {};
// «pagina» encara no hi és a la pestanya: el dia que hi sigui, l'enllaç deixa
// d'anar a la portada del BOPA i va a parar a la pàgina del PDF de la normativa.
for (const a of F.articles) arts[(a.article || '').trim()] = {
  t: a.titol, d: a.document, b: a.bopa || '',
  u: /^https?:\/\/(www\.)?bopa\.ad\/?$/i.test((a.url || '').trim()) ? '' : (a.url || '').trim(),
  p: (a.pagina || '').toString().trim(),
};

const avisos = Object.fromEntries(C.avisos.filter(a => a.visible === 'SÍ')
  .map(a => [a.id_avis, { to: a.to, x: a.text }]));

// Taules que no eren al full de càlcul (només a norma/encamp/taules/): els plans parcials aprovats i els preus de
// repercussió del sòl (SUC i SUCc), per a l'equivalent econòmic de la cessió (art. 14.12 de les normes).
const taulaJSON = nom => { try { const { readFileSync } = require_fs; const j = JSON.parse(readFileSync(`${ARREL}norma/encamp/taules/${nom}.json`, 'utf8'));
  return j.files; } catch { return []; } };
const PPs = {}, PREU = {};
const nombre = t => parseFloat(String(t || '').replace(/\./g, '').replace(',', '.')) || 0;
// un pla parcial que només ordena una part de la unitat (Casa Areny: àmbits 1 i 6 del sector S1) no la desenvolupa sencera
const ppSencer = (pp, sup) => !nombre(sup) || nombre(pp.superficie_m2) >= 0.9 * nombre(sup);
for (const r of taulaJSON('plans_parcials')) if (r.id_ua && r.visible !== 'NO') (PPs[r.id_ua] ||= []).push(r);
for (const r of taulaJSON('preus_repercussio')) if (r.id_ua) PREU[r.id_ua] = r;
const fitxes = {};
for (const f of F.fitxes) if (f.id_ua) (fitxes[f.id_ua] ||= []).push(f);
const prot = {};
for (const r of F.proteccions) if (r.id_ua) (prot[r.id_ua] ||= []).push(r);

// La taula de recintes viu al repositori, al costat de la geometria: és una taula que
// manté un guió i que s'edita amb public/recintes.html, no a mà en un full de càlcul.
// Cada canvi hi deixa un commit, que és el millor històric que podíem tenir.
let RECINTES = [];
try {
  RECINTES = aObjectes(parseCSV(await readFile(ARREL + 'data/recintes.csv', 'utf8')));
} catch { console.log('Sense data/recintes.csv: la web sortirà sense plànol.'); }

// Un recinte pot ser de més d'una unitat: al DWG hi ha dibuixos que n'abracen dues.
// Per això id_ua és una llista, amb els identificadors separats per «;».
const uesDe = r => String(r.id_ua || '').split(';').map(x => x.trim()).filter(Boolean);

/* --------- comprovacions: val més un desplegament que falla que una web que menteix */
const ids = new Set(F.unitats.map(u => u.id_ua));
const docs = new Set(F.documents.map(d => d.id_document));
const problemes = [];
// Amb versions, el mateix identificador pot sortir diverses vegades al full, però només
// una fila pot ser la vigent. Si n'hi ha dues, no sabríem quin text publicar.
// (Els apartats es comproven més avall, amb l'article de cada repetit al missatge.)
for (const t of ['articles', 'claus', 'claus_parametres']) {
  const k = VERSIONADES[t], vistos = new Set();
  for (const r of F[t]) {
    const id = String(r[k] || '').trim();
    if (!id) continue;
    if (vistos.has(id)) problemes.push(`a «${t}» hi ha dues files vigents de ${id}: posa «vigent = NO» a la que ja no ho és`);
    vistos.add(id);
  }
}
for (const t of Object.keys(VERSIONADES))
  for (const [id, rs] of Object.entries(HIST[t]))
    for (const r of rs) if (!String(r.vigent_fins_a || '').trim())
      console.log(`Atenció: a «${t}», la versió antiga de ${id} no diu fins quan va ser vigent («vigent_fins_a»).`);
// Cada apartat ha de tenir un identificador seu: si n'hi ha de repetits, la pàgina
// pot acabar ensenyant el text d'un altre article sense que se'n vegi el rastre.
{
  const vistos = new Map();
  const repes = [];
  for (const r of F.apartats) {
    const k = (r.id_apartat || '').trim();
    if (!k) continue;
    if (vistos.has(k)) repes.push(`${k} (${vistos.get(k)} i ${r.article})`);
    else vistos.set(k, r.article);
  }
  for (const r of repes)
    problemes.push(`a «apartats» hi ha dues files vigents de ${r}: cada apartat ha de tenir un identificador seu`);
}
/* ------------------------------------------- els articles que només remeten

   L'article de la subzona sovint no diu res pel seu compte: «s'admeten els
   cossos volats d'acord amb el que s'estableix a l'article 32». Ensenyar
   aquesta frase no serveix de res —el que vols saber és què diu el 32—, o
   sigui que dels articles citats així se'n guarda el text sencer.            */
const apartatsPer = {};
for (const r of F.apartats) (apartatsPer[(r.article || '').trim()] ||= []).push(r);
const citatsRemesos = new Set(F.claus_parametres
  .filter(v => (v.remet_a || '').trim())
  .map(v => 'Article ' + String(v.remet_a).trim()));
let ambText = 0;
for (const nom of citatsRemesos) {
  if (!arts[nom]) { problemes.push(`un valor remet a «${nom}», que no és a la pestanya articles`); continue; }
  const ll = (apartatsPer[nom] || [])
    .slice().sort((a, b) => (parseFloat(a.apartat) || 0) - (parseFloat(b.apartat) || 0));
  if (!ll.length) continue;
  arts[nom].x = ll.map(r => ({ n: r.apartat, t: r.text }));
  ambText++;
}
if (ambText) console.log(`Remissions: ${ambText} articles citats hi van amb el text sencer`);

for (const f of F.fitxes) {
  // una fitxa sense unitat només s'admet si és un document normatiu: un volum sencer
  if (!f.id_ua) {
    if (f.tipus_fitxa !== 'document normatiu')
      problemes.push(`la fitxa ${f.id_fitxa} no diu de quina unitat és`);
  } else if (!ids.has(f.id_ua)) {
    problemes.push(`la fitxa ${f.id_fitxa} apunta a la unitat ${f.id_ua}, que no existeix`);
  }
  if (f.id_document && !docs.has(f.id_document)) problemes.push(`la fitxa ${f.id_fitxa} apunta al document ${f.id_document}, que no existeix`);
}
const dobles = {};
for (const f of F.fitxes) if (f.vigent === 'SÍ') {
  const k = f.id_ua + '|' + f.volum;
  if (dobles[k]) problemes.push(`${f.id_ua} té dues fitxes vigents del volum ${f.volum}: ${dobles[k]} i ${f.id_fitxa}`);
  dobles[k] = f.id_fitxa;
}
for (const r of RECINTES) {
  for (const u of String(r.id_ua || '').split(';').map(x => x.trim()).filter(Boolean))
    if (!ids.has(u))
      problemes.push(`el recinte ${r.id_recinte} està assignat a ${u}, que no existeix`);
}
for (const v of F.claus_parametres)
  if (v.visible === 'SÍ' && v.clau && !claus[v.clau])
    problemes.push(`claus_parametres cita la clau ${v.clau}, que no és a la pestanya claus`);
if (problemes.length) {
  console.error('\nEl full no és coherent i no es pot publicar:');
  // si falla gairebé tot, el problema no és fila per fila: és la pestanya sencera
  const orfes = problemes.filter(p => p.includes('que no existeix')).length;
  if (orfes > F.fitxes.length / 2) {
    console.error(`  · ${orfes} fitxes apunten a unitats que no existeixen: pràcticament totes.`);
    console.error(`    La pestanya «unitats» s'ha llegit amb ${F.unitats.length} files i les columnes`);
    console.error(`    ${Object.keys(F.unitats[0] || {}).join(', ') || '(cap)'}.`);
    console.error('    Comprova que la primera fila del full és la de les capçaleres i que no hi ha');
    console.error('    cap fila ni columna afegida a sobre o a l\'esquerra.');
  } else {
    for (const p of [...new Set(problemes)].slice(0, 30)) console.error('  · ' + p);
    if (problemes.length > 30) console.error(`  · …i ${problemes.length - 30} més`);
  }
  process.exit(1);
}
console.log('\nEl full és coherent.');

// Una unitat pot tenir més d'una fitxa vigent: una per volum del pla. Vol dir que la
// unitat té dues parts amb classificacions diferents —la urbana i la de sòl no
// urbanitzable—, cadascuna amb la seva superfície, els seus paràmetres i el seu plànol.
// Cada part és un registre sencer; la pàgina en mostra una i deixa triar.
const VOLUM = { III: "Vall d'Encamp", IV: 'Els Cortals', V: 'Pas de la Casa',
                VI: 'Sòl urbanitzable', VII: 'Sòl no urbanitzable' };

const UA = [];
const clausMal = [];      // claus escrites a una fitxa que no existeixen a «claus»
const clausBuides = new Set();   // hi són, però no tenen cap paràmetre visible
const D_VARIANTS = variants || {};
for (const u of F.unitats) {
  const idu = (u.id_ua || '').trim();
  if (!idu || !(u.nom_oficial || '').trim()) continue;
  if (u.visible === 'NO' || u.estat === 'derogada') continue;
  const fs = fitxes[idu] || [];
  const vig = fs.filter(f => f.vigent === 'SÍ');
  const perVolum = new Map();
  for (const f of (vig.length ? vig : fs.slice(0, 1)))
    if (!perVolum.has(f.volum)) perVolum.set(f.volum, f);

  const rec = { id: idu, n: u.nom_public || u.nom_oficial, tf: '', parts: [], fx: [] };

  const vols = [...perVolum.keys()].sort((x, y) =>
    (x === 'VII' ? 1 : 0) - (y === 'VII' ? 1 : 0) || String(x).localeCompare(String(y)));

  for (const vol of vols) {
    const p = perVolum.get(vol);                 // la fitxa ja porta els paràmetres
    const z = parseClaus(p.zones), sz = parseClaus(p.subzones);
    // Una clau escrita a la fitxa que no és a «claus» no falla enlloc: simplement
    // la unitat es queda sense aquell paràmetre i ningú se n'adona. Millor dir-ho.
    for (const x of [...z, ...sz]) {
      if (!claus[x.c]) clausMal.push(
        `la fitxa ${p.id_fitxa} fa servir la clau «${x.c}», que no és a la pestanya claus`);
      // Files que hi són però que no es publiquen cap: és el mateix que no tenir
      // la clau —la unitat es queda muda— i sol voler dir que a «claus_parametres»
      // les files han quedat desplaçades de columna i «visible» ha perdut el SÍ.
      else if (valorsCrus[x.c] && !(valors[x.c] || []).length
               && !(D_VARIANTS[x.c] || []).some(v => (valors[v] || []).length))
        clausBuides.add(x.c);
    }

    const part = {
      vol, idf: p.id_fitxa, np: VOLUM[vol] || ('Volum ' + vol),
      cls: p.classificacio, tf: p.tipus_fitxa, sup: p.superficie_m2 || '',
      cob: p.cobertura || '', edif: p.edificabilitat_max_m2 || '',
      z, sz, clau: [z.map(x => x.c).join('·'), sz.map(x => x.c).join('·')].filter(Boolean).join(' / '),
      raw: {}, av: [], pr: [],
    };
    if (p.ordenacio) part.raw.o = p.ordenacio;
    if (p.usos) part.raw.u = p.usos;
    if (p.gestio) part.raw.g = p.gestio;

    // resum
    if (u.resum_que_es) {
      part.res = [u.resum_que_es, u.resum_que_shi_pot_fer, u.resum_com_es_desenvolupa];
    } else {
      const cl = CLASSIF[part.cls] || part.cls || 'sòl sense classificar';
      const f1 = part.sup ? fmt('resum_1', { superficie: part.sup, classificacio: cl })
                          : fmt('resum_1_sense_sup', { classificacio: cl });
      const nz = llista(z.map(x => (claus[x.c] || {}).n || x.n));
      const ns = llista(sz.map(x => (claus[x.c] || {}).n || x.n));
      let f2;
      if (z.length && sz.length)
        f2 = fmt(z.length + sz.length > 2 ? 'resum_zones_n' : 'resum_zones_1', { zones: nz, subzones: ns });
      else if (z.length || sz.length) {
        const un = nz || ns;
        f2 = (z.length + sz.length === 1)
          ? `Tota la unitat és ${un}.`
          : `Hi conviuen ${un}: el que pots fer depèn d'on és exactament la teva parcel·la.`;
      } else f2 = T.resum_zones_cap || '';
      const g = (p.gestio || '').toLowerCase();
      const pp = (PPs[idu] || []).filter(x => ppSencer(x, p.superficie_m2)).at(-1);
      const f3 = pp ? `Ja té el pla parcial ${pp.tipus === 'modificació' ? 'modificat i ' : ''}aprovat (decret del ${pp.decret}, BOPA núm. ${pp.bopa_num}). Per edificar-hi falta encara executar el que preveu el pla: la reparcel·lació i la urbanització.`
        : g.includes('pla parcial') ? T.gestio_pla_parcial : (g.includes('directa') ? T.gestio_directa : '');
      part.res = [f1, f2, f3];
    }

    // avisos
    const idsAv = [];
    const mapa2 = { SUBLE: 'AV1', SUNC: 'AV2', SNUBLE: 'AV3', SNU: 'AV3' };
    const ppA = PPs[idu] || [], ppTot = ppA.filter(x => ppSencer(x, p.superficie_m2));
    if (mapa2[part.cls] && !(ppTot.length && ['AV1', 'AV2'].includes(mapa2[part.cls]))) idsAv.push(mapa2[part.cls]);
    if (part.tf === 'àrea diferenciada') idsAv.push('AV4');
    if (part.tf === 'UA definició volumètrica') idsAv.push('AV5');
    if (prot[idu]) idsAv.push('AV6');
    if (fs.some(f => f.modificacio !== 'M00')) idsAv.push('AV7');
    if ((part.cob || '').includes('sense aprofitament privat')) idsAv.push('AV8');
    part.av = idsAv.filter(i => avisos[i]).map(i => ({ ...avisos[i] }));
    if (u.avis_propi) part.av.push({ to: 'atencio', x: u.avis_propi });
    // el planejament derivat aprovat i el preu de repercussió (taules que no eren al full)
    for (const pp of ppA) {
      const txt = `${pp.tipus === 'modificació' ? 'Modificació del pla parcial' : 'Pla parcial'} aprovat pel decret del ${pp.decret} (BOPA núm. ${pp.bopa_num}, ${pp.bopa_data})` +
        `${pp.ambit && !/^\s*$/.test(pp.ambit) ? `, per a l'àmbit «${pp.ambit}»` : ''}${pp.superficie_m2 ? ` de ${pp.superficie_m2} m²` : ''}.`;
      part.pr.push({ b: 'B7', o: 2, et: 'Pla parcial', aj: "El pla parcial ordena la unitat (vials, cessions i on va l'edificació) dins del que permet el POUPE.",
                     pl: txt, nk: 'o', c: '', niv: 'fitxa', src: 'fitxa', u: pp.url || '' });
    }
    if (ppTot.length && ['SUBLE', 'SUNC'].includes(part.cls))
      part.av.unshift({ to: 'info', x: `Aquesta unitat ja té el pla parcial aprovat (BOPA núm. ${ppTot.at(-1).bopa_num}, ${ppTot.at(-1).bopa_data}). Abans d'edificar cal la reparcel·lació i la urbanització que preveu el pla.` });
    else if (ppA.length)
      part.av.push({ to: 'info', x: `Una part d'aquesta unitat («${ppA.at(-1).ambit}», ${ppA.at(-1).superficie_m2} m²) té pla parcial aprovat (BOPA núm. ${ppA.at(-1).bopa_num}, ${ppA.at(-1).bopa_data}).` });
    if (PREU[idu]) part.pr.push({ b: 'B3', o: 6, et: 'Preu de repercussió (cessió)',
      aj: "El preu amb què es calcula l'equivalent econòmic de la cessió obligatòria quan no es cedeix terreny (art. 14.12 de les normes).",
      pl: `${PREU[idu].preu_eur_m2} € per m² de sostre edificat (decret del ${PREU[idu].decret}, BOPA núm. ${PREU[idu].bopa_num}).`,
      nk: 'o', c: '', niv: 'fitxa', src: 'fitxa' });

    // punts propis de la fitxa
    for (const a of alcades(p.ordenacio, z)) {
      const [arpfm, arm, am] = a.t;
      let frase = '';
      if (arpfm && arm) frase = fmt('alcada_zona', { zona: a.z, arpfm, arm });
      else if (arm) frase = a.z ? `A la ${a.z}: el carener pot arribar a ${arm} m.` : `El carener pot arribar a ${arm} m.`;
      else if (arpfm) frase = a.z ? `A la ${a.z}: la façana pot arribar a ${arpfm} m.` : `La façana pot arribar a ${arpfm} m.`;
      if (am) frase += ' ' + fmt('alcada_am', { am });
      if (/no\s+catalogats\s+o\s+ressenyats/i.test(p.ordenacio || ''))
        frase += " Segons la fitxa, aquesta és l'alçada dels edificis no catalogats ni ressenyats.";
      // «al»: la xifra que compta com a alçada màxima (per a «Explora el pla»): l'AM de l'edifici;
      // si la fitxa no la dona, la del carener; si tampoc, la de la façana
      part.pr.push({ b: 'B4', o: 5, et: 'Alçada màxima', aj: T.avis_alcades || '',
                     pl: frase.trim(), nk: 'o', c: a.c, niv: 'zona', src: 'fitxa', al: am || arm || arpfm });
    }
    if (!z.length && p.alcades) {
      const m = p.alcades.match(new RegExp('carener:\\s*' + NUM));
      if (m) part.pr.push({ b: 'B4', o: 5, et: 'Alçada màxima', aj: T.avis_alcades || '',
                            pl: `L'edifici pot arribar a ${m[1]} m fins al carener.`, nk: 'o',
                            c: '', niv: 'fitxa', src: 'fitxa', al: m[1] });
    }
    // Si la fitxa no dona cap xifra, la web no pot dir «la trobaràs a la fitxa» sense més: diu
    // què hi ha a la fitxa (un pla parcial, els plànols adjunts, alçades per parts…) o que no en diu res.
    const remetFitxa = sz.some(x => /no la fixa la subzona/.test(
      ((valors[x.c] || valors[(String(x.c).match(/^\d+/) || [''])[0]] || []).find(v => v.p === 'Alçades reguladores') || {}).pl || ''));
    if (remetFitxa && !part.pr.some(i => i.et === 'Alçada màxima')) {
      const o = (p.ordenacio || '') + ' ' + (p.alcades || '');
      let frase = '';
      if (/pla\s+parcial\s+aprovat/i.test(o))
        frase = "La fitxa d'aquesta unitat no dona cap xifra: remet al pla parcial aprovat, que és on es fixen les alçades. El que el pla parcial no reguli ho regulen els paràmetres de la subzona.";
      else if (/al[çc]ad[^.]{0,80}pl[àa]nols\s+adjunts|pl[àa]nols\s+adjunts[^.]{0,80}al[çc]ad/i.test(o))
        frase = "La fitxa d'aquesta unitat fixa les alçades als seus plànols adjunts, no en el text. Consulta-les a la fitxa del BOPA.";
      else if (/podran\s+tenir\s+una\s+al[çc]ada/i.test(o))
        frase = "La fitxa d'aquesta unitat reparteix el sostre en parts, cadascuna amb la seva alçada màxima. Consulta-les a la fitxa del BOPA.";
      else if (!o.trim())
        frase = "No s'ha trobat cap alçada al text de la fitxa d'aquesta unitat. Comprova-ho a la fitxa del BOPA.";
      if (frase) part.pr.push({ b: 'B4', o: 5, et: 'Alçada màxima', aj: T.avis_alcades || '',
                                pl: frase, nk: 'o', c: '', niv: 'fitxa', src: 'fitxa' });
    }
    if (part.edif) part.pr.push({ b: 'B3', o: 5, et: 'Sostre màxim de la unitat',
                                  aj: "Aquí el sostre no surt d'un coeficient: la fitxa l'assigna directament.",
                                  pl: fmt('sostre_fitxa', { edificabilitat: part.edif }), nk: 'o',
                                  c: '', niv: 'fitxa', src: 'fitxa' });
    // el que la fitxa diu dels usos, per completar el «la fitxa en pot excloure algun» de la subzona
    // Els usos. Les fitxes els diuen de quatre maneres, i cadascuna es mostra d'una sola manera:
    //   «excepte»: els de la subzona menys els que la fitxa exclou (la gran majoria: les discoteques);
    //   «llista»:  la fitxa en dona la llista sencera, que substitueix la de la subzona (fitxes de la M04);
    //   «tots»:    els de la subzona, sense exclusions;
    //   «propis»:  àrees diferenciades amb els seus usos (abocador, equipaments…).
    // part.us = claus dels usos admesos (per a «Explora el pla»), part.ux = el que s'exclou, en text.
    {
      const t = (p.usos || '').replace(/^\s*Usos\s*:\s*/i, '').trim();
      const textSub = sz.map(x => ((valors[x.c] || valors[(String(x.c).match(/^\d+/) || [''])[0]] || [])
        .find(v => v.p === 'Usos') || {}).pl || '').filter(Boolean).join(' ');
      const exclosos = txt => [...txt.matchAll(/(?:l[’']ús|els usos)\s+(?:de\s+|d[’'])([^,.;]+?)(?=\s+i\s+l[’']ús|[,.;]|$)/gi)].map(m => m[1].trim());
      let mode, us = null, ux = [];
      if (!t) mode = '';
      else if (/excepte/i.test(t) && /subzona|establerts/i.test(t)) {
        mode = 'excepte'; ux = exclosos(t.split(/excepte/i)[1] || '');
        us = textSub ? usosDe(textSub).filter(k => !ux.some(x => USOS_RE[k].test(x))) : null;
      } else if (/s[’']admeten/i.test(t)) {
        mode = 'llista';
        const [admesos, no] = t.split(/No\s+s[’']admet\w*/i);
        ux = no ? exclosos(no).length ? exclosos(no) : [no.replace(/^[\s:]+|[.\s]+$/g, '')] : [];
        us = usosDe(admesos);
      } else if (/subzona/i.test(t)) { mode = 'tots'; us = textSub ? usosDe(textSub) : null; }
      else { mode = 'propis'; us = usosDe(t); }
      part.um = mode; part.us = us; part.ux = ux;
      const frase = x => /^[aeiouàèéíòóúh]/i.test(x) ? `l'ús d'${x}` : `l'ús de ${x}`;
      const llistaUx = llista(ux.map(frase));
      part.uxf = llistaUx;
      if (mode === 'excepte' && ux.length)
        part.pr.push({ b: 'B2', o: 5, et: 'Usos que exclou la fitxa',
                       aj: 'Dels usos que permet la subzona, la fitxa d\'aquesta unitat en treu aquests.',
                       pl: `La fitxa d'aquesta unitat no hi admet ${llistaUx}. La resta d'usos són els de la subzona.`,
                       nk: 'u', c: '', niv: 'fitxa', src: 'fitxa' });
      else if (mode === 'llista')
        part.pr.push({ b: 'B2', o: 4, et: "Usos d'aquesta unitat",
                       aj: "La fitxa d'aquesta unitat en dona la llista sencera: és la que val, en lloc de la general de la subzona.",
                       pl: `S'hi admeten: ${llista(us.map(k => USOS_NOM[k]))}.` + (ux.length ? ` No s'hi admet ${llistaUx}.` : ''),
                       nk: 'u', c: '', niv: 'fitxa', src: 'fitxa' });
      else if (mode === 'propis')
        part.pr.push({ b: 'B2', o: 4, et: "Usos d'aquesta unitat", aj: "Els usos que fixa la fitxa d'aquesta àrea.",
                       pl: t.replace(/\s+/g, ' '), nk: 'u', c: '', niv: 'fitxa', src: 'fitxa' });
    }
    if (p.gestio) {
      const g = p.gestio.toLowerCase();
      const base = g.includes('pla parcial') ? T.gestio_pla_parcial
                 : (g.includes('directa') ? T.gestio_directa : p.gestio);
      part.pr.push({ b: 'B7', o: 10, et: 'Com es desenvolupa', aj: 'Què cal fer abans de poder edificar.',
                     pl: (base + ' ' + (T.gestio_coda || '')).trim(), nk: 'g', c: '', niv: 'fitxa', src: 'fitxa' });
    }
    for (const pr2 of (prot[idu] || []))
      part.pr.push({ b: 'B8', o: 10, et: pr2.nom, aj: `${pr2.categoria} — ${pr2.tipus}`,
                     pl: pr2.obligacio, c: '', niv: 'fitxa', src: 'prot', art: pr2.article });

    rec.parts.push(part);
  }

  if (!rec.parts.length) continue;
  rec.tf = rec.parts[0].tf;

  // fitxes: totes, amb el volum a què pertanyen
  const doc = Object.fromEntries(F.documents.map(d => [d.id_document, d]));
  for (const f of [...fs].sort((a, b) => (a.vigent === 'SÍ' ? 0 : 1) - (b.vigent === 'SÍ' ? 0 : 1)
                                      || String(a.volum).localeCompare(String(b.volum))
                                      || String(a.modificacio).localeCompare(String(b.modificacio)))) {
    const d = doc[f.id_document] || {};
    rec.fx.push({ idf: f.id_fitxa, m: f.modificacio, v: f.volum, vig: f.vigent === 'SÍ',
                  fase: d.fase_aprovacio, b: `BOPA núm. ${d.bopa_num}, ${d.bopa_data}`,
                  pg: d.bopa_pagina, pdf: f.pdf_drive_id, img: f.planol_drive_id || '',
                  // la fitxa en PDF servida per la mateixa web (public/fitxes/<id_fitxa>.pdf), si hi és;
                  // si no, la web obre la còpia de Drive
                  loc: existsSync(ARREL + `public/fitxes/${f.id_fitxa}.pdf`) ? 1 : 0 });
  }
  UA.push(rec);
}
if (clausBuides.size) {
  console.log(`\nAtenció: ${[...clausBuides].join(', ')} ${clausBuides.size === 1 ? 'té files' : 'tenen files'}`
    + ' a «claus_parametres» però cap no es publica.'
    + '\n  Les unitats que facin servir aquestes claus no en mostraran cap regla. Mira que les files'
    + '\n  tinguin «visible» = SÍ i que no s\u2019hagin desplaçat de columna en enganxar-les.');
}
if (clausMal.length) {
  // Avís, no error: la web surt igual, però aquelles unitats es queden sense els
  // paràmetres d'aquella clau i val més saber-ho que descobrir-ho pel camí.
  const ll = [...new Set(clausMal)];
  console.log(`\nAtenció: ${ll.length} fitxes apunten a una clau que no és a la pestanya «claus»`
    + ' —aquelles unitats no en mostraran els paràmetres:');
  for (const m of ll.slice(0, 10)) console.log('  · ' + m);
  if (ll.length > 10) console.log(`  · …i ${ll.length - 10} més`);
}

UA.sort((a, b) => a.n.toLowerCase().localeCompare(b.n.toLowerCase(), 'ca'));

/* --------- els textos repetits van a un magatzem comú, per pesar menys */
const pool = [], pidx = new Map();
const intern = t => {
  // Hi ha blocs (avisos, propietats de clau) que es comparteixen per referència entre
  // unitats: si ja s'han internat, tornen l'índex i no s'han de tornar a internar.
  if (typeof t === 'number') return t;
  if (!t) return null;
  if (!pidx.has(t)) { pidx.set(t, pool.length); pool.push(t); }
  return pidx.get(t);
};
for (const r of UA) {
  r.tf = intern(r.tf);
  for (const pt of r.parts) {
    pt.raw = Object.fromEntries(Object.entries(pt.raw).map(([k, v]) => [k, intern(v)]));
    pt.res = (pt.res || []).map(intern);
    for (const a of pt.av) a.x = intern(a.x);
    for (const it of pt.pr) for (const k of ['et', 'aj', 'pl']) if (k in it) it[k] = intern(it[k]);
    for (const k of ['cob', 'tf', 'cls', 'np']) pt[k] = intern(pt[k]);
  }
  for (const f of r.fx) { f.fase = intern(f.fase); f.b = intern(f.b); }
}

// Geometria del plànol. El dibuix és data/geometria.json, una entrada per recinte i
// res més; qui diu de quina unitat és cada recinte és la pestanya «recintes» del full.
// Així, reassignar-ne un és tocar una cel·la i tornar a desplegar: no cal refer res.
let mapa = null;
try {
  const geo = JSON.parse(await readFile(ARREL + 'data/geometria.json', 'utf8'));
  const publicades = new Set(UA.map(u => u.id));
  const ua = {};
  let orfes = 0, compartits = 0;
  for (const r of RECINTES) {
    if (r.estat === 'retirat' || r.estat === 'duplicat') continue;
    const ues = uesDe(r);
    if (!ues.length) { orfes++; continue; }
    if (ues.length > 1) compartits++;
    const anell = geo.r[r.id_recinte];
    if (!anell) continue;
    for (const u of ues) if (publicades.has(u)) (ua[u] ||= []).push(anell);
  }
  mapa = { o: geo.o, ua, n: Object.keys(ua).length };
  console.log(`Plànol: ${mapa.n} unitats dibuixades amb ${RECINTES.length} recintes`
    + (compartits ? ` · ${compartits} recintes compartits per més d'una unitat` : '')
    + (orfes ? ` · ${orfes} sense unitat` : ''));
} catch { console.log('\nSense data/geometria.json: la web sortirà sense plànol.'); }

/* ------------------------------------------------------- capes del plànol

   Cada fila de «capes» és un GeoJSON que viu a data/ i que es dibuixa al plànol
   de la portada amb la seva casella al selector. La geometria es guarda igual
   que la de les unitats —Web Mercator, sense l'origen i amb deltes al metre—
   perquè el navegador no hagi d'aprendre dos formats.

   El GeoJSON ha de venir en graus (EPSG:4326), que és el que diu l'estàndard i
   el que treu qualsevol SIG quan li demanes «GeoJSON». Si ve en coordenades del
   cadastre, el build s'atura i t'ho diu.                                        */
let capes = [];
const capesMal = [];
if (mapa) {
  for (const c of (C.capes || [])) {
    if (c.visible !== 'SÍ' || c.id_capa === 'unitats') continue;
    if (!c.fitxer) { capesMal.push(`la capa «${c.id_capa}» no diu quin fitxer és`); continue; }
    try {
      const g = JSON.parse(await readFile(ARREL + c.fitxer, 'utf8'));
      const f = formesDeGeoJSON(g, mapa.o, c.id_capa);
      const color = /^#[0-9a-f]{6}$/i.test((c.color || '').trim()) ? c.color.trim() : '#8C4526';
      // la geometria va a public/capes/<id>.json: la pàgina només la baixa si s'encén la capa
      const cos = JSON.stringify(f);
      await mkdir(ARREL + 'public/capes', { recursive: true });
      await writeFile(ARREL + `public/capes/${c.id_capa}.json`, cos);
      const v = createHash('sha1').update(cos).digest('hex').slice(0, 8);
      capes.push({ i: c.id_capa, n: c.nom_public || c.id_capa, c: color,
                   o: Number(c.ordre) || 50, p: c.per_defecte === 'SÍ',
                   // «ordre_menu»: la posició al selector (l'«ordre» és el de dibuix, de sota a dalt).
                   // «amb_capa»: una capa que no surt al selector i es veu quan n'hi ha una d'aquestes
                   // d'encesa (els codis cadastrals van amb les parcel·les i els edificis)
                   m: Number(c.ordre_menu) || Number(c.ordre) || 50,
                   a: String(c.amb_capa || '').split(/[;,]/).map(t => t.trim()).filter(Boolean),
                   k: c.clicable !== 'NO', f: c.font || '', e: c.etiquetes === 'lluny' ? 'lluny' : c.etiquetes === 'SÍ',
                   u: `capes/${c.id_capa}.json?v=${v}` });
      console.log(`  capa «${c.nom_public || c.id_capa}»: ${f.length} formes`
        + ` · ${Math.round(JSON.stringify(f).length / 1024)} KB`);
    } catch (e) {
      capesMal.push(`la capa «${c.id_capa}» (${c.fitxer}): ${e.message}`);
    }
  }
  capes.sort((a, b) => a.o - b.o);
  // L'índex del cercador: per a les capes amb columna «cerca» (els camps a buscar, separats per
  // «;»), un registre per element amb el text i el punt on és. Va a part, com la geometria.
  const cerca = [];
  for (const c of (C.capes || [])) {
    const camps = String(c.cerca || '').split(';').map(x => x.trim()).filter(Boolean);
    if (c.visible !== 'SÍ' || !camps.length || !capes.some(k => k.i === c.id_capa)) continue;
    const g = JSON.parse(await readFile(ARREL + c.fitxer, 'utf8'));
    for (const f of g.features || []) {
      const pr = f.properties || {}, geo = f.geometry || {};
      let an = geo.type === 'Point' ? [geo.coordinates] : geo.type === 'Polygon' ? geo.coordinates[0]
        : geo.type === 'MultiPolygon' ? geo.coordinates[0][0] : null;
      if (!an || !an.length) continue;
      const lon = an.reduce((s, p) => s + p[0], 0) / an.length, lat = an.reduce((s, p) => s + p[1], 0) / an.length;
      const [mx, my] = aMercator(lon, lat);
      const txt = camps.map(k => pr[k]).filter(Boolean).map(String);
      if (!txt.length) continue;
      cerca.push([c.id_capa, String(pr.nom || txt[0]), txt.join(' · '), Math.round(mx - mapa.o[0]), Math.round(my - mapa.o[1])]);
    }
  }
  if (cerca.length) {
    const cos = JSON.stringify(cerca);
    await mkdir(ARREL + 'public/capes', { recursive: true });
    await writeFile(ARREL + 'public/capes/cerca.json', cos);
    mapa.cerca = `capes/cerca.json?v=${createHash('sha1').update(cos).digest('hex').slice(0, 8)}`;
    console.log(`Cercador: ${cerca.length} elements de les capes · ${Math.round(cos.length / 1024)} KB`);
  }
  if (capes.length) console.log(`Capes: ${capes.length} damunt del plànol`);
}
if (capesMal.length) {
  console.error('\nNo es publica: hi ha capes que no es poden dibuixar.\n');
  for (const m of capesMal) console.error('  · ' + m);
  console.error('\nMira la pestanya «capes» del full: la columna «fitxer» ha de ser el camí'
    + '\ndins del repositori (data/el-que-sigui.geojson) i el fitxer hi ha de ser.'
    + '\nPer treure una capa sense esborrar-la, posa-li «visible» a NO.\n');
  process.exit(1);
}

// Els convenis urbanístics (volum XI): pestanya «convenis», una fila per conveni amb les
// unitats que afecta (separades per «;») i les pàgines del document. Cada unitat en porta la llista.
const convenis = (C.convenis || []).filter(c => c.id_conveni && c.visible !== 'NO').map(c => ({
  i: c.id_conveni, t: c.titol || '', d: c.data || '', o: c.objecte || '', doc: (c.document || '').trim(),
  p0: Number(c.pagina_inici) || 1, p1: Number(c.pagina_fi) || 0,
  ua: String(c.unitats || '').split(/[;,]/).map(x => x.trim()).filter(Boolean) }));
{
  const ids = new Set(UA.map(u => u.id));
  const mal = convenis.flatMap(c => c.ua.filter(u => !ids.has(u)).map(u => `${c.i}: ${u}`));
  if (mal.length) console.log(`⚠ Convenis amb unitats que no existeixen: ${mal.join(', ')}`);
  for (const u of UA) { const cs = convenis.filter(c => c.ua.includes(u.id)).map(c => c.i); if (cs.length) u.cv = cs; }
  console.log(`Convenis: ${convenis.length} · ${UA.filter(u => u.cv).length} unitats en tenen`);
}
const data = { pool, cfg, T, blocs, params, claus, variants, valors, arts, ua: UA, mapa, capes, convenis,
               glossari: C.glossari.filter(g => g.visible === 'SÍ')
                 .map(g => ({ t: g.terme, d: g.definicio_planera })),
               generat: new Date().toISOString() };

await mkdir(ARREL + 'public', { recursive: true });
await writeFile(ARREL + 'public/data.json', JSON.stringify(data));

// El sitemap i el robots.txt: cada unitat publicada hi surt amb la seva pròpia
// URL (/ua/xxx), perquè Google la pugui indexar i posicionar per separat —no
// només la portada. Es regeneren a cada build, així una unitat nova o retirada
// hi queda al dia sense haver-hi de pensar.
const avui = data.generat.slice(0, 10);
const urlXml = (loc, prioritat) =>
  `  <url><loc>${loc}</loc><lastmod>${avui}</lastmod><priority>${prioritat}</priority></url>`;
const sitemap = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urlXml(SITE_URL + '/', '1.0')}
${urlXml(SITE_URL + '/esquema.html', '0.6')}
${urlXml(SITE_URL + '/explora', '0.7')}
${UA.map(u => urlXml(SITE_URL + '/ua/' + encodeURIComponent(u.id), '0.8')).join('\n')}
</urlset>
`;
await writeFile(ARREL + 'public/sitemap.xml', sitemap);

const robots = `User-agent: *
Allow: /
Disallow: /recintes.html

Sitemap: ${SITE_URL}/sitemap.xml
`;
await writeFile(ARREL + 'public/robots.txt', robots);
console.log(`Sitemap: ${UA.length + 3} URL a public/sitemap.xml`);

// src/*.html són només el cos de la pàgina; aquí els emboliquem en un document complet.
// Les primeres línies (<title>, <link> de tipografies, <style>) van al <head>.
// Com que és una SPA amb rutes per camí (/ua/xxx) servides totes pel mateix fitxer
// (vegeu vercel.json), <base href="${BASE}/"> fa que qualsevol ruta relativa —planols/,
// figures/, colors/, annex04/, data.json…— es resolgui sempre des de l'arrel, tant
// se val a quina profunditat estigui la URL que ha demanat el navegador.
const embolcalla = (brut, desc, desti = '/') => {
  const tall = brut.indexOf('</style>');
  const cap = tall < 0 ? '' : brut.slice(0, tall + 8);
  const cos = tall < 0 ? brut : brut.slice(tall + 8).replace(/^\n/, '');
  const titolM = cap.match(/<title>([^<]*)<\/title>/);
  const titol = titolM ? titolM[1] : 'POUP Encamp';
  const url = SITE_URL + desti;
  const jsonLd = desti === '/' ? `<script type="application/ld+json">${
    JSON.stringify({ '@context': 'https://schema.org', '@type': 'WebSite',
      name: 'POUP Encamp', url: SITE_URL + '/', description: desc, inLanguage: 'ca' })
  }</script>\n` : '';
  return `<!doctype html>
<html lang="ca">
<head>
<meta charset="utf-8">
<base href="${BASE}/">
<meta name="google-site-verification" content="${GSC}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="${desc}" id="meta-desc">
<meta name="robots" content="index,follow">
<link rel="canonical" href="${url}" id="canonical">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="icon" href="favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<meta name="theme-color" content="#FFFFFF">
<!-- Cloudflare Web Analytics: visites sense galetes ni dades personals (es consulta al tauler de Cloudflare) -->
<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{"token": "50c212e29eb14acda169a855d994416b"}'></script>
<meta property="og:type" content="website">
<meta property="og:site_name" content="POUP Encamp">
<meta property="og:locale" content="ca_AD">
<meta property="og:title" content="${titol}" id="og-title">
<meta property="og:description" content="${desc}" id="og-desc">
<meta property="og:url" content="${url}" id="og-url">
<meta name="twitter:card" content="summary">
<script>document.documentElement.classList.add('js')</script>
${jsonLd}<style>*{margin:0}img{max-width:100%}[hidden]{display:none!important}.js .pre{display:none}</style>
${cap}
</head>
<body>
${cos}
</body>
</html>
`;
};

// La marca de la web és «POUP Encamp», però el pla es diu POUPE (Pla d'Ordenació i Urbanisme
// Parroquial d'Encamp) i és així com el busca la gent: «POUPE», «POUPE Encamp», «pla urbanístic
// d'Encamp»… Els títols i les descripcions per als cercadors porten totes aquestes formes.
const DESC_INICI = "Consulta el POUPE, el pla d'ordenació i urbanisme d'Encamp: què diu de cada unitat d'actuació i parcel·la, " +
  "amb el plànol urbanístic, el cadastre i la toponímia. En llenguatge planer i amb l'article de la norma a cada punt.";
// L'estil i el codi de la SPA van a fitxers a part (app.css, app.js, amb la versió al nom
// de la consulta): així les 400 pàgines de les unitats pesen poc i el navegador els
// descarrega un sol cop per a totes.
let doc = embolcalla(await readFile(ARREL + 'src/index.html', 'utf8'), DESC_INICI, '/');
{
  const ver = t => createHash('sha1').update(t).digest('hex').slice(0, 10);
  const css = doc.match(/<style>\n([\s\S]*?)<\/style>/);          // l'estil gran (el petit va en una línia)
  if (css) {
    await writeFile(ARREL + 'public/app.css', css[1]);
    doc = doc.replace(css[0], () => `<link rel="stylesheet" href="app.css?v=${ver(css[1])}">`);
  }
  const js = doc.match(/<script>\n([\s\S]*?)<\/script>\n\s*<\/body>/);
  if (js) {
    await writeFile(ARREL + 'public/app.js', js[1]);
    doc = doc.replace(js[0], () => `<script src="app.js?v=${ver(js[1])}"></script>\n</body>`);
  }
}

/* --------- pàgines estàtiques per als cercadors
   La web és una SPA: sense JavaScript, cada URL era una pàgina buida i Google només
   en veia el que s'entretenia a executar. Ara cada /ua/xxx és un fitxer propi
   (public/ua/xxx.html, servit per vercel.json) amb el títol, la descripció, l'enllaç
   canònic i el contingut principal de la fitxa ja escrits. Quan el JavaScript arrenca,
   la SPA substitueix aquest contingut pel de sempre: és el mateix, però interactiu. */
const escH = t => String(t ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const PL = data.pool;
const pv = i => (typeof i === 'number' ? PL[i] : i) || '';
const NOM_CLS = { SUC: 'sòl urbà consolidat', SUCc: 'sòl urbà consolidat', SUNC: 'sòl urbà no consolidat',
                  SUBLE: 'sòl urbanitzable', SNU: 'sòl no urbanitzable', SNUBLE: 'sòl no urbanitzable' };
const ldJson = o => `<script type="application/ld+json">${JSON.stringify(o).replace(/</g, '\\u003c')}</script>`;
const ORG = { '@type': 'AdministrativeArea', name: 'Encamp', containedInPlace: { '@type': 'Country', name: 'Andorra' } };
function pagina({ titol, desc, cami, img, ld, cos }) {
  const url = SITE_URL + cami;
  let h = doc
    .replace(/<title>[^<]*<\/title>/, `<title>${escH(titol)}</title>`)
    .replace(/<meta name="description" content="[^"]*" id="meta-desc">/,
      `<meta name="description" content="${escH(desc)}" id="meta-desc">`)
    .replace(/<meta property="og:title" content="[^"]*"/, `<meta property="og:title" content="${escH(titol)}"`)
    .replace(/<meta property="og:description" content="[^"]*"/, `<meta property="og:description" content="${escH(desc)}"`)
    .replace(/<link rel="canonical" href="[^"]*"/, `<link rel="canonical" href="${url}"`)
    .replace(/<meta property="og:url" content="[^"]*"/, `<meta property="og:url" content="${url}"`)
    .replace('<meta name="twitter:card" content="summary">',
      (img ? `<meta property="og:image" content="${SITE_URL}/${img}">\n<meta name="twitter:card" content="summary_large_image">`
           : '<meta name="twitter:card" content="summary">'));
  // el JSON-LD genèric de l'embolcall se substitueix pel de cada pàgina
  h = h.replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>\n/, '');
  if (ld) h = h.replace('</head>', ld + '\n</head>');
  // El contingut estàtic és per als cercadors i per a qui no té JavaScript. Amb JavaScript
  // s'amaga des del primer instant (la classe «js» la posa el <head>), i així no es veu mig
  // segon de llista abans que la SPA pinti la pàgina de debò.
  return h.replace('<main id="app" class="wrap"></main>', `<main id="app" class="wrap"><div class="pre">${cos}</div></main>`);
}

// la portada: la llista de totes les unitats, perquè cada fitxa tingui un enllaç que la porti
const llistaUA = [...UA].sort((a, b) => a.n.localeCompare(b.n, 'ca'));
const cosInici = `<h1>El POUP d'Encamp</h1>
<p>${escH(T.home_subtitol || '')}</p>
<p>Busca la teva unitat d'actuació, el codi o la referència cadastral de la parcel·la o el nom d'un lloc
de la parròquia: el plànol hi porta i diu quina part del Pla d'Ordenació i Urbanisme Parroquial d'Encamp
(POUPE) s'hi aplica: les normes urbanístiques, la classificació del sòl, les zones i
subzones i els paràmetres d'edificació de cada unitat.</p>
<h2>Unitats d'actuació</h2>
<ul>${llistaUA.map(u => `<li><a href="ua/${encodeURIComponent(u.id)}">${escH(u.n)}</a></li>`).join('')}</ul>
<p><a href="esquema.html">Qui regula què</a>: quin nivell del pla decideix cada paràmetre.</p>`;
await writeFile(ARREL + 'public/index.html', pagina({
  titol: "POUPE Encamp · Pla urbanístic d'Encamp: unitats d'actuació i cadastre",
  desc: DESC_INICI, cami: '/', img: 'og.jpg',
  ld: ldJson({ '@context': 'https://schema.org', '@type': 'WebSite', name: 'POUP Encamp',
    alternateName: ['POUPE Encamp', "POUP d'Encamp", "Pla urbanístic d'Encamp"], url: SITE_URL + '/', inLanguage: 'ca', description: DESC_INICI,
    about: { '@type': 'Legislation', name: "Pla d'Ordenació i Urbanisme Parroquial d'Encamp",
             alternateName: ['POUPE', 'POUPE 2019', "POUPE d'Encamp", "Pla urbanístic d'Encamp"], legislationJurisdiction: ORG } }),
  cos: cosInici }));

await writeFile(ARREL + 'public/explora.html', pagina({
  titol: "Explora el POUPE · Mapa de paràmetres urbanístics d'Encamp",
  desc: "Pinta el plànol d'Encamp segons l'alçada màxima, la classificació del sòl, la zona, l'edificabilitat, la parcel·la mínima o els usos admesos de cada unitat d'actuació del POUPE.",
  cami: '/explora', img: 'og.jpg',
  ld: ldJson({ '@context': 'https://schema.org', '@type': 'WebPage', name: 'Explora el POUPE', url: SITE_URL + '/explora', inLanguage: 'ca' }),
  cos: `<h1>Explora el pla</h1><p>Un plànol d'Encamp que pinta les unitats d'actuació del POUPE segons
l'alçada màxima, la classificació del sòl, la zona, el coeficient d'edificabilitat, la gestió, la parcel·la
mínima, l'ocupació, la superfície o els usos admesos, i que permet filtrar-les.</p><p><a href="./">Tornar al plànol i al cercador</a></p>` }));
await mkdir(ARREL + 'public/ua', { recursive: true });
const planols = new Set(await readdir(ARREL + 'public/planols').catch(() => []));
for (const u of UA) {
  const P = (u.parts || [])[0] || {};
  const cls = NOM_CLS[pv(P.cls)] || pv(P.cls);
  const clau = pv(P.clau);
  const res = (P.res || []).map(pv).filter(Boolean);
  const zones = [...(P.z || []), ...(P.sz || [])];
  const subz = [...new Set((P.sz || []).map(z => (String(pv(z.c)).match(/^\d+/) || [''])[0]).filter(Boolean))];
  const fitxa = (P.pr || []).map(it => [pv(it.et), pv(it.pl)]).filter(([e, t]) => e && t);
  const params = subz.flatMap(c => (data.valors[c] || []).map(v => [v.p, v.pl || v.no])).filter(([e, t]) => e && t);
  const img = P.idf && planols.has(P.idf + '.webp') ? `planols/${P.idf}.webp` : '';
  const titol = `${u.n} · Unitat d'actuació · POUPE Encamp`;
  const desc = (`${u.n} (Encamp): ${cls ? cls + ', ' : ''}${P.sup ? P.sup + ' m², ' : ''}${clau ? 'clau ' + clau + '. ' : ''}` +
    "Què s'hi pot construir segons el POUPE (pla urbanístic d'Encamp): usos, alçades, sostre, parcel·la mínima i plànol.").slice(0, 300);
  const cami = '/ua/' + encodeURIComponent(u.id);
  const ld = ldJson({ '@context': 'https://schema.org', '@graph': [
    { '@type': 'WebPage', name: titol, url: SITE_URL + cami, inLanguage: 'ca', description: desc,
      isPartOf: { '@type': 'WebSite', name: 'POUP Encamp', url: SITE_URL + '/' },
      about: { '@type': 'Place', name: `${u.n} (unitat d'actuació)`, containedInPlace: ORG },
      ...(img ? { primaryImageOfPage: SITE_URL + '/' + img } : {}) },
    { '@type': 'BreadcrumbList', itemListElement: [
      { '@type': 'ListItem', position: 1, name: 'POUP Encamp', item: SITE_URL + '/' },
      { '@type': 'ListItem', position: 2, name: u.n, item: SITE_URL + cami }] }] });
  const dl = l => l.map(([e, t]) => `<dt>${escH(e)}</dt><dd>${escH(t)}</dd>`).join('');
  const cos = `<p><a href="./">← Totes les unitats</a></p>
<h1>${escH(u.n)}</h1>
<p>Unitat d'actuació del Pla d'Ordenació i Urbanisme Parroquial d'Encamp (POUPE), el pla urbanístic de la parròquia.</p>
<dl>${cls ? `<dt>Classificació</dt><dd>${escH(cls)}</dd>` : ''}${P.sup ? `<dt>Superfície</dt><dd>${escH(P.sup)} m²</dd>` : ''}${clau ? `<dt>Clau</dt><dd>${escH(clau)}</dd>` : ''}</dl>
${res.map(r => `<p>${escH(r)}</p>`).join('\n')}
${zones.length ? `<p>Zones i subzones: ${zones.map(z => escH(pv(z.n) && pv(z.n) !== pv(z.c) ? `${pv(z.c)} (${pv(z.n)})` : pv(z.c))).join(', ')}.</p>` : ''}
${img ? `<p><img src="${img}" alt="Plànol de la unitat d'actuació ${escH(u.n)}" width="600" loading="lazy"></p>` : ''}
${(u.cv || []).length ? `<h2>Convenis urbanístics</h2>${u.cv.map(i => convenis.find(c => c.i === i)).filter(Boolean).map(c =>
  `<p><b>${escH(c.t)}</b> (${escH(c.d)}): ${escH(c.o)}</p>`).join('')}` : ''}
${fitxa.length ? `<h2>El que diu la fitxa</h2><dl>${dl(fitxa)}</dl>` : ''}
${params.length ? `<h2>Paràmetres de la subzona</h2><dl>${dl(params)}</dl>` : ''}`;
  await writeFile(ARREL + `public/ua/${u.id}.html`, pagina({ titol, desc, cami, img, ld, cos }));
}
console.log(`Pàgines estàtiques: ${UA.length} a public/ua/`);
/* --------- la pàgina de l'esquema: qui regula què, amb el text dels articles
   El cos és src/esquema.html; d'allà se'n treuen els articles que cita i s'hi
   incrusta el text que en guarda la pestanya Normativa_apartats. */
const brutEsq = await readFile(ARREL + 'src/esquema.html', 'utf8');
const citats = new Set((brutEsq.match(/Article \d+/g) || []));
const artsEsq = {};
for (const r of F.apartats) {
  if (!citats.has(r.article)) continue;
  (artsEsq[r.article] ||= { t: (arts[r.article] || {}).t || '',
                           f: (F.articles.find(a => a.article === r.article) || {}).bopa || '',
                           ap: [] })
    .ap.push([r.apartat, (r.text || '').trim()]);
}
// els articles de zona i subzona porten tots els paràmetres en un sol apartat inacabable;
// la pestanya Claus_parametres els té partits per lletra, que és com es llegeixen
const clausArt = {};
for (const r of F.claus_parametres) {
  if (!citats.has(r.article)) continue;
  (clausArt[r.article] ||= []).push({
    c: r.clau, l: r.lletra, p: r.parametre, v: r.valor_original,
    n: r.valor_numeric, u: r.unitat, r: r.remet_a });
}
await writeFile(ARREL + 'public/esquema.html',
  embolcalla(brutEsq.replace('__CLAUS__', () => JSON.stringify(clausArt).replace(/</g, '\\u003c'))
    .replace('__ARTICLES__',
    () => JSON.stringify(artsEsq).replace(/</g, '\\u003c')),
    "Quin nivell del POUPE d'Encamp decideix cada paràmetre: la fitxa, la subzona, la zona o les normes genèriques.",
    '/esquema.html'));
console.log(`Esquema: ${Object.keys(artsEsq).length} articles incrustats a public/esquema.html`);

/* --------- la pàgina per assignar recintes a unitats
   Va a part de la web pública: és una eina de manteniment. Hi porta la geometria, la
   taula de recintes i els noms de les unitats, i prou. */
try {
  const geo = JSON.parse(await readFile(ARREL + 'data/geometria.json', 'utf8'));
  const nom = Object.fromEntries(F.unitats.map(u => [u.id_ua, u.nom_public || u.nom_oficial]));
  const dadesRec = {
    o: geo.o,
    r: RECINTES.filter(r => geo.r[r.id_recinte]
                        && r.estat !== 'retirat' && r.estat !== 'duplicat').map(r => ({
      i: r.id_recinte, g: geo.r[r.id_recinte], u: uesDe(r),
      c: (r.capa_dwg || '').replace('01 ', '').replace('UA ', '').trim(),
      s: r.superficie_dwg, n: r.nom_dwg, a: r.assignat_per })),
    // la superfície que diu la fitxa: és el que permet veure si a una unitat de
    // diverses peces encara li'n falta alguna
    u: F.unitats.filter(u => u.estat !== 'derogada').map(u => {
      const fs = (fitxes[u.id_ua] || []).filter(f => f.vigent === 'SÍ');
      const urb = fs.filter(f => f.volum !== 'VII');
      const p = urb[0] || fs[0] || {};
      return {
        i: u.id_ua, n: nom[u.id_ua],
        s: urb.reduce((t, f) => t + (Number(String(f.superficie_m2).replace(/\./g, '').replace(',', '.')) || 0), 0),
        c: p.classificacio || '', k: [p.zones, p.subzones].filter(Boolean).join(' / '),
        t: p.tipus_fitxa || '', v: p.volum || '',
        // les fitxes vigents, per ensenyar-ne el plànol
        f: fs.map(f => ({ id: f.id_fitxa, v: f.volum, s: f.superficie_m2,
                          c: f.classificacio, g: f.gestio || '' })),
      };
    }),
  };
  // les etiquetes del plànol: el nom, allà on el delineant el va escriure
  try {
    dadesRec.e = JSON.parse(await readFile(ARREL + 'data/etiquetes.json', 'utf8'));
  } catch { dadesRec.e = {}; }
  // la taula sencera i les seves capçaleres: la pàgina ha de poder reescriure el CSV
  dadesRec.csv = { cols: Object.keys(RECINTES[0] || {}), files: RECINTES };
  const brutRec = await readFile(ARREL + 'src/recintes.html', 'utf8');
  await writeFile(ARREL + 'public/recintes.html',
    embolcalla(brutRec.replace('__RECINTES__',
      () => JSON.stringify(dadesRec).replace(/</g, '\\u003c')),
      'Eina interna per assignar els recintes del plànol a les unitats.', '/recintes.html')
      .replace('<meta name="robots" content="index,follow">', '<meta name="robots" content="noindex">'));
  const falten = dadesRec.r.filter(r => !r.u.length).length;
  console.log(`Recintes: ${dadesRec.r.length} a public/recintes.html`
    + (falten ? ` · ${falten} encara sense unitat` : ' · tots assignats'));
} catch (e) { console.log('Sense data/geometria.json: no es genera la pàgina de recintes.'); }

console.log(`\nFet: ${UA.length} unitats · ${Math.round(JSON.stringify(data).length / 1024)} KB a public/data.json`);
