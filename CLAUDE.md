# Urbacad (urbacad.ad)

El pla urbanístic (POUP) i el cadastre de les parròquies d'Andorra, en llenguatge planer. Respon sempre en català.

- **La norma** (articles, claus, fitxes de totes les parròquies i normes generals) és a `norma/`. Per
  carregar una norma nova, aplicar una modificació o corregir-la, segueix **`norma/INSTRUCCIONS.md`**
  pas a pas.
- **La web** es construeix amb `npm run build:cf` (genera `dist/`) i la publica Cloudflare Workers Builds
  quan es fa merge a `main`. El worker és a `src/worker.mjs` i la configuració a `wrangler.jsonc`.
- **La documentació tècnica** és al `README.md` de l'arrel: Encamp (full de càlcul), Canillo, Ordino,
  plànols, administració.
- **L'administració** (`/admin/`) és protegida amb Cloudflare Access (2FA). Les eines desen al repositori a
  través del worker. El token de GitHub és un secret del worker; no es demana ni s'escriu mai al xat.
- **Fitxers grans:** no s'hi afegeixen PDF originals ni imatges a mida completa (vegeu
  `norma/INSTRUCCIONS.md`, principi 4).
- **Dades personals:** no es copien noms de propietaris ni de persones que surtin als documents, com els
  noms dels convenis.
