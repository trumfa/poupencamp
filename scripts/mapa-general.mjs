// El plànol general de la portada d'urbacad.ad: totes les unitats d'actuació de les parròquies que tenen el
// POUP carregat, pintades per classificació, sobre l'ortofoto. És una vista de conjunt: en clicar una unitat
// es va a la seva fitxa, i el detall (cadastre, capes) és al plànol de cada parròquia.
//
// generaMapaGeneral() llegeix el data.json ja generat de cada parròquia (perímetres en deltes de Web
// Mercator, vegeu geo.mjs), els simplifica a 3 m i els desa en un sol fitxer (uns 200 KB): dist/mapa-general.json.
// MAPA_GENERAL_HTML i MAPA_GENERAL_JS són el tros de pàgina i el codi del visor (canvas, sense llibreries).
import { readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { simplifica, deltes } from './geo.mjs';

const O = [180000, 5245000];
export const COLORS_CLS = { SUC: '#1F5C4A', SUCc: '#1F5C4A', SUNC: '#B45400', SUBLE: '#2E6E86', SUBLEc: '#5A4E8C', SNU: '#78837D', SNUBLE: '#78837D' };
export const NOMS_CLS = { SUC: 'Sòl urbà consolidat', SUNC: 'Sòl urbà no consolidat', SUBLE: 'Sòl urbanitzable', SNUBLE: 'Sòl no urbanitzable' };

export async function generaMapaGeneral(DIST, parroquies) {
  const out = { o: O, pq: [], ua: [] };
  for (const [id, nom] of parroquies) {
    const d = JSON.parse(await readFile(join(DIST, id, 'data.json'), 'utf8'));
    const pool = d.pool || [];
    const val = v => typeof v === 'number' && pool.length ? pool[v] : v;
    const info = Object.fromEntries(d.ua.map(u => [u.id, u]));
    const pi = out.pq.push({ id, nom }) - 1;
    for (const [uid, anells] of Object.entries(d.mapa.ua || {})) {
      const u = info[uid]; if (!u) continue;
      const cls = val(u.parts[0].cls) || '';
      const an = [];
      for (const dl of anells) {
        const p = []; let x = 0, y = 0;
        for (let i = 0; i < dl.length; i += 2) {
          if (i === 0) { x = d.mapa.o[0] + dl[0]; y = d.mapa.o[1] + dl[1]; } else { x += dl[i]; y += dl[i + 1]; }
          p.push([x, y]);
        }
        const s = deltes(simplifica(p, 3), O);
        if (s.length >= 6) an.push(s);
      }
      if (an.length) out.ua.push([pi, uid, String(val(u.n)), cls, an]);
    }
  }
  const cos = JSON.stringify(out);
  await writeFile(join(DIST, 'mapa-general.json'), cos);
  return { unitats: out.ua.length, kb: Math.round(cos.length / 1024) };
}

export const MAPA_GENERAL_CSS = `
.mg{position:relative;margin-top:12px;border:1px solid var(--line);border-radius:14px;overflow:hidden;background:#1d2430}
.mg canvas{display:block;width:100%;height:min(70vh,560px);touch-action:none;cursor:grab}
.mg .bt{position:absolute;right:10px;top:10px;display:flex;flex-direction:column;gap:6px}
.mg .bt button{width:36px;height:36px;border-radius:10px;border:1px solid rgba(0,0,0,.15);background:#fff;color:#0D1B33;font:600 18px/1 Inter,sans-serif;cursor:pointer}
.mg .bt button.tot{font-size:11px}
.mg .tip{position:absolute;pointer-events:none;background:#fff;color:#0D1B33;border-radius:8px;padding:5px 9px;font-size:13px;
  box-shadow:0 4px 14px rgba(0,0,0,.25);white-space:nowrap;display:none}
.mg .credit{position:absolute;left:10px;bottom:6px;font-size:10.5px;color:#fff;text-shadow:0 1px 2px rgba(0,0,0,.8)}
.llegenda{display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:8px;font-size:13px;color:var(--ink-2)}
.llegenda i{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:6px;vertical-align:-1px}`;

export const MAPA_GENERAL_HTML = (n) => `
<h2>Plànol de totes les unitats</h2>
<p class="intro" style="font-size:15px">Les ${n} unitats d'actuació de les parròquies amb el POUP carregat. Arrossega i acosta't; clica una unitat per obrir-ne la fitxa.</p>
<div class="mg"><canvas id="mg" aria-label="Plànol general de les unitats d'actuació"></canvas>
  <div class="bt"><button type="button" id="mg-mes" aria-label="Acostar">+</button><button type="button" id="mg-menys" aria-label="Allunyar">−</button><button type="button" class="tot" id="mg-tot">TOT</button></div>
  <div class="tip" id="mg-tip"></div><p class="credit" id="mg-credit">Ortofoto 2025: Govern d'Andorra (IDE)</p></div>
<p class="llegenda">${Object.entries(NOMS_CLS).map(([k, t]) => `<span><i style="background:${COLORS_CLS[k]}"></i>${t}</span>`).join('')}</p>`;

export const MAPA_GENERAL_JS = `
(function(){
'use strict';
const cv = document.getElementById('mg'); if (!cv) return;
const ctx = cv.getContext('2d'), tip = document.getElementById('mg-tip'), credit = document.getElementById('mg-credit');
const R = 6378137, PI = Math.PI, COL = ${JSON.stringify(COLORS_CLS)};
let D = null, UA = [], esc = 0.05, vx = 0, vy = 0, W = 0, H = 0, sobre = null, pend = false, reserva = 0, govern = 0;
const rajoles = new Map();
function wms(z, x, y){ const m = 2 * PI * R / 2 ** z, x0 = x * m - PI * R, y1 = PI * R - y * m;
  return 'https://sig.govern.ad/server/services/IDE/ortofotos/MapServer/WMSServer?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=8&STYLES=&CRS=EPSG:3857&FORMAT=image/jpeg&WIDTH=256&HEIGHT=256&BBOX=' + [x0, y1 - m, x0 + m, y1].map(v => v.toFixed(2)).join(','); }
function rajola(z, x, y){
  const k = z + '/' + x + '/' + y; if (rajoles.has(k)) return rajoles.get(k);
  const im = new Image(); im.crossOrigin = 'anonymous';
  im.onload = () => { if (im.src.includes('arcgis')) reserva++; else govern++; pinta(); };
  im.onerror = () => { if (z <= 18 && !im.src.includes('arcgis')) im.src = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/' + z + '/' + y + '/' + x; };
  im.src = wms(z, x, y); rajoles.set(k, im);
  if (rajoles.size > 400) for (const v of [...rajoles.keys()].slice(0, 120)) rajoles.delete(v);
  return im;
}
const P = (x, y) => [(x - vx) * esc + W / 2, H / 2 - (y - vy) * esc];
const Q = (px, py) => [(px - W / 2) / esc + vx, vy - (py - H / 2) / esc];
function pinta(){ if (!pend){ pend = true; requestAnimationFrame(() => { pend = false; dibuixa(); }); } }
function dibuixa(){
  const r = cv.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 2);
  if (cv.width !== Math.round(r.width * dpr) || cv.height !== Math.round(r.height * dpr)){ cv.width = Math.round(r.width * dpr); cv.height = Math.round(r.height * dpr); }
  W = r.width; H = r.height; ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.fillStyle = '#1d2430'; ctx.fillRect(0, 0, W, H);
  if (!D) return;
  const z = Math.max(8, Math.min(19, Math.round(Math.log2(esc * 2 * PI * R / 256)))), mida = 2 * PI * R / 2 ** z;
  const X0 = vx - W / 2 / esc, X1 = vx + W / 2 / esc, Y0 = vy - H / 2 / esc, Y1 = vy + H / 2 / esc;
  const n = Math.ceil((X1 - X0) / mida) * Math.ceil((Y1 - Y0) / mida);
  if (n < 160) for (let tx = Math.floor((X0 + PI * R) / mida); tx <= Math.floor((X1 + PI * R) / mida); tx++)
    for (let ty = Math.floor((PI * R - Y1) / mida); ty <= Math.floor((PI * R - Y0) / mida); ty++){
      const im = rajola(z, tx, ty); if (!im.complete || !im.naturalWidth) continue;
      const [px, py] = P(tx * mida - PI * R, PI * R - ty * mida); ctx.drawImage(im, px, py, mida * esc + 1, mida * esc + 1);
    }
  ctx.fillStyle = 'rgba(10,16,26,.25)'; ctx.fillRect(0, 0, W, H);
  for (const u of UA){
    if (u.b[2] < X0 || u.b[0] > X1 || u.b[3] < Y0 || u.b[1] > Y1) continue;
    const c = COL[u.cls] || '#78837D';
    ctx.beginPath();
    for (const a of u.a){ a.forEach(([x, y], i) => { const [px, py] = P(x, y); i ? ctx.lineTo(px, py) : ctx.moveTo(px, py); }); ctx.closePath(); }
    ctx.fillStyle = c + (u === sobre ? 'dd' : '88'); ctx.fill('evenodd');
    ctx.lineWidth = u === sobre ? 2.5 : 1.2; ctx.strokeStyle = u === sobre ? '#fff' : c; ctx.stroke();
  }
  // el nom de cada parròquia, al centre de les seves unitats (quan es veu de lluny)
  if (esc < 0.12){ ctx.font = '600 15px Inter,sans-serif'; ctx.textAlign = 'center';
    for (const p of D.pq){ if (!p.c) continue; const [px, py] = P(...p.c);
      ctx.lineWidth = 4; ctx.strokeStyle = 'rgba(0,0,0,.7)'; ctx.strokeText(p.nom, px, py); ctx.fillStyle = '#fff'; ctx.fillText(p.nom, px, py); } }
  credit.textContent = reserva && !govern ? 'Imatges: Esri, Maxar, Earthstar Geographics' : "Ortofoto 2025: Govern d'Andorra (IDE)" + (reserva ? ' · algunes zones: Esri' : '');
}
function tot(){
  let x0 = 1e12, y0 = 1e12, x1 = -1e12, y1 = -1e12;
  for (const u of UA){ x0 = Math.min(x0, u.b[0]); y0 = Math.min(y0, u.b[1]); x1 = Math.max(x1, u.b[2]); y1 = Math.max(y1, u.b[3]); }
  const r = cv.getBoundingClientRect(); vx = (x0 + x1) / 2; vy = (y0 + y1) / 2;
  esc = Math.min(r.width / (x1 - x0), r.height / (y1 - y0)) * 0.92; pinta();
}
function dins(a, x, y){ let c = false; for (let i = 0, j = a.length - 1; i < a.length; j = i++){ const [xi, yi] = a[i], [xj, yj] = a[j];
  if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c; } return c; }
function troba(px, py){ const [x, y] = Q(px, py);
  for (let k = UA.length - 1; k >= 0; k--){ const u = UA[k]; if (x < u.b[0] || x > u.b[2] || y < u.b[1] || y > u.b[3]) continue;
    let c = false; for (const a of u.a) if (dins(a, x, y)) c = !c; if (c) return u; }
  return null; }
const punts = new Map(); let d0 = 0, e0 = 0, mogut = 0;
cv.addEventListener('pointerdown', e => { cv.setPointerCapture(e.pointerId); punts.set(e.pointerId, [e.clientX, e.clientY]); mogut = 0;
  if (punts.size === 2){ const [a, b] = [...punts.values()]; d0 = Math.hypot(a[0] - b[0], a[1] - b[1]); e0 = esc; } });
cv.addEventListener('pointermove', e => {
  const r = cv.getBoundingClientRect(), px = e.clientX - r.left, py = e.clientY - r.top;
  if (punts.has(e.pointerId)){
    const [qx, qy] = punts.get(e.pointerId); punts.set(e.pointerId, [e.clientX, e.clientY]);
    if (punts.size === 2){ const [a, b] = [...punts.values()]; esc = Math.max(0.01, Math.min(8, e0 * Math.hypot(a[0] - b[0], a[1] - b[1]) / d0)); pinta(); return; }
    mogut += Math.abs(e.clientX - qx) + Math.abs(e.clientY - qy);
    vx -= (e.clientX - qx) / esc; vy += (e.clientY - qy) / esc; tip.style.display = 'none'; pinta(); return;
  }
  if (e.pointerType !== 'mouse') return;
  const u = troba(px, py);
  if (u !== sobre){ sobre = u; pinta(); }
  cv.style.cursor = u ? 'pointer' : 'grab';
  if (u){ tip.textContent = u.n + ' · ' + D.pq[u.p].nom; tip.style.display = 'block'; tip.style.left = Math.min(px + 14, W - tip.offsetWidth - 6) + 'px'; tip.style.top = (py + 14) + 'px'; }
  else tip.style.display = 'none';
});
cv.addEventListener('pointerup', e => {
  const r = cv.getBoundingClientRect(), px = e.clientX - r.left, py = e.clientY - r.top;
  punts.delete(e.pointerId);
  if (mogut < 6){ const u = troba(px, py);
    if (u){ if (e.pointerType !== 'mouse' && sobre !== u){ sobre = u; tip.textContent = u.n + ' · ' + D.pq[u.p].nom + ' (toca de nou per obrir-la)';
        tip.style.display = 'block'; tip.style.left = Math.min(px + 10, W - 220) + 'px'; tip.style.top = (py + 10) + 'px'; pinta(); return; }
      location.href = '/' + D.pq[u.p].id + '/ua/' + encodeURIComponent(u.id); } }
});
cv.addEventListener('pointercancel', e => punts.delete(e.pointerId));
cv.addEventListener('pointerleave', () => { if (sobre){ sobre = null; tip.style.display = 'none'; pinta(); } });
cv.addEventListener('wheel', e => { e.preventDefault(); const r = cv.getBoundingClientRect(), px = e.clientX - r.left, py = e.clientY - r.top;
  const [x, y] = Q(px, py); esc = Math.max(0.01, Math.min(8, esc * (e.deltaY < 0 ? 1.3 : 1 / 1.3)));
  vx = x - (px - W / 2) / esc; vy = y + (py - H / 2) / esc; pinta(); }, { passive: false });
document.getElementById('mg-mes').addEventListener('click', () => { esc = Math.min(8, esc * 1.5); pinta(); });
document.getElementById('mg-menys').addEventListener('click', () => { esc = Math.max(0.01, esc / 1.5); pinta(); });
document.getElementById('mg-tot').addEventListener('click', tot);
addEventListener('resize', pinta);
fetch('/mapa-general.json').then(r => r.json()).then(j => {
  D = j; const sum = D.pq.map(() => [0, 0, 0]);
  UA = D.ua.map(([p, id, n, cls, an]) => {
    const a = an.map(dl => { const q = []; let x = 0, y = 0; for (let i = 0; i < dl.length; i += 2){ if (i === 0){ x = D.o[0] + dl[0]; y = D.o[1] + dl[1]; } else { x += dl[i]; y += dl[i + 1]; } q.push([x, y]); } return q; });
    let x0 = 1e12, y0 = 1e12, x1 = -1e12, y1 = -1e12;
    for (const q of a) for (const [x, y] of q){ x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
    sum[p][0] += (x0 + x1) / 2; sum[p][1] += (y0 + y1) / 2; sum[p][2]++;
    return { p, id, n, cls, a, b: [x0, y0, x1, y1] };
  });
  D.pq.forEach((q, i) => { if (sum[i][2]) q.c = [sum[i][0] / sum[i][2], sum[i][1] / sum[i][2]]; });
  tot();
}).catch(() => {});
pinta();
})();`;
