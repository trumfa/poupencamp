// Encamp: passa el full de càlcul del POUPE (Google Sheets) a JSON dins del repositori, a norma/encamp/.
//
//   norma/encamp/taules/<pestanya>.json   les pestanyes de la norma: documents, fitxes, unitats, articles, apartats,
//                                         claus, claus_parametres, proteccions
//   norma/encamp/web/<pestanya>.json      les de contingut de la web: config, textos, blocs, parametres, avisos,
//                                         glossari, capes, convenis
//
// Cada fitxer és { "columnes": [...], "files": [ {columna: valor}, ... ] }: les mateixes columnes i el mateix ordre que
// al full; els camps buits no s'escriuen. Des d'ara aquests JSON són la font (els llegeix scripts/build-data.mjs) i el
// full ja no cal. Aquest guió només serveix per a la migració o per tornar a importar des del full si mai cal:
//
//   node scripts/encamp/full-a-json.mjs              (des del full de config.mjs)
//   node scripts/encamp/full-a-json.mjs CARPETA_CSV  (des de <pestanya>.csv baixats)
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { FULL, PESTANYES } from '../config.mjs';

const ARREL = new URL('../..', import.meta.url).pathname;
const CSV = process.argv[2];

function parseCSV(text) {
  const files = [];
  let camp = '', fila = [], dins = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (dins) { if (c === '"') { if (text[i + 1] === '"') { camp += '"'; i++; } else dins = false; } else camp += c; }
    else if (c === '"') dins = true;
    else if (c === ',') { fila.push(camp); camp = ''; }
    else if (c === '\n') { fila.push(camp); files.push(fila); fila = []; camp = ''; }
    else if (c !== '\r') camp += c;
  }
  if (camp || fila.length) { fila.push(camp); files.push(fila); }
  return files;
}

async function llegeix(nom) {
  if (CSV) return readFile(join(CSV, `${nom}.csv`), 'utf8');
  const r = await fetch(`https://docs.google.com/spreadsheets/d/${FULL}/gviz/tq?tqx=out:csv&headers=1&sheet=${encodeURIComponent(nom)}`);
  if (!r.ok) throw new Error(`${nom}: ${r.status}`);
  return r.text();
}

for (const [dir, noms] of [['taules', PESTANYES.bd], ['web', PESTANYES.contingut]]) {
  await mkdir(join(ARREL, 'norma', 'encamp', dir), { recursive: true });
  for (const nom of noms) {
    const f = parseCSV(await llegeix(nom));
    const columnes = f[0].map(c => (c || '').trim());
    const files = f.slice(1).map(r => Object.fromEntries(columnes.map((c, i) => [c, (r[i] ?? '').trim()]).filter(([c, v]) => c && v !== '')))
      .filter(o => Object.keys(o).length);
    // una fila per línia: els canvis es veuen bé als diffs
    const cos = `{\n "columnes": ${JSON.stringify(columnes.filter(Boolean))},\n "files": [\n${files.map(o => '  ' + JSON.stringify(o)).join(',\n')}\n ]\n}\n`;
    await writeFile(join(ARREL, 'norma', 'encamp', dir, `${nom}.json`), cos);
    console.log(`${dir}/${nom}.json: ${files.length} files`);
  }
}
