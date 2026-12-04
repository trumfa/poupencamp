// Les peces comunes de l'urbacad.ad «global»: el menú de dalt (el mateix a la portada, al contacte i, a
// l'ordinador, a les pàgines de cada parròquia), el plànol d'Andorra de la portada i la pàgina de contacte.
//
// El plànol és un SVG fet aquí a partir de data/andorra/mapa.json (límits parroquials i nuclis de l'IDE del
// Govern, vegeu scripts/mapa-andorra.py): les parròquies en blaus, els nuclis amb un punt blau fort. Clicar
// un punt fa un zoom suau cap allà i obre el plànol de la parròquia centrat en aquell punt
// (/<parròquia>/?c=lon,lat&z=16), amb una transició de vista entre pàgines on el navegador en sap fer.

// [id a la web, nom, què hi ha: 'poup' | 'cadastre' | null]
export const PARRS = [
  ['canillo', 'Canillo', 'poup'], ['encamp', 'Encamp', 'poup'], ['ordino', 'Ordino', 'poup'],
  ['massana', 'La Massana', 'tramit'], ['andorra-la-vella', 'Andorra la Vella', 'poup'],
  ['escaldes', 'Escaldes-Engordany', 'nomespoup'], ['sant-julia', 'Sant Julià de Lòria', 'nomespoup'],
];
const ESTAT = { poup: 'POUP i cadastre', nomespoup: 'POUP', tramit: 'POUP en tràmit i cadastre', tramitsol: 'POUP en tràmit', cadastre: 'Cadastre', null: 'Pròximament' };
// què té cada parròquia de base (abans de l'activació): s'apaga des de /admin/parroquies (data/activacio.json)
const BASE = Object.fromEntries(PARRS.map(p => [p[0], p[2]]));
export const TE = id => ({ poup: ['poup', 'nomespoup', 'tramit'].includes(BASE[id]), cadastre: ['poup', 'tramit', 'cadastre'].includes(BASE[id]) });
// aplica data/activacio.json: canvia l'estat de cada parròquia (menú, portada, plànol) i el to del plànol.
// Torna { id: { poup, cadastre } } amb el que realment es publica.
export function aplicaActivacio(cfg) {
  const out = {};
  for (const p of PARRS) {
    const t = TE(p[0]), c = (cfg && cfg[p[0]]) || {};
    const poup = t.poup && c.poup !== false, cadastre = t.cadastre && c.cadastre !== false;
    out[p[0]] = { poup, cadastre };
    p[2] = poup && cadastre ? BASE[p[0]] : poup ? (BASE[p[0]] === 'tramit' ? 'tramitsol' : 'nomespoup') : cadastre ? 'cadastre' : null;
    if (p[2] !== BASE[p[0]]) TONS[p[0]] = p[2] === null ? '#D3E3F5' : p[2] === 'cadastre' ? '#9CC0E8' : '#6FA0DA';
  }
  return out;
}
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');

/* ---------------------------------------------------------------- menú global */
// actual: 'inici' | 'contacte' | l'id d'una parròquia
export function navGlobal(actual, { marca = '' } = {}) {
  const pq = PARRS.map(([id, nom, e]) => e
    ? `<a href="/${id}/"${actual === id ? ' aria-current="page"' : ''}><b>${nom}</b><span>${ESTAT[e]}</span></a>`
    : `<span class="gn-prox"><b>${nom}</b><span>Pròximament</span></span>`).join('');
  return `<nav class="gn" aria-label="Urbacad">${marca}<div class="gn-l">
<a href="/"${actual === 'inici' ? ' aria-current="page"' : ''}>Inici</a>
<div class="gn-dd"><button type="button" aria-haspopup="true"${PARRS.some(p => p[0] === actual) ? ' class="gn-act"' : ''}>Parròquies<svg viewBox="0 0 10 6" width="10" height="6" aria-hidden="true"><path d="M1 1l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6"/></svg></button>
<div class="gn-m">${pq}</div></div>
<a href="/contacte/"${actual === 'contacte' ? ' aria-current="page"' : ''}>Contacte</a></div></nav>`;
}
// la barra de dalt (la mateixa a tota la web) i la barra de pestanyes de cada parròquia
export const BAR_CSS = `
.gn{flex:1;min-height:60px}
.gn-marca{display:flex;align-items:center;gap:8px;color:var(--gn-ink,#0D1B33);text-decoration:none;font-weight:700;font-size:17px;
  letter-spacing:-.01em;font-family:Inter,-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif}
.gn-logo{height:28px;width:auto;flex:none}
@media (max-width:720px){.gn-marca span{display:none}.gn{gap:6px}.gn-l>a,.gn-dd>button{padding:9px 9px}}
.pqnav{border-bottom:1px solid var(--gn-line,#E1E6EC)}
.pqnav .wrap{display:flex;align-items:stretch;gap:4px;overflow-x:auto;scrollbar-width:none;
  font:500 14.5px/1 Inter,-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif}
.pqnav .wrap::-webkit-scrollbar{display:none}
.pqnav-n{font-weight:700;font-size:15.5px;padding:15px 14px 15px 0;margin-right:6px;border-right:1px solid var(--gn-line,#E1E6EC);
  color:var(--gn-ink,#0D1B33);white-space:nowrap;display:flex;align-items:center}
.pqnav a{display:flex;align-items:center;padding:15px 12px 13px;color:var(--gn-ink3,#7A8494);text-decoration:none;white-space:nowrap;
  border-bottom:2px solid transparent}
.pqnav a:hover{color:var(--gn-ink,#0D1B33)}
.pqnav a[aria-current]{color:var(--gn-blau,#1F71B8);border-bottom-color:currentColor;font-weight:600}`;
export const NAV_CSS = `
.gn{display:flex;align-items:center;gap:18px;font:500 14.5px/1 Inter,-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif}
.gn-l{display:flex;align-items:center;gap:2px;margin-left:auto}
.gn-l>a,.gn-dd>button{color:inherit;text-decoration:none;padding:9px 12px;border-radius:9px;background:none;border:0;font:inherit;cursor:pointer;
  display:inline-flex;align-items:center;gap:6px;opacity:.86}
.gn-l>a:hover,.gn-dd>button:hover,.gn-dd:focus-within>button{opacity:1;background:color-mix(in srgb,currentColor 9%,transparent)}
.gn-l>a[aria-current],.gn-dd>button.gn-act{opacity:1;font-weight:650}
.gn-dd{position:relative}
.gn-m{display:none;position:absolute;right:0;top:100%;padding-top:6px;min-width:250px;z-index:60}
.gn-dd:hover .gn-m,.gn-dd:focus-within .gn-m{display:block}
.gn-m::before{content:"";display:block;position:absolute;inset:6px 0 0;border-radius:12px;background:var(--gn-paper,#fff);
  border:1px solid var(--gn-line,#E1E6EC);box-shadow:0 18px 40px -18px rgba(13,27,51,.35)}
.gn-m>*{position:relative;display:flex;justify-content:space-between;align-items:baseline;gap:14px;padding:9px 14px;color:var(--gn-ink,#0D1B33);
  text-decoration:none;font-size:14px}
.gn-m>*:first-child{margin-top:6px}.gn-m>*:last-child{margin-bottom:6px}
.gn-m b{font-weight:600}.gn-m span span,.gn-m a span{font-size:12px;color:var(--gn-ink3,#7A8494)}
.gn-m a:hover{background:var(--gn-hover,#E6F1FA)}.gn-m a[aria-current] b{color:var(--gn-blau,#1F71B8)}
.gn-m .gn-prox{opacity:.55}`;

/* ---------------------------------------------------------------- plànol d'Andorra */
// tons de blau: més intensos on hi ha el POUP, més pàl·lids on només hi ha el cadastre o res encara
export const TONS = { canillo: '#4C8AD2', encamp: '#2F6FBF', ordino: '#3D7CC8', massana: '#9CC0E8', 'andorra-la-vella': '#86B0E0',
  escaldes: '#6FA0DA', 'sant-julia': '#6FA0DA' };
// els nuclis que s'escriuen primer (la resta, si hi caben)
// l'ordre en què s'intenta escriure el nom dels nuclis (de més a menys habitants, 2021): si no hi cap, queda el punt
const PRIORITAT = ['Arinsal', 'El Pas de la Casa', 'Santa Coloma', 'Les Bons', 'Vila', 'Aixirivall', 'Anyós', 'La Cortinada',
  'El Tarter', "L'Aldosa de la Massana", 'Sispony', 'Soldeu', 'Erts', 'Incles', 'Sornàs', 'Ransol', 'Pal', "L'Aldosa de Canillo",
  'Arans', 'Llorts', 'El Serrat', 'Auvinyà', 'Juberri', 'Nagol', 'Fontaneda', 'Certers', 'Aixovall', 'Prats', 'El Forn', 'Meritxell',
  'Ansalonga', 'Bixessarri', 'Segudet', 'Escàs', 'Els Plans', 'Engolasters', 'Engordany', 'Ràmio', 'Entremesaigües',
  "Els Vilars d'Engordany", 'La Margineda', 'El Tremat', 'El Puiol del Piu', 'Xixerella', 'El Vilar', 'Llumeneres'];

export function mapaAndorra(M) {
  const tots = M.parroquies.flatMap(p => p.anells[0]);
  const PAD = 1200;
  const x0 = Math.min(...tots.map(p => p[0])) - PAD, x1 = Math.max(...tots.map(p => p[0])) + PAD;
  const y0 = Math.min(...tots.map(p => -p[1])) - PAD, y1 = Math.max(...tots.map(p => -p[1])) + PAD;
  const W = x1 - x0, H = y1 - y0;
  const U = W / 1000;               // unitats del dibuix per píxel, amb el plànol a 1000 px d'ample
  const camí = a => 'M' + a.map(([x, y]) => `${x} ${-y}`).join('L') + 'Z';
  const estat = Object.fromEntries(PARRS.map(p => [p[0], p]));
  const idPq = Object.fromEntries(PARRS.map(p => [p[1], p[0]]));

  // etiquetes: primer les de les parròquies, després els caps i la resta de nuclis on no xoquin
  const caixes = [];
  const xoca = b => caixes.some(c => b[0] < c[2] && b[2] > c[0] && b[1] < c[3] && b[3] > c[1]);
  const ample = (t, mida, pes = 1) => t.length * mida * 0.56 * pes;
  const etiqPq = M.parroquies.map(p => {
    const petita = p.id === 'andorra-la-vella' || p.id === 'escaldes';
    const mida = (petita ? 11 : 15) * U, linies = petita ? p.nom.toUpperCase().split(/[ -](?=[A-Z])/).length > 1
      ? (p.id === 'escaldes' ? ['ESCALDES-', 'ENGORDANY'] : ['ANDORRA', 'LA VELLA']) : [p.nom.toUpperCase()] : [p.nom.toUpperCase()];
    const [ex, ey] = [p.etiqueta[0], -p.etiqueta[1] + (p.id === 'andorra-la-vella' ? 700 : p.id === 'escaldes' ? -400 : 0)];
    const aw = Math.max(...linies.map(l => ample(l, mida, 1.12))), ah = mida * 1.15 * linies.length;
    caixes.push([ex - aw * 0.62, ey - ah * 0.75, ex + aw * 0.62, ey + ah * 0.6]);
    const clar = !['poup'].includes(estat[p.id][2]), prox = !estat[p.id][2];
    // una parròquia desactivada: només el nom i «Pròximament», sense pobles, i no es pot clicar
    return `<text class="pq-n${clar ? ' clar' : ''}${petita ? ' petita' : ''}${prox ? ' prox' : ''}" data-pq="${p.id}" x="${ex}" y="${ey}" font-size="${mida.toFixed(0)}">${
      linies.map((l, i) => `<tspan x="${ex}" dy="${linies.length > 1 ? (i ? '1.1em' : '-0.2em') : '0.35em'}">${esc(l)}</tspan>`).join('')}${
      prox ? `<tspan class="pq-prox" x="${ex}" dy="1.35em" font-size="${(mida * 0.62).toFixed(0)}">Pròximament</tspan>` : ''}</text>`;
  });
  const R = 3.6 * U, RC = 5.2 * U, MIDA = 11 * U;
  const actiu = n => !!estat[idPq[n.pq]]?.[2];
  const pobles = M.poblacions.filter(actiu);
  for (const n of pobles) caixes.push([n.x - R, -n.y - R, n.x + R, -n.y + R]);
  const ordre = [...pobles].sort((a, b) => (b.cap - a.cap) || ((PRIORITAT.indexOf(a.nom) + 1 || 99) - (PRIORITAT.indexOf(b.nom) + 1 || 99)));
  const etiqN = [];
  for (const n of ordre) {
    if (n.cap) continue;   // els caps de parròquia ja tenen el nom de la parròquia al costat
    const w = ample(n.nom, MIDA), h = MIDA * 1.05, x = n.x, y = -n.y, g = R + 2 * U;
    const opcions = [[x + g, y - h / 2, 'start', x + g, y + MIDA * 0.36], [x - g - w, y - h / 2, 'end', x - g, y + MIDA * 0.36],
      [x - w / 2, y - g - h, 'middle', x, y - g - MIDA * 0.25], [x - w / 2, y + g, 'middle', x, y + g + MIDA * 0.8]];
    for (const [bx, by, anc, tx, ty] of opcions) {
      const b = [bx, by, bx + w, by + h];
      if (b[0] < x0 || b[2] > x1 || xoca(b)) continue;
      caixes.push(b);
      etiqN.push(`<text class="nu-n${PRIORITAT.includes(n.nom) ? '' : ' menor'}" data-x="${n.x}" data-y="${-n.y}" data-pq="${idPq[n.pq]}" x="${tx.toFixed(0)}" y="${ty.toFixed(0)}" text-anchor="${anc}">${esc(n.nom)}</text>`);
      break;
    }
  }
  const svg = `<svg id="and" viewBox="${x0} ${y0} ${W} ${H}" data-o="${M.o.join(',')}" role="img" aria-label="Plànol d'Andorra: clica una parròquia per obrir-ne el plànol"
  style="--u:${U.toFixed(2)}" xmlns="http://www.w3.org/2000/svg">
<g class="pqs">${M.parroquies.map(p => `<path data-pq="${p.id}" class="pq${estat[p.id][2] ? '' : ' prox'}" fill="${TONS[p.id]}" d="${p.anells.map(camí).join('')}" fill-rule="evenodd"><title>${esc(p.nom)} · ${ESTAT[estat[p.id][2]]}</title></path>`).join('')}</g>
<g class="ets" font-size="${MIDA.toFixed(0)}">${etiqPq.join('')}${etiqN.join('')}</g>
<g class="nus">${pobles.map(n => `<circle class="nu${n.cap ? ' cap' : ''}" data-pq="${idPq[n.pq]}" cx="${n.x}" cy="${-n.y}" r="${(n.cap ? RC : R).toFixed(0)}"><title>${esc(n.nom)}</title></circle>`).join('')}</g>
</svg>`;
  return svg;
}

export const MAPA_CSS = `
.and{position:relative}
.and svg{display:block;width:100%;height:auto;max-height:min(78vh,760px);overflow:visible;-webkit-tap-highlight-color:transparent}
.and .pq{stroke:#fff;stroke-width:calc(var(--u) * 1.6);stroke-linejoin:round;cursor:pointer;transition:filter .18s}
.and .pq:hover,.and .pq.sobre{filter:brightness(.88) saturate(1.15)}
.and .pq.prox{cursor:default}.and .pq.prox:hover{filter:none}
.and .pq-n.prox{pointer-events:none}.and .pq-prox{font-weight:600;letter-spacing:.02em}
.and text{pointer-events:none;cursor:pointer;font-family:Inter,-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif}
.and .pq-n{pointer-events:auto;font-weight:750;letter-spacing:.04em;fill:#fff;text-anchor:middle;paint-order:stroke;stroke:rgba(11,42,87,.55);stroke-width:calc(var(--u) * 3);stroke-linejoin:round}
.and .pq-n.clar{fill:#0B2A57;stroke:rgba(255,255,255,.75)}
.and .nu-n{pointer-events:auto;font-weight:550;fill:#0B2A57;transition:fill .15s;paint-order:stroke;stroke:rgba(255,255,255,.85);stroke-width:calc(var(--u) * 2.6);stroke-linejoin:round}
.and .nu{fill:#0B3FA0;stroke:#fff;stroke-width:calc(var(--u) * 1.3);pointer-events:none}
.and .nu.cap{fill:#062B73;stroke-width:calc(var(--u) * 2)}
.and-tip{position:absolute;pointer-events:none;background:var(--paper);color:var(--ink);border:1px solid var(--line);border-radius:10px;
  padding:7px 11px;font-size:13.5px;line-height:1.3;box-shadow:0 10px 26px -12px rgba(13,27,51,.35);white-space:nowrap;display:none;z-index:5}
.and-tip span{display:block;font-size:12px;color:var(--ink-3)}
.and-vel{position:fixed;inset:0;background:var(--ground);opacity:0;pointer-events:none;z-index:100;transition:opacity .28s ease}
.and-vel.on{opacity:1}
.and .nu-n:hover{fill:#1F5FAF;text-decoration:underline}
@media (max-width:700px){.and .nu-n{display:none}.and .pq-n{font-size:calc(var(--u) * 30px)}.and .pq-n.petita{font-size:calc(var(--u) * 19px)}}
.and svg.zoom .ets,.and svg.zoom .nus{opacity:0;transition:opacity .15s}
.and svg.zoom .pq{stroke-width:0}
@view-transition{navigation:auto}
::view-transition-old(root),::view-transition-new(root){animation-duration:.32s}`;

// el comportament: ressaltar, rètol, clic → zoom cap al punt i obrir el plànol de la parròquia
// es genera en cridar-la (després d'aplicaActivacio), perquè porti l'estat real de cada parròquia
export const MAPA_JS = () => `
(function(){
'use strict';
const svg = document.getElementById('and'); if (!svg) return;
const ESTAT = ${JSON.stringify(Object.fromEntries(PARRS.map(([id, nom, e]) => [id, [nom, e, ESTAT[e]]])))};
const O = svg.dataset.o.split(',').map(Number), R = 6378137;
const tip = document.querySelector('.and-tip'), vel = document.querySelector('.and-vel'), caixa = svg.closest('.and');
const vb0 = svg.getAttribute('viewBox').split(' ').map(Number);
const quiet = matchMedia('(prefers-reduced-motion: reduce)').matches;
const precarregat = new Set();
function precarrega(id){
  if (precarregat.has(id) || !ESTAT[id][1]) return; precarregat.add(id);
  for (const [u, as] of [['/' + id + '/', 'document'], ['/' + id + '/data.json', 'fetch']]){
    const l = document.createElement('link'); l.rel = 'prefetch'; l.href = u; l.as = as; if (as === 'fetch') l.crossOrigin = 'anonymous'; document.head.appendChild(l); }
}
const punt = e => { const p = svg.createSVGPoint(); p.x = e.clientX; p.y = e.clientY; return p.matrixTransform(svg.getScreenCTM().inverse()); };
function mostraTip(e, id, poble){
  const r = caixa.getBoundingClientRect(), [nom, , txt] = ESTAT[id];
  tip.innerHTML = '<b>' + (poble ? poble + ' · ' + nom : nom) + '</b><span>' + (!ESTAT[id][1] ? 'Pròximament'
    : poble ? 'Clica per anar-hi' : txt + ' · clica per veure-la sencera') + '</span>';
  tip.style.display = 'block';
  tip.style.left = Math.min(e.clientX - r.left + 14, r.width - tip.offsetWidth - 4) + 'px'; tip.style.top = (e.clientY - r.top + 16) + 'px';
}
svg.addEventListener('pointermove', e => {
  const t = e.target.closest && e.target.closest('.nu-n'), p = t || (e.target.closest && e.target.closest('[data-pq]'));
  if (!p){ tip.style.display = 'none'; return; }
  if (e.pointerType === 'mouse') mostraTip(e, p.dataset.pq, t && t.textContent);
  precarrega(p.dataset.pq);
});
svg.addEventListener('pointerleave', () => { tip.style.display = 'none'; });
let anant = false;
const aLonLat = (x, y) => { const mx = x + O[0], my = -y + O[1];
  return [mx / R * 180 / Math.PI, (2 * Math.atan(Math.exp(my / R)) - Math.PI / 2) * 180 / Math.PI]; };
// el poble clicat: el seu nom, o el seu punt (amb uns píxels de marge, que al mòbil els punts són petits)
function poble(e){
  const t = e.target.closest && e.target.closest('.nu-n');
  if (t) return { x: +t.dataset.x, y: +t.dataset.y, pq: t.dataset.pq };
  const q = punt(e), marge = 14 * vb0[2] / svg.getBoundingClientRect().width;
  const c = [...svg.querySelectorAll('.nu')].map(c => [c, Math.hypot(c.cx.baseVal.value - q.x, c.cy.baseVal.value - q.y)]).sort((a, b) => a[1] - b[1])[0];
  return c && c[1] < marge ? { x: c[0].cx.baseVal.value, y: c[0].cy.baseVal.value, pq: c[0].dataset.pq } : null;
}
svg.addEventListener('click', e => {
  if (anant) return;
  const pb = poble(e), p = e.target.closest && e.target.closest('[data-pq]');
  const id = pb ? pb.pq : p && p.dataset.pq; if (!id) return;
  if (!ESTAT[id][1]) return;      // desactivada: no fa res
  precarrega(id);
  // un poble: el plànol de la parròquia centrat en el poble; la resta (la parròquia, el seu nom): tota la parròquia
  let desti, fi;
  if (pb){
    const [lon, lat] = aLonLat(pb.x, pb.y);
    desti = '/' + id + '/?c=' + lon.toFixed(5) + ',' + lat.toFixed(5) + '&z=16';
    fi = [pb.x - 450, pb.y - 450 * vb0[3] / vb0[2], 900, 900 * vb0[3] / vb0[2]];
  } else {
    desti = '/' + id + '/?vista=tot';
    const b = svg.querySelector('.pq[data-pq="' + id + '"]').getBBox(), k = vb0[3] / vb0[2];
    const w = Math.max(b.width, b.height / k) * 1.05;
    fi = [b.x + b.width / 2 - w / 2, b.y + b.height / 2 - w * k / 2, w, w * k];
  }
  anant = true; tip.style.display = 'none';
  if (quiet){ location.href = desti; return; }
  svg.classList.add('zoom');
  const T = pb ? 700 : 560, t0 = performance.now();
  const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  const c0 = [vb0[0] + vb0[2] / 2, vb0[1] + vb0[3] / 2], c1 = [fi[0] + fi[2] / 2, fi[1] + fi[3] / 2];
  (function pas(ara){
    const t = Math.min(1, (ara - t0) / T), k = ease(t);
    // la mida s'interpola en escala logarítmica: el zoom sembla de velocitat constant
    const w = Math.exp(Math.log(vb0[2]) * (1 - k) + Math.log(fi[2]) * k), h = w * vb0[3] / vb0[2];
    const cx = c0[0] * (1 - k) + c1[0] * k, cy = c0[1] * (1 - k) + c1[1] * k;
    svg.setAttribute('viewBox', [cx - w / 2, cy - h / 2, w, h].join(' '));
    if (t > .55) vel.classList.add('on');
    if (t < 1) requestAnimationFrame(pas); else location.href = desti;
  })(t0);
});
// en tornar enrere (bfcache), el plànol ha de ser com abans
addEventListener('pageshow', () => { anant = false; svg.classList.remove('zoom'); svg.setAttribute('viewBox', vb0.join(' ')); vel.classList.remove('on'); });
})();`;

/* ---------------------------------------------------------------- contacte */
export const CONTACTE_HTML = `
<h1>Contacte</h1>
<p class="intro">Per a dubtes sobre les dades, errors que hagis trobat, suggeriments o col·laboracions. Et respondré al correu que hi posis.</p>
<form class="ct" id="ct" novalidate>
  <div class="ct-2"><label>Nom<input name="nom" autocomplete="name" maxlength="120"></label>
  <label>Correu electrònic *<input name="correu" type="email" autocomplete="email" required maxlength="160"></label></div>
  <label>Tema<select name="tema"><option>Consulta sobre el POUP</option><option>Error a les dades</option><option>Suggeriment</option>
    <option>Col·laboració</option><option>Altres</option></select></label>
  <label>Missatge *<textarea name="missatge" rows="8" required maxlength="6000"></textarea></label>
  <label class="ct-p" aria-hidden="true">Web<input name="web" tabindex="-1" autocomplete="off"></label>
  <p class="ct-nota">Urbacad és una web particular: no és una consulta oficial ni substitueix el Comú. Les dades que hi posis només
    s'utilitzen per respondre't i no es desen a la web.</p>
  <button type="submit">Envia el missatge</button>
  <p class="ct-estat" id="ct-estat" role="status"></p>
</form>`;
export const CONTACTE_CSS = `
.ct{display:grid;gap:16px;margin-top:22px;max-width:680px}
.ct-2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media (max-width:620px){.ct-2{grid-template-columns:1fr}}
.ct label{display:grid;gap:6px;font-size:14px;font-weight:600;color:var(--ink-2)}
.ct input,.ct select,.ct textarea{font:16px/1.45 inherit;font-family:inherit;color:var(--ink);background:var(--paper);border:1px solid var(--line);
  border-radius:10px;padding:10px 12px;width:100%}
.ct textarea{resize:vertical;min-height:160px}
.ct input:focus,.ct select:focus,.ct textarea:focus{outline:2px solid var(--blau);outline-offset:1px;border-color:transparent}
.ct-p{position:absolute;left:-9999px;width:1px;height:1px;overflow:hidden}
.ct-nota{font-size:13px;color:var(--ink-3);max-width:70ch}
.ct button{justify-self:start;font:600 15px/1 inherit;font-family:inherit;color:#fff;background:var(--blau-f);border:0;border-radius:10px;padding:13px 20px;cursor:pointer}
.ct button:disabled{opacity:.6;cursor:wait}
.ct-estat{font-size:15px;min-height:1.4em}.ct-estat.ok{color:#1F7A4D;font-weight:600}.ct-estat.err{color:#B3261E}`;
export const CONTACTE_JS = `
(function(){
const f = document.getElementById('ct'), est = document.getElementById('ct-estat'), t = Date.now();
f.addEventListener('submit', async e => {
  e.preventDefault();
  const d = Object.fromEntries(new FormData(f)); d.t = t; d.des = document.referrer;
  if (!/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(d.correu || '')){ est.className = 'ct-estat err'; est.textContent = 'Cal una adreça de correu vàlida per poder-te respondre.'; f.correu.focus(); return; }
  if ((d.missatge || '').trim().length < 10){ est.className = 'ct-estat err'; est.textContent = 'Feu una explicació més àmplia, si us plau.'; f.missatge.focus(); return; }
  const b = f.querySelector('button'); b.disabled = true; est.className = 'ct-estat'; est.textContent = 'Enviant…';
  try {
    const r = await fetch('/api/contacte', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(d) });
    const j = await r.json().catch(() => ({}));
    if (!r.ok || !j.ok) throw new Error(j.error || 'No s\\'ha pogut enviar el missatge.');
    f.reset(); est.className = 'ct-estat ok'; est.textContent = 'Missatge enviat. Gràcies! Et respondré tan aviat com pugui.';
  } catch (err){ est.className = 'ct-estat err'; est.textContent = err.message; }
  b.disabled = false;
});
})();`;
