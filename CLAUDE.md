# Urbacad (urbacad.ad)

El pla urbanístic (POUP) i el cadastre de les parròquies d'Andorra, en llenguatge planer. Respon sempre en català.

- **La norma** (articles, claus, fitxes de totes les parròquies i normes generals) és a `norma/`. Per
  carregar una norma nova, aplicar una modificació o corregir-la, segueix **`norma/INSTRUCCIONS.md`**
  pas a pas. **Què es guarda de cada document del BOPA** (norma, llistats, estudis, justificació) i com: secció 1 bis
  i procediments F (catàleg), G (convenis) i H (estudi ambiental) de les mateixes instruccions.
- **Encamp:** la normativa i els textos de la web són JSON a `norma/encamp/taules/` i `norma/encamp/web/` (abans eren al full
  de càlcul de Google, que ja no es fa servir). S'editen des de `/admin/encamp/editor-taules` o amb els scripts de
  `scripts/encamp/` (`taules.py` per llegir i desar amb el format bo); `scripts/encamp/norma.py` en genera les vistes comunes.
- **La web** es construeix amb `npm run build:cf` (genera `dist/`) i la publica Cloudflare Workers Builds
  quan es fa merge a `main`. El worker és a `src/worker.mjs` i la configuració a `wrangler.jsonc`.
- **La documentació tècnica** és al `README.md` de l'arrel: Encamp (full de càlcul), Canillo, Ordino,
  plànols, administració.
- **L'administració** (`/admin/`) és protegida amb Cloudflare Access (2FA). Les eines desen al repositori a
  través del worker. El token de GitHub és un secret del worker; no es demana ni s'escriu mai al xat.
- **Què es publica:** `data/activacio.json` diu si es publica el POUP i el cadastre de cada parròquia. Es canvia des de
  `/admin/parroquies`; el que s'apaga no es genera (404 amb noindex, fora de menús i sitemaps).
- **Fitxers grans:** no s'hi afegeixen PDF originals ni imatges a mida completa (vegeu
  `norma/INSTRUCCIONS.md`, principi 4).
- **Última actualització:** cada cop que es carrega un BOPA nou d'una parròquia, s'actualitza `norma/ultim-bopa.json`
  (data i número del BOPA): és la línia «Última actualització: DD-MM-AAAA (BOPA núm. N)» de totes les pàgines de la
  parròquia. Vegeu `norma/INSTRUCCIONS.md`, secció 5 bis.
- **Dades personals:** no es copien noms de propietaris ni de persones que surtin als documents, com els
  noms dels convenis.
