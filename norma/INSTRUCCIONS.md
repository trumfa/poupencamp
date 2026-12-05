# La norma: com es manté

Aquest és el procediment que s'ha de seguir **cada vegada** que arriba una norma nova, una modificació o una
correcció. No hi ha cap gestor web: la norma viu en aquesta carpeta, en fitxers de dades, i qui la manté
(Claude, a petició del propietari del projecte) segueix aquestes instruccions.

## 1. Principis

1. **Les dades són la font; els textos llegibles es generen.**
   - Font, que és el que s'edita: `document.json`, `articles.json`, `claus.json` i `fitxes.json` de cada
     parròquia.
   - Vistes, que no s'editen mai a mà: `README.md`, `normes/*.md`, `claus.md`, `fitxes/*.md` i `../index.json`.
     Les fa `scripts/norma/genera.py`.
2. **Tota la norma està consolidada.** Cada article té el text vigent. Quan una modificació el canvia, el text
   anterior es guarda a `historial` dins l'article mateix i a `historial.md`. Un article derogat no s'esborra:
   es marca com a derogat.
3. **Cada dada diu d'on surt.**
   - Cada document d'origen té una entrada a `document.json`, amb el BOPA, la data, l'enllaç i l'empremta
     (sha256) del PDF.
   - Cada paràmetre d'una clau cita el seu article.
4. **Els fitxers grans no entren al repositori.**
   - Els PDF originals es queden al BOPA o al Drive; aquí només se'n guarda l'enllaç i l'empremta.
   - Al repositori sí que hi van:
     - un extracte del PDF de les normes (pocs MB), que serveix per retallar les figures;
     - les figures en WebP comprimit;
     - els perímetres dels plànols en GeoJSON.
5. **El text és literal.** Les normes es copien tal com són a l'original, amb els errors que tinguin (per
   exemple, l'article 5 d'Ordino comença per l'apartat 2). Només es corregeixen els errors d'extracció: títols
   enganxats al text, paraules partides, capçaleres de pàgina que s'hi han colat. La versió planera va a
   part (`pl` a les claus) i no substitueix mai el text.
6. **Git és l'historial.** Cada canvi de norma va en un commit propi amb el missatge
   `Norma <parròquia>: <què>` (per exemple, `Norma Canillo: modificació 6, BOPA núm. 12/2027`).

## 2. Estructura

```
norma/
  INSTRUCCIONS.md         aquest fitxer
  index.json              (generat) tots els articles, claus i fitxes: per al cercador i el MCP
  <parròquia>/            canillo, encamp, ordino, massana, andorra-la-vella, escaldes, sant-julia
    document.json         el pla: nom, versió vigent, fonts (documents d'origen), on són les dades
    articles.json         les normes urbanístiques, article per article
    claus.json            les claus de zona: paràmetres amb el text de la norma, el planer i l'article
    fitxes.json           les fitxes de les unitats d'actuació
    figures.json          (generat amb --figures) les figures retallades de les normes i el seu article
    historial.md          què ha canviat i quan (s'escriu a mà, una entrada per modificació)
    README.md             (generat) l'índex de la parròquia
    normes/NN-*.md        (generat) un fitxer per títol de les normes
    claus.md              (generat) totes les claus amb els paràmetres
    fitxes/<ID>.md        (generat) una fitxa per unitat
    figures/*.webp        (generat) figures de les normes
  andorra/                normes generals: LGOTU, Reglament de construcció, Reglament urbanístic…
    <llei>/               la mateixa estructura (document.json + articles.json), sense claus ni fitxes
```

Els **plànols** no són aquí:
- La geometria de les unitats és a `data/<parròquia>/`:
  - `recintes.geojson`;
  - `perimetres-manuals.json` (el que s'ha redibuixat a mà a l'editor);
  - `georef.json` i `encaix.json`.
- Les imatges dels plànols i els PDF de cada fitxa són a `static/<parròquia>/`.
- `document.json` → `dades.planols` diu on és cada cosa.

## 3. Format de les dades

### document.json
```json
{
  "parroquia": "Canillo", "nom": "Pla d'Ordenació i Urbanisme Parroquial de Canillo (POUPC)", "pla": "POUPC",
  "versio": "Modificació 5 (text refós), BOPA núm. 33 de l'1 d'abril del 2026", "vigent_des_de": "2026-04-01",
  "normes_pdf": "static/canillo/normes.pdf", "desfasament_pagines": 5,
  "fonts": [ { "id": "M05", "titol": "…", "tipus": "text refós | normes | fitxes | modificació | correcció d'errades",
               "bopa": { "num": "33", "data": "2026-04-01" }, "url": "…",
               "extracte_local": { "fitxer": "static/…", "sha256": "…" } } ],
  "dades": { … on és cada cosa … }, "guions": { … quin guió fa cada fitxer … }
}
```
- `desfasament_pagines`: pàgina del BOPA = pàgina de l'extracte + desfasament.
- `fonts[].id` és curt i estable: `M05`, `POUP2025-I`, `M01`… L'historial dels articles el cita.

### articles.json (llista)
```json
{ "n": 31, "titol": "Volum", "titol_doc": "TÍTOL II …", "capitol": "CAPÍTOL IV …", "seccio": "",
  "pagina": 24, "apartats": [ { "n": "1.", "t": "…" }, { "n": "a)", "t": "…" } ], "text": "…",
  "historial": [ { "per": "M06", "data": "2027-03-01", "tipus": "modificat", "abans": [ …apartats d'abans… ] } ],
  "derogat": { "per": "M07", "data": "…" } }
```
- `historial` i `derogat` només hi són si cal.
- `tipus` pot ser `afegit`, `modificat` o `derogat`.
- `text` és el text sencer (els apartats ajuntats), per a les cerques.

### claus.json
```json
{ "_nota": "…", "claus": { "5.1": { "n": "Residencial intensitat 1", "t": "zona", "a": "Article 140",
  "f": "frase planera que la defineix",
  "valors": [ { "p": "Alçada màxima", "a": "Article 143", "no": "text de la norma", "pl": "en planer" } ] } } }
```
- `p` és el nom del paràmetre. Han de ser els mateixos noms a totes les parròquies, per poder-les comparar
  (vegeu la secció 7).

### fitxes.json (llista)
- Cada parròquia té el format que surt del seu PDF.
- Els camps comuns obligatoris són:
  - `id`: estable, s'usa a l'adreça web `/ua/<id>`;
  - `nom`;
  - `cls`: SUC, SUNC, SUBLE, PA…
- Si una modificació canvia una fitxa:
  - la fitxa nova substitueix l'antiga a la llista;
  - l'antiga es guarda a `historial` dins la nova, amb `per` i `data`.

## 4. Procediments

### A. Una parròquia nova (un POUP sencer)
1. **Rebre els documents.** El propietari els deixa al Drive (una carpeta per parròquia) o en passa l'enllaç
   del BOPA. Els llegeixo amb el connector del Drive o els descarrego. Els originals no s'afegeixen al
   repositori.
2. **Comprovar si es poden llegir.** Si el PDF té capa de text, s'extreu directament. Si és una imatge
   escanejada:
   - primer es busca una versió llegible (BOPA en HTML, una altra edició, el Comú);
   - si no n'hi ha, es fa reconeixement de text (OCR) i es revisa article per article contra la imatge.
3. **Crear `norma/<pq>/document.json`** amb les fonts.
4. **Articles.** Es copia i s'adapta `scripts/canillo/normes.py` o `scripts/ordino/normes.py` com a
   `scripts/<pq>/normes.py`.
   - Comprovacions:
     - que els títols coincideixen amb l'índex del PDF;
     - que no hi ha capçaleres ni peus de pàgina dins el text;
     - que la numeració no té salts.
5. **Claus.** A partir dels articles de zona, a `claus.json`:
   - cada paràmetre amb el text literal (`no`), la versió planera (`pl`) i l'article (`a`);
   - noms de paràmetre del vocabulari comú (secció 7).
6. **Fitxes.** `scripts/<pq>/fitxes.py` → `fitxes.json`.
7. **Extracte de les normes.** Les pàgines de les normes, en un PDF petit a `static/<pq>/normes.pdf`, i el
   seu desfasament de pàgines a `document.json`.
8. **Generar i validar** (secció 5).
9. **Plànols.**
   - Es georeferencien els fulls i es dibuixen els perímetres de les unitats, com a Canillo i Ordino:
     `data/<pq>/`.
   - Es revisen a `/admin/<pq>/recintes`; els que surtin malament es redibuixen a `/admin/<pq>/editor`.
10. **Web.** Es crea `scripts/<pq>/build.mjs` a partir del d'Ordino i s'afegeix la parròquia a:
    - `scripts/cloudflare.mjs`;
    - `PARRS` de `scripts/portada.mjs`, amb l'estat `poup`.
11. **Historial.** Primera entrada a `historial.md`: «Càrrega inicial: <versió>».

### B. Una modificació publicada al BOPA
1. Afegir la font a `document.json` → `fonts` (id `M0x`, BOPA, data, enllaç).
2. Llegir la modificació i fer la llista del que canvia: articles, fitxes, claus, plànols.
3. **Per a cada article que canvia:**
   - es posa el text d'abans a `historial` (`tipus: "modificat"`, `abans`: els apartats d'abans);
   - es posa el text nou a `apartats` i `text`.
4. **Articles nous:** s'afegeixen al seu lloc, amb `historial: [{tipus: "afegit", per, data}]`. Si la
   numeració és «bis» o «ter», el número és el text, per exemple `"31 bis"`.
5. **Articles derogats:** `derogat: {per, data}`. No s'esborren.
6. **Claus:**
   - es busca a `claus.json` cada paràmetre amb `a` igual a l'article canviat;
   - se n'actualitzen `no` i `pl`;
   - si canvia el valor (una alçada, un índex…), es repassen les fitxes que fan servir aquella clau.
7. **Fitxes:** es substitueixen les que canvien; l'antiga va a `historial` de la nova.
8. **Plànols:** si canvien perímetres, es tornen a dibuixar les unitats afectades (amb
   `scripts/recintes-de-pdf.py` o a l'editor).
9. Actualitzar `versio` i `vigent_des_de` de `document.json`.
   **I sempre `norma/ultim-bopa.json`** (vegeu la secció 5 bis): data i número del BOPA de la modificació, si és el
   més recent de la parròquia.
10. Entrada a `historial.md`, amb:
    - la modificació, el BOPA i la data;
    - el resum dels canvis;
    - la llista d'articles, fitxes i claus tocats.
11. Generar, validar, construir la web i publicar (secció 5).

### C. Un text refós (tot el pla de nou)
1. Es tornen a passar els guions d'extracció amb el PDF nou, a un fitxer temporal.
2. Es compara article per article amb `articles.json` d'ara. Els que canvien es tracten com al
   procediment B (historial amb el text d'abans).
3. Es substitueix `articles.json`; després, claus i fitxes com al procediment B.

### D. Una correcció (un error d'extracció o una errata)
- **Error d'extracció:** es corregeix directament a l'article. No va a l'historial de la norma, però sí al
  missatge del commit.
- **Correcció d'errades publicada al BOPA:** és una modificació (procediment B) de tipus
  `correcció d'errades`.

### E. Normes generals (LGOTU, reglaments)
- Font: el text consolidat del Portal jurídic del Principat d'Andorra (PDF), que es converteix amb
  `scripts/andorra/lleis.py <id> FITXER.pdf`. Quan surti una modificació, es baixa el text consolidat nou i es compara
  (procediment C): els articles que canvien passen a l'historial.
- **Numeració i vigència de les remissions.** Un POUP cita la versió de la norma vigent quan es va aprovar. El
  Reglament de construcció carregat és el del 2026 (Decret 449/2026, del 4-11-2026), i els POUP carregats són
  anteriors: les seves remissions al RC són a la numeració del reglament anterior i **no s'enllacen**
  (`LLEIS` a `scripts/norma/genera.py`). Quan un POUP posterior citi el nou RC, s'hi activa l'enllaç.
- Van a `norma/andorra/<llei>/`, amb la mateixa estructura: `document.json` i `articles.json`.
- Les remissions dels POUP («article 71 de la LGOTU») s'enllacen amb aquests articles.
- Quan canvia una llei general:
  - procediment B;
  - es busquen a l'índex els articles dels POUP que hi remeten, per revisar si cal canviar-ne la versió
    planera.

## 5. Generar, validar i publicar

```bash
python3 scripts/norma/genera.py                 # totes les parròquies (afegeix --figures si canvia el PDF de les normes)
python3 scripts/norma/valida.py                 # ha d'acabar sense errors; els avisos s'han de mirar
npm run build:cf                                # la web, que llegeix norma/<pq>/*.json
```

Després:
1. Es fa el commit, amb el missatge `Norma <pq>: …`.
2. Es crea el PR i se'n fa el merge.
3. Es comprova que Cloudflare ha desplegat.

Abans del commit cal haver comprovat:
- [ ] `valida.py` sense errors;
- [ ] les vistes regenerades (`git status` mostra els `.md` canviats juntament amb els `.json`);
- [ ] a la web, 2 o 3 fitxes i articles afectats es veuen bé;
- [ ] `historial.md` actualitzat, si és una modificació;
- [ ] `norma/ultim-bopa.json` actualitzat amb la data i el número del darrer BOPA de la parròquia (secció 5 bis).

## 5 bis. «Última actualització» i avís d'entrada (obligatori a cada actualització)

- Totes les pàgines de cada parròquia diuen **«Última actualització: DD-MM-AAAA (BOPA núm. N)»**: la data i el número
  del **darrer BOPA tingut en compte** a la parròquia (una norma, una modificació, un text refós o una correcció
  d'errades). Ho llegeix `scripts/cloudflare.mjs` de **`norma/ultim-bopa.json`**.
- **Cada cop que es carrega un BOPA nou d'una parròquia** (procediments A, B, C o D amb BOPA), s'ha d'actualitzar
  `norma/ultim-bopa.json`:
  ```json
  "escaldes": {"data": "2024-05-02", "num": "51", "que": "IX modificació del POUPEE (decret del 29-4-2024)"}
  ```
  - `data`: la data de publicació del BOPA (AAAA-MM-DD), no la de l'acord;
  - `num`: el número del BOPA;
  - `que`: què s'hi publica (surt en passar el ratolí per sobre).
  Si una parròquia encara no té el BOPA registrat, `data` i `num` són `null` i la web diu «pendent de registrar el BOPA».
- Abans del commit, comprovar a la web que la línia de la parròquia actualitzada diu la data nova.
- L'**avís d'entrada** («projecte personal, no oficial…») l'afegeix `scripts/cloudflare.mjs` a totes les pàgines (no a
  `/admin/`). Cal acceptar-lo per veure la web; es recorda amb una cookie de sessió (`urbacad_avis`), de manera que torna a
  sortir cada cop que s'obre el navegador però no en navegar per dins. Si se'n canvia el text, s'ha de dir a l'usuari.

## 6. Els resums són generats

No es mantenen fulls resum a mà.
- `claus.md` (totes les claus amb tots els paràmetres) i el `README.md` de cada parròquia ja fan de resum.
- Es tornen a generar sols cada vegada que canvia la font, de manera que no poden quedar desfasats.
- La comparativa entre parròquies (fase següent) es generarà de la mateixa manera, a partir de `claus.json`.

## 7. Vocabulari comú de paràmetres (per comparar parròquies)

Noms que s'han de fer servir a `p` (claus.json), en aquest ordre si hi són. Són els de la pestanya `parametres` d'Encamp
(`norma/encamp/web/parametres.json`), que és la que fa servir la web per agrupar-los en blocs; les altres parròquies s'hi
alineen (per exemple, `VOCAB` a `scripts/escaldes/claus.py`). Abans aquesta llista deia uns altres noms («Índex
d'edificabilitat», «Separacions a vial»…) que cap parròquia no feia servir.

Usos · Parcel·la mínima · Front mínim de parcel·la · Coeficient màxim d'edificabilitat · Densitat màxima habitatges ·
Ocupació màxima de la parcel·la · Alçades reguladores · Aplicació de les alçades reguladores · Separació a vial ·
Separacions a veïns · Dimensió màxima en planta · Planta soterrani · Planta sota coberta · Modificació del terreny ·
Acabats de la parcel·la lliure d’edificació · Edificacions auxiliars · Composició i acabats de façanes · Cobertes ·
Cossos volats sobre la via pública · Sistema d'ordenació · Alineació de carrer · Alçada de les plantes ·
Unitats d'edificació · Aparcament · Condicions especials

Si una parròquia regula alguna cosa que no hi és, s'hi afegeix aquí el nom nou abans de fer-lo servir.

## 8. Estat actual

| Parròquia | Normes | Claus | Fitxes | Plànols | Notes |
|---|---|---|---|---|---|
| Canillo | 171 articles (M05 refós) | 10 | 251 | sí | model de referència |
| Ordino | 275 articles (POUP 2025 + M01) | 17 | 171 | sí | |
| Encamp | 91 articles (POUPE 2021 + M01–M05) | 51 | 483 (397 UA) | sí | la font són les taules de `norma/encamp/taules/` i `web/` (abans, el full de càlcul); `articles.json`, `claus.json` i `fitxes.json` els genera `scripts/encamp/norma.py` |
| La Massana | 222 articles (2a revisió, **aprovació provisional, no vigent**, BOPA 122/2026) | 30 (148/148 paràmetres en planer) | 236 (OCR, contrastades amb el document 06) | sí (fitxes georeferenciades amb el plànol 03) | web a urbacad.ad/massana (scripts/massana/build.mjs) amb avís de document en tràmit i de suspensió de llicències |
| Andorra la Vella | 192 articles (vol. 3a) + ordinacions 4a (30) i 4b (12); **vigència per confirmar** | 12 | 67 | cadastre | web a urbacad.ad/andorra-la-vella; perímetres pendents (vol. 2b) |
| Escaldes-Engordany, Sant Julià de Lòria | — | — | — | — | |
| Normes generals | LGOTU (184), Reglament urbanístic (132), Reglament d'urbanització (43), Reglament de construcció 2026 (148) | | | | text consolidat del Portal jurídic (sense caràcter oficial) |
