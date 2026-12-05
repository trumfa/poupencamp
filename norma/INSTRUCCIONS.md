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

## 1 bis. Què es guarda de cada document (criteri)

Un POUP aprovat definitivament (o una revisió) es publica al BOPA com un sol paquet de centenars o milers de pàgines:
memòries, annexos, normes, fitxes, plànols, catàleg, estudi ambiental, pla de mobilitat, document comprensiu… No tot
té el mateix valor. **Abans de carregar res, es fa l'inventari del paquet** (què hi ha i a quines pàgines) i es classifica
cada document en una d'aquestes quatre categories. El que diu la columna «Què se'n fa» és obligatori.

| Categoria | Què és | Exemples | Què se'n fa |
|---|---|---|---|
| **1. Norma** | Text amb força obligatòria: diu què es pot fer i què no | normes urbanístiques; fitxes de les unitats d'actuació; **ordinacions del catàleg**; ordinacions de rehabilitació, reguladores o d'una clau; ordinacions de definició volumètrica; lleis i reglaments estatals que els POUP citen | **Es guarda sencer i literal**, article per article (`articles.json`) o fitxa per fitxa (`fitxes.json`), amb historial de modificacions. Es publica a la web i s'hi enllaça des de les fitxes. |
| **2. Llistats i dades que la norma aplica** | Taules que la norma fa servir però que no són articles | llistat de béns del catàleg (número, nom, categoria, nivell, coordenades); convenis urbanístics de l'annex de la memòria; estudi d'edificabilitat global; taules de superfícies | **Es guarden com a dades estructurades** (un `.json` per llistat a `norma/<pq>/`), amb la posició (Lambert III → WGS84) i la unitat d'actuació que conté cada element. A la web: capa del plànol i apartat a la fitxa de la unitat. |
| **3. Estudis que expliquen o condicionen les unitats** | No són norma, però les fitxes hi remeten o en treuen dades | estudi ambiental estratègic (EAE); estudi de riscos; estudi de capacitat de càrrega; estudi de mobilitat | **Només la part útil per unitat**: el que les fitxes citen (per exemple, els codis d'hàbitat) i les mesures que el planejament derivat ha de recollir. **No es carrega sencer.** Es guarda a `norma/<pq>/ambiental.json` (o un `.json` per estudi) i a la web surt a la fitxa de la unitat. |
| **4. Justificació i informació** | Explica per què el pla és com és | memòria d'informació i diagnosi; memòria d'ordenació; estudis de població i societat; document comprensiu; plànols d'informació i diagnosi | **No es guarda.** N'hi ha prou amb l'enllaç al BOPA a `document.json` → `fonts` (amb les pàgines). Si una fitxa o una norma hi remet de manera concreta, es tracta com la categoria 3. |

Els **plànols d'ordenació** (qualificació, classificació, proteccions) són norma però no text: se'n treuen els perímetres
de les unitats i, si cal, dels elements protegits (`data/<pq>/`), i les imatges retallades (`static/<pq>/planols/`), com
diu la secció 2.

### Com es decideix en cas de dubte
1. **Té articles numerats i verbs d'obligació** («s'haurà de», «no es permet», «es prohibeix»)? → categoria 1.
2. **Una norma o una fitxa hi remet** («segons el catàleg», «el pla parcial recollirà les indicacions de l'EAE»,
   «convenis signats»)? → la part a què es remet és categoria 2 o 3; la resta del document, categoria 4.
3. **Té una taula amb una fila per unitat o per element localitzable?** → categoria 2.
4. Si no, categoria 4.
En cas de dubte real, es pregunta al propietari abans de carregar-ho. Cada decisió (què s'ha guardat i què no, i per què)
s'escriu a `historial.md` de la parròquia.

### Regles comunes a tots els documents guardats
- **Literal o estructurat, mai resumit a la font.** El text de la categoria 1 i de la 3 es copia tal com és; els resums en
  llenguatge planer van a camps a part (`pl`) o els fa la web.
- **Dades personals (obligatori, CLAUDE.md).** No es copien mai noms de propietaris, signants, promotors, societats
  privades, tècnics redactors ni cap altra persona que surti als documents (convenis, catàleg, fitxes, decrets). Dels
  convenis se'n guarda la data, el tram, el tipus (cessió de la propietat, cessió d'ús, servitud, reserva de sòl,
  reparcel·lació…), a favor de qui és (Govern, Comú, quart), la finalitat, les referències cadastrals i la posició; **mai
  els signants ni el text de l'objecte**, perquè hi surten noms. Si el text és necessari per classificar, s'hi aplica una
  expressió regular i se'n guarda només la classificació; si l'objecte és llarg o barrejat, es classifica a mà (`MANUAL`
  a `scripts/ordino/convenis.py`). Abans del commit es fa un `grep` dels cognoms que surten a l'original per comprovar
  que no n'ha quedat cap. Els noms de cases, esglésies, camins i bordes del catàleg («Casa Rossell», «Borda Cuixot») sí
  que es guarden: són noms de béns, no de persones.
- **Cada fitxer diu d'on surt**: `_nota` amb el BOPA, el document i les pàgines, i el guió que l'ha generat. Cada guió
  porta a la capçalera què extreu, de quines pàgines i què no copia.
- **Les fonts enllacen al BOPA**: `document.json` → `fonts[].url` és l'adreça del BOPA (`https://www.bopa.ad/Documents/Detall?doc=…`).
  Si el propietari ha deixat una còpia al Drive, va a `copia_drive`. El BOPA pot tenir el paquet en un sol PDF o en
  diversos documents: es diu a la font quines pàgines són de cada cosa.
- **Res a mida completa al repositori** (principi 4): el PDF del BOPA es llegeix des del Drive o de la carpeta temporal
  i no s'afegeix mai.
- **Les lleis estatals que una norma cita**, si no són a `norma/andorra/`, s'hi afegeixen (procediment E) quan la norma
  en depèn per aplicar-se (per exemple, la Llei 9/2003 del patrimoni cultural per als BIC i BI del catàleg). Només amb
  el text consolidat del Portal jurídic o el BOPA; mai reconstruint-lo a mà a partir de les lleis modificatives.

### Llista de comprovació d'un paquet del BOPA (per a cada parròquia)
- [ ] Inventari del paquet: cada document amb les seves pàgines i la categoria (1 a 4), a `historial.md`.
- [ ] Categoria 1: normes (`articles.json`), fitxes (`fitxes.json`), claus (`claus.json`) i **cada ordinació en una
      subcarpeta** (`norma/<pq>/<ordinacio>/document.json` + `articles.json`): catàleg, rehabilitació, reguladores…
- [ ] Categoria 2: catàleg (`cataleg.json`), convenis (`convenis.json`), estudis d'edificabilitat o altres llistats.
- [ ] Categoria 3: la part de l'estudi ambiental i dels altres estudis a què remeten les fitxes (`ambiental.json`).
- [ ] Lleis estatals citades que encara no hi són (procediment E).
- [ ] Web: capes del plànol (catàleg, convenis), apartats a la fitxa de la unitat i enllaç de cada apartat a l'article
      que el regula.
- [ ] `document.json` → `fonts`, `dades` i `guions` actualitzats; `historial.md` amb l'entrada.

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
    cataleg.json          llistat de béns del catàleg comunal (categoria 2): codi, nom, tipus, categoria, nivell, lon/lat, ua
    convenis.json         convenis urbanístics (categoria 2), sense noms: id, data, tram, tipus, a_favor_de, finalitat, parcel·les, lon/lat, ua
    ambiental.json        la part útil per unitat de l'estudi ambiental estratègic (categoria 3)
    <ordinacio>/          cada ordinació del POUP (categoria 1) amb la mateixa estructura: document.json + articles.json
                          (cataleg-ordinacions, ordinacions-reguladores, ordinacions-rehabilitacio, ordinacio-clau-7…)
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
2. **Fer l'inventari del paquet i classificar cada document** (secció 1 bis): pàgines, categoria 1–4 i on anirà.
   Es fa abans de carregar res i s'escriu a `historial.md`.
3. **Comprovar si es poden llegir.** Si el PDF té capa de text, s'extreu directament. Si és una imatge
   escanejada:
   - primer es busca una versió llegible (BOPA en HTML, una altra edició, el Comú);
   - si no n'hi ha, es fa reconeixement de text (OCR) i es revisa article per article contra la imatge.
4. **Crear `norma/<pq>/document.json`** amb les fonts.
5. **Articles.** Es copia i s'adapta `scripts/canillo/normes.py` o `scripts/ordino/normes.py` com a
   `scripts/<pq>/normes.py`.
   - Comprovacions:
     - que els títols coincideixen amb l'índex del PDF;
     - que no hi ha capçaleres ni peus de pàgina dins el text;
     - que la numeració no té salts.
6. **Claus.** A partir dels articles de zona, a `claus.json`:
   - cada paràmetre amb el text literal (`no`), la versió planera (`pl`) i l'article (`a`);
   - noms de paràmetre del vocabulari comú (secció 7).
7. **Fitxes.** `scripts/<pq>/fitxes.py` → `fitxes.json`.
   - Ordinacions, catàleg, convenis i estudis: procediments F, G i H, segons l'inventari del pas 2.
8. **Extracte de les normes.** Les pàgines de les normes, en un PDF petit a `static/<pq>/normes.pdf`, i el
   seu desfasament de pàgines a `document.json`.
9. **Generar i validar** (secció 5).
10. **Plànols.**
   - Es georeferencien els fulls i es dibuixen els perímetres de les unitats, com a Canillo i Ordino:
     `data/<pq>/`.
   - Es revisen a `/admin/<pq>/recintes`; els que surtin malament es redibuixen a `/admin/<pq>/editor`.
11. **Web.** Es crea `scripts/<pq>/build.mjs` a partir del d'Ordino i s'afegeix la parròquia a:
    - `scripts/cloudflare.mjs`;
    - `PARRS` de `scripts/portada.mjs`, amb l'estat `poup`.
12. **Historial.** Primera entrada a `historial.md`: «Càrrega inicial: <versió>».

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

### F. Catàleg comunal (llistat i ordinacions)
El catàleg del POUP té dues parts, i totes dues es guarden:
1. **Les ordinacions del catàleg** (categoria 1): els articles (objecte, nivells de protecció, actuacions permeses a
   cada nivell, valors ambientals, rius, boscos, paisatge, integració paisatgística…).
   - Van a `norma/<pq>/cataleg-ordinacions/` amb `document.json` (tipus `ordinacions`, font = el BOPA i les pàgines) i
     `articles.json`. Guió: `scripts/<pq>/cataleg_ordinacions.py` (model: `scripts/ordino/cataleg_ordinacions.py`).
   - Es treuen les capçaleres del BOPA i del document. Els títols de dues línies s'ajunten.
   - Si un article conté el llistat de béns en una taula, la taula no es copia com a text: l'apartat es queda amb la seva
     frase i l'article porta `nota` que remet a `cataleg.json`.
   - A la web, cada article és consultable com a «Catàleg, art. N» (`arts` del `build.mjs`), i les fitxes hi enllacen:
     els béns d'una unitat, a l'article que regula la seva categoria (a Ordino: 7 BIC i BI, 8 EPA, 9 inventari comunal);
     «Medi ambient i paisatge», a l'article de valors ambientals (13); «Rius i torrents», al de rius (15).
2. **El llistat de béns** (categoria 2): `norma/<pq>/cataleg.json` amb `bens: [{codi, nom, tipus, categoria, nivell,
   lon, lat, ua}]`. Guió: `scripts/<pq>/cataleg.py` (models: `scripts/ordino/cataleg.py`, taula girada a dues
   columnes; `scripts/massana/cataleg.py`, fitxes de text).
   - Les coordenades del catàleg són en Lambert III Sud (EPSG:27563). Es normalitzen («533.881», «533880651»,
     «534017,368») i es descarten les que cauen fora de la parròquia: el bé es guarda igualment, sense posició.
   - `ua`: la unitat dibuixada (`data/<pq>/recintes.geojson`) que conté el punt, amb un marge de ~6 m.
   - Les fitxes individuals de cada bé (fotografia, descripció) són categoria 4: no es guarden; `document.json` en diu
     les pàgines.
   - A la web: capa «Béns del catàleg comunal» al plànol (amb cerca per número i nom) i apartat «Béns del catàleg dins
     la unitat» a la fitxa.
3. Comprovació: el nombre de béns per categoria ha de coincidir amb el de la taula original; s'han de revisar a mà els
   noms de més d'una línia (el guió agrupa les línies d'un mateix nom) i els títols de categoria (BIC, BI, EPA,
   inventari comunal i els seus tipus).

### G. Convenis urbanístics
- Categoria 2. Normalment són un annex de la memòria (a Ordino, l'annex 2): una taula amb número, carpeta o tram, data,
  signants, objecte, coordenades i referència cadastral.
- Van a `norma/<pq>/convenis.json` (guió `scripts/<pq>/convenis.py`, model `scripts/ordino/convenis.py`) **amb les
  regles de dades personals de la secció 1 bis**: ni signants ni text de l'objecte.
- Camps: `id` (i `ids` si la fila en té dos), `data` (AAAA-MM-DD), `tram`, `tipus`, `a_favor_de`, `finalitat`,
  `parcel·les`, `nota` (escrita a mà, sense noms), `lon`, `lat`, `ua`.
- A la web: capa «Convenis urbanístics» i apartat «Convenis signats» a la fitxa de la unitat que en conté la posició.
  L'apartat «Convenis» de la fitxa (el text de la norma) es manté tal com és.

### H. Estudi ambiental estratègic i altres estudis (categoria 3)
L'EAE no és norma i té centenars de pàgines (diagnosi, alternatives, impactes, resum, mapes): **no es carrega sencer**.
Se'n guarda només el que fa servir la unitat d'actuació, a `norma/<pq>/ambiental.json` (guió
`scripts/<pq>/ambiental.py`, model `scripts/ordino/ambiental.py`):
1. **Primer, mirar què en diuen ja les fitxes.** Sovint la fitxa de cada unitat ja copia les afectacions de l'EAE (a
   Ordino, l'apartat «Factors ambientals i de paisatge»: hàbitats, fons de vall, molleres, ZEIF, flora amenaçada). En
   aquest cas no es tornen a extreure les taules per unitat de l'EAE: serien duplicats i, sovint, amb codis d'unitat
   antics.
2. **Els diccionaris dels codis que citen les fitxes**: si la fitxa diu «hàbitats amb codis 50 i 30», es guarda el nom de
   cada codi (`habitats`) i la web el posa al costat («Els hàbitats citats»).
3. **Les mesures que el planejament derivat ha de recollir**: si la fitxa diu que el pla parcial ha de recollir les
   indicacions de l'EAE, se'n guarda l'apartat de mesures, propostes o integració ambiental, literal i per subapartats
   (`integracio_ambiental`), i la web ho resumeix a la fitxa («L'estudi d'impacte ambiental del pla parcial»).
4. Si una fitxa **no** copia les afectacions de l'EAE i l'EAE té una taula per unitat amb els codis d'unitat vigents, es
   guarda la taula (per unitat) a `ambiental.json` → `unitats`. Si els codis no coincideixen amb els vigents (revisió
   anterior), no es guarda i s'anota a `historial.md`.
5. Els altres estudis (riscos, capacitat de càrrega, mobilitat) es tracten igual: només el que la norma o la fitxa en
   cita.

### I. Ordino: el que es va fer per tancar la revisió (exemple de referència)
Paquet del BOPA núm. 130 del 3-11-2025 (1.981 pàgines), més la 1a modificació (BOPA 46/2026) i la 2a (BOPA 141/2026):
| Pàgines | Document | Categoria | On és |
|---|---|---|---|
| 4–111 | Memòria d'informació i d'ordenació | 4 | enllaç |
| 112–118 | Annex 1. Estudi d'edificabilitat global | 4 (les xifres per unitat ja són a les fitxes) | enllaç |
| 119–126 | Annex 2. Convenis | 2 | `convenis.json` (76) |
| 127–257 | Annex 3. Població i societat (amb una taula d'afectacions ambientals del 2022, amb codis d'unitat antics) | 4 | enllaç |
| 258–301 | Annex 4. Capacitat de càrrega dels equipaments | 4 | enllaç |
| 302–431 | Normes urbanístiques (vol. I) i annex de croquis | 1 | `articles.json`, `figures.json` |
| 432–794 | Fitxes de les unitats (vol. II) | 1 | `fitxes.json` |
| 795–1303 | Plànols d'informació, diagnosi i ordenació | 1 (ordenació) / 4 | `data/ordino/`, `static/ordino/` |
| 1304–1323 | Catàleg: ordinacions (articles 1–23) | 1 | `cataleg-ordinacions/` |
| 1312–1316 | Catàleg: llistat de béns (article 6) | 2 | `cataleg.json` (351) |
| 1324–1545 | Catàleg: fitxes dels béns i remissió als plànols | 4 | enllaç |
| 1546–1950 | Estudi ambiental estratègic | 3 | `ambiental.json` (33 codis d'hàbitat i apartat 7) |
| 1951–1981 | Pla de mobilitat (2019) i document comprensiu | 4 | enllaç |

Pendent: la Llei 9/2003 del patrimoni cultural (amb la Llei 15/2014), que les ordinacions del catàleg citen per als BIC i
els BI (article 7), a `norma/andorra/patrimoni-cultural/` quan hi hagi el text consolidat del Portal jurídic.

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
| Ordino | 275 articles (POUP 2025 + M01 + M02) + ordinacions del catàleg (23) | 17 (127/127 paràmetres en planer) | 171 | sí | catàleg (351 béns), convenis (76), EAE per unitat; revisió tancada (procediment I) |
| Encamp | 91 articles (POUPE 2021 + M01–M05) | 51 | 483 (397 UA) | sí | la font són les taules de `norma/encamp/taules/` i `web/` (abans, el full de càlcul); `articles.json`, `claus.json` i `fitxes.json` els genera `scripts/encamp/norma.py` |
| La Massana | 222 articles (2a revisió, **aprovació provisional, no vigent**, BOPA 122/2026) | 30 (148/148 paràmetres en planer) | 236 (OCR, contrastades amb el document 06) | sí (fitxes georeferenciades amb el plànol 03) | web a urbacad.ad/massana (scripts/massana/build.mjs) amb avís de document en tràmit i de suspensió de llicències |
| Andorra la Vella | 192 articles (vol. 3a) + ordinacions 4a (30) i 4b (12); **vigència per confirmar** | 12 | 67 | cadastre | web a urbacad.ad/andorra-la-vella; perímetres pendents (vol. 2b) |
| Escaldes-Engordany | 177 articles (1a revisió + modificacions I–IX) | 19 | 79 | sí | catàleg |
| Sant Julià de Lòria | 171 articles (revisió 2015 + modificacions fins al 2025) | 11 | 246 | sí | catàleg |
| Normes generals | LGOTU (184), Reglament urbanístic (132), Reglament d'urbanització (43), Reglament de construcció 2026 (148) | | | | text consolidat del Portal jurídic (sense caràcter oficial) |
