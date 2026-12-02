// urbacad.ad: la web és estàtica (dist/, servida com a «assets»). Aquest worker només atén
// /admin/api/*, el petit servei amb què les eines d'administració desen al repositori sense que
// calgui tenir un token de GitHub al navegador.
//
// Seguretat, en dues capes:
//  1. Cloudflare Access protegeix tot /admin/* (inici de sessió + 2FA): sense passar-hi, la petició
//     no arriba aquí.
//  2. Aquí es torna a comprovar el testimoni d'Access (capçalera Cf-Access-Jwt-Assertion): signatura
//     RS256 amb les claus públiques de l'equip, emissor, audiència (l'aplicació d'Access) i caducitat.
//     A més, les escriptures han de venir de la mateixa web (Origin) i només es poden tocar els
//     fitxers de la llista FITXERS.
//
// El token de GitHub és un secret del worker (GITHUB_TOKEN), que no surt mai cap al navegador.
// Configuració: wrangler.jsonc (vars ACCESS_TEAM, ACCESS_AUD, REPO, BRANCA) i el secret.

const FITXERS = new Set([
  'data/recintes.csv',            // Encamp: assignació de recintes a unitats (/admin/encamp/recintes)
  'data/canillo/revisio.json',    // Canillo: revisió dels perímetres (/admin/canillo/recintes)
  'data/canillo/encaix.json',     // Canillo: encaix sobre l'ortofoto (/admin/canillo/encaix)
  'data/canillo/perimetres-manuals.json', // Canillo: perímetres dibuixats a mà (/admin/canillo/editor)
  'data/ordino/perimetres-manuals.json',  // Ordino: perímetres dibuixats a mà (/admin/ordino/editor)
  'data/ordino/revisio.json',     // Ordino: revisió dels perímetres (/admin/ordino/recintes)
  'data/ordino/encaix.json',      // Ordino: encaix sobre l'ortofoto (/admin/ordino/encaix)
]);

const json = (cos, estat = 200) => new Response(JSON.stringify(cos), {
  status: estat, headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' } });

const b64url = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/') + '==='.slice((s.length + 3) % 4)), c => c.charCodeAt(0));
const deB64 = s => new TextDecoder().decode(Uint8Array.from(atob(s.replace(/\s/g, '')), c => c.charCodeAt(0)));
const aB64 = s => { const b = new TextEncoder().encode(s); let t = ''; for (let i = 0; i < b.length; i += 0x8000) t += String.fromCharCode(...b.subarray(i, i + 0x8000)); return btoa(t); };

let claus = null, clausFins = 0;
async function clauPublica(env, kid) {
  if (!claus || Date.now() > clausFins || !claus.find(k => k.kid === kid)) {
    const r = await fetch(`https://${env.ACCESS_TEAM}/cdn-cgi/access/certs`);
    if (!r.ok) throw new Error('no s\'han pogut llegir les claus d\'Access');
    claus = (await r.json()).keys; clausFins = Date.now() + 3600e3;
  }
  const k = claus.find(x => x.kid === kid);
  return k && crypto.subtle.importKey('jwk', k, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
}

// torna el correu de qui ha entrat, o null si el testimoni no és bo
async function usuari(req, env) {
  const jwt = req.headers.get('Cf-Access-Jwt-Assertion');
  if (!jwt || !env.ACCESS_TEAM || !env.ACCESS_AUD) return null;
  const [h, p, s] = jwt.split('.');
  if (!h || !p || !s) return null;
  try {
    const cap = JSON.parse(new TextDecoder().decode(b64url(h)));
    if (cap.alg !== 'RS256') return null;
    const clau = await clauPublica(env, cap.kid);
    if (!clau || !await crypto.subtle.verify('RSASSA-PKCS1-v1_5', clau, b64url(s), new TextEncoder().encode(h + '.' + p))) return null;
    const c = JSON.parse(new TextDecoder().decode(b64url(p)));
    const ara = Date.now() / 1000;
    const aud = Array.isArray(c.aud) ? c.aud : [c.aud];
    if (c.iss !== `https://${env.ACCESS_TEAM}` || !aud.includes(env.ACCESS_AUD) || !(c.exp > ara) || (c.nbf && c.nbf > ara + 60)) return null;
    return c.email || null;
  } catch { return null; }
}

async function github(env, cami, opcions = {}) {
  return fetch(`https://api.github.com/repos/${env.REPO}/contents/${cami}`, {
    ...opcions,
    headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: 'application/vnd.github+json',
      'User-Agent': 'urbacad-admin', 'X-GitHub-Api-Version': '2022-11-28', ...(opcions.headers || {}) },
  });
}

async function api(req, env) {
  // el secret es va crear amb el nom «GTIHUB_TOKEN» (lletres canviades): s'accepten tots dos
  env = { ...env, GITHUB_TOKEN: env.GITHUB_TOKEN || env.GTIHUB_TOKEN };
  const url = new URL(req.url);
  if (url.pathname !== '/admin/api/fitxer') return json({ error: 'no existeix' }, 404);
  const qui = await usuari(req, env);
  if (!qui) return json({ error: 'cal iniciar sessió a /admin/ (Cloudflare Access)' }, 401);
  if (!env.GITHUB_TOKEN) return json({ error: 'falta el secret GITHUB_TOKEN al worker de Cloudflare' }, 503);
  const branca = env.BRANCA || 'main';

  if (req.method === 'GET') {
    const cami = url.searchParams.get('cami');
    if (!FITXERS.has(cami)) return json({ error: 'fitxer no permès' }, 403);
    const r = await github(env, `${cami}?ref=${encodeURIComponent(branca)}`, { cache: 'no-store' });
    if (r.status === 404) return json({ contingut: null, sha: null });
    if (!r.ok) return json({ error: `GitHub ha respost ${r.status}` }, 502);
    const j = await r.json();
    let contingut = j.content ? deB64(j.content) : null;
    if (contingut === null && j.download_url) contingut = await (await fetch(j.download_url, { headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}` } })).text();
    return json({ contingut, sha: j.sha });
  }

  if (req.method === 'PUT') {
    // només des de la mateixa web: una altra pàgina no pot fer desar res amb la sessió de l'administrador
    if (req.headers.get('Origin') !== url.origin) return json({ error: 'origen no permès' }, 403);
    let cos;
    try { cos = await req.json(); } catch { return json({ error: 'cos no vàlid' }, 400); }
    const { cami, contingut, sha, missatge } = cos || {};
    if (!FITXERS.has(cami)) return json({ error: 'fitxer no permès' }, 403);
    if (typeof contingut !== 'string' || contingut.length > 5e6) return json({ error: 'contingut no vàlid' }, 400);
    const r = await github(env, cami, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({
      message: `${String(missatge || 'Desat des de l\'administració').slice(0, 200)}\n\nDesat des de urbacad.ad/admin`,
      content: aB64(contingut), sha: sha || undefined, branch: branca }) });
    if (r.status === 409 || r.status === 422) return json({ error: 'el fitxer ha canviat al repositori mentrestant: torna a carregar la pàgina' }, 409);
    if (!r.ok) return json({ error: `GitHub ha respost ${r.status}` }, 502);
    const j = await r.json();
    return json({ ok: true, sha: j.content && j.content.sha });
  }
  return json({ error: 'mètode no permès' }, 405);
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (url.pathname.startsWith('/admin/api/')) return api(req, env);
    return env.ASSETS.fetch(req);
  },
};
