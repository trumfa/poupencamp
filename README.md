# POUPE Encamp, en clar

Consulta ciutadana del Pla d'Ordenació i Urbanisme de la Parròquia d'Encamp, unitat
d'actuació per unitat d'actuació, en llenguatge planer i amb l'article de la norma a cada punt.

**Web independent, feta a títol particular.** No és una web oficial ni té cap valor
administratiu: no substitueix cap certificat urbanístic ni cap consulta oficial. Pot contenir
errors. L'únic text que preval és el publicat al BOPA.

---

## Com està muntat

Dues peces, i cadascuna té un sol ofici:

| Peça | Què hi ha | Qui la toca |
|---|---|---|
| **Les taules (abans, el full de càlcul)** | Des del desembre del 2026 són JSON al repositori: `norma/encamp/taules/` (font i norma) i `norma/encamp/web/` (contingut públic). El full de Google ja no es llegeix (només amb `POUPE_FULL=1`). 16 pestanyes en tres famílies: la **font** (`documents`, `fitxes`, `unitats`), la **norma** (`articles`, `apartats`, `claus`, `claus_parametres`, `proteccions`) i el **contingut públic** (`config`, `textos`, `blocs`, `parametres`, `avisos`, `glossari`, `capes`) | Les de contingut, tu. Les altres, l'extracció |
| **Aquest repositori** | La pàgina, el guió que llegeix el full, la geometria del plànol i **`data/recintes.csv`** —quin tros del plànol és de quina unitat— | El disseny i la lògica, només si canvien. Els recintes, des de `recintes.html` |

```
scripts/build-data.mjs      llegeix el full -> public/data.json, index.html i esquema.html
scripts/config.mjs          identificador del full i pestanyes que llegeix
scripts/planol-nou.py       un plànol nou (GeoJSON o DWG) -> recintes.csv + geometria
scripts/migra-full.py       del full vell de 27 pestanyes al nou de 15
scripts/mira-pestanya.mjs   ensenya com el build veu una pestanya, per quan es queixa
scripts/converteix-planols.py  PNG del Drive -> WebP per a public/planols/
scripts/planol-de-pdf.py    el plànol d'una fitxa del BOPA (PDF) -> WebP per a public/planols/
scripts/nova-modificacio.py un paquet de modificació (PDF del BOPA) -> informe de canvis i files per al full
scripts/recintes-de-pdf.py  redibuixa al plànol les unitats que canvien, a partir del plànol del BOPA en PDF
scripts/compara-planol-pdf.py compara totes les unitats amb el plànol del BOPA en PDF (revisió, no escriu a data/)
data/geometria.json         el dibuix, una entrada per recinte
data/recintes.geojson       el mateix en format obert, per a qui el vulgui obrir
data/recintes.csv           de quina unitat és cada recinte; l'escriu recintes.html
src/index.html              la pàgina (cos del document; el build hi posa el <head>)
src/esquema.html            «Qui regula què»: quin nivell del pla decideix cada paràmetre
src/recintes.html           eina interna per assignar els recintes del plànol a les unitats
public/                     el que es publica
```

### Les tres regles de l'estructura

1. **Cada dada, en un sol lloc.** La classificació és de la fitxa, no de la unitat; la
   superfície també. La unitat només té identitat: identificador, nom i àlies.
2. **Res no s'esborra mai.** Una modificació del pla no és una edició: és una fitxa nova, i la
   vella es queda amb `vigent = NO` i la data en què ho va deixar de ser. Igual amb la norma
   (`articles`, `apartats`, `claus`, `claus_parametres`: columnes `modificacio`, `vigent` i
   `vigent_fins_a`), les unitats (`estat`) i els recintes.
3. **La taula decideix, el codi no endevina.** Quin recinte del plànol és de quina unitat és una
   fila de `data/recintes.csv`, no una heurística del build. Els àlies del DWG —«E.S. Esso» cap
   a ESSO— són una columna de `unitats`.

### El build no publica un full incoherent

Abans de generar res, `build-data.mjs` comprova que no hi hagi cap fitxa que apunti a una unitat
inexistent, cap unitat amb dues fitxes vigents del mateix volum, cap recinte assignat a una unitat
que no hi és i cap clau citada que no existeixi. Si en troba, escriu què passa i s'atura amb error:
val més un desplegament que falla que una web que menteix.

## Si el build es queixa

Dues coses que val la pena saber abans de perdre-hi estona, totes dues perquè Google no falla
quan hauria de fallar.

**«La pestanya X no té la columna Y».** Quan demanes una pestanya que no existeix, Google no
dona error: **et torna la primera del full**. Per això el build comprova, en llegir cada
pestanya, que hi sigui la seva columna clau. Si les columnes que ensenya l'error són d'una altra
pestanya, o el `FULL` de `scripts/config.mjs` encara apunta al full vell, o la pestanya es diu
d'una altra manera —van totes en minúscula i sense accents.

**Si diu que _totes_ les fitxes apunten a unitats que no existeixen**, el problema no és cap
fitxa: és que la pestanya `unitats` no s'ha llegit bé.

Google serveix els CSV endevinant quines files són capçalera, i quan una columna és del tot buida
—a `unitats` n'hi ha tres: `avis_propi`, `notes` i `substituida_per`— s'equivoca i desplaça els
noms de columna. Per això el build demana
`headers=1`, que li treu l'endevinalla. Si tot i així falla, es pot mirar què arriba:

```bash
node scripts/mira-pestanya.mjs unitats
```

Ha de sortir `id_ua` com a primera capçalera. Si en surten d'altres, o «A, B, C», vol dir que la
primera fila del full no és la de les capçaleres: comprova que no hi hagi cap fila o columna
afegida a sobre o a l'esquerra.

## Requisit previ: compartir el full

El build el llegeix sense credencials, així que ha d'estar compartit com a
**«Qualsevol amb l'enllaç · Lector»**. Amb això n'hi ha prou; no cal cap clau d'API ni cap
compte de servei. Si algun dia el tornes privat, el build fallarà amb un 401 i t'ho dirà.

L'identificador del full va a `scripts/config.mjs`, a la constant `FULL`. És el tros de la URL
entre `/d/` i `/edit`.

## Posar-ho en marxa

```bash
npm run build     # genera public/data.json i public/index.html
npm run serve     # obre http://localhost:8080
```

Per treballar sense connexió, exporta les pestanyes a CSV en una carpeta i fes
`POUPE_CSV=../csv npm run build`.

### Què va al repositori i què no

Al repositori hi va **només la font**: `src/`, `scripts/`, `data/`, els plànols i les imatges de
`public/`. El que genera el build —`public/index.html`, `data.json`, `esquema.html`,
`recintes.html`, `sitemap.xml`, `robots.txt`— **no s'hi puja**: Vercel ho torna a fer a cada
desplegament. Si puges fitxers arrossegant-los des del web de GitHub, el `.gitignore` no et
protegeix: no hi arrosseguis cap d'aquests.

### Publicar-ho a Vercel

1. Puja aquest repositori a GitHub (just aquí sobre).
2. A Vercel, **Add New → Project → Import** el repositori.
3. Vercel ja llegeix `vercel.json`: comanda `npm run build`, sortida `public`. No cal tocar res.
4. **Deploy**.

### Que els canvis del full arribin a la web

El JSON es genera a cada desplegament, i el full es llegeix en aquell moment:

- **Si puges alguna cosa a GitHub** (plànols, recintes, codi), Vercel torna a publicar sol i ja
  agafa el full tal com és.
- **Si només has canviat el full**, cal publicar a mà: a Vercel, *Deployments* → els tres punts
  de l'últim desplegament de producció → **Redeploy**. Un parell de minuts.

No hi ha cap publicació automàtica programada: la web canvia quan tu ho decideixes.

**Congelar la publicació.** Si la pestanya `config` té la fila `publicar = NO`, el desplegament
de producció s'atura i la web es queda com estava.
Serveix per entrar una modificació al full en uns quants dies sense que se'n publiqui la meitat.
Les previsualitzacions de Vercel i els builds en local continuen funcionant.

El workflow `Dades` de GitHub comprova, a cada push, que el full es llegeix i que en surten més de 100
unitats. Si algú trenca una capçalera del full, salta abans d'arribar a producció.

## Explora el pla (`/explora`)

Un plànol «al revés»: es tria què es pinta (alçada màxima, classificació, zona, coeficient
d'edificabilitat, gestió, parcel·la mínima, ocupació, tipus de fitxa, superfície) i quins valors han
de complir les unitats (també subzona, usos admesos, usos que exclou la fitxa, fitxa modificada, béns
protegits). Tot es calcula al navegador a partir de `data.json` (funció `dadesExplora` de
`src/index.html`): no cal mantenir res a part al full.

- **Usos admesos**: els que esmenta el text d'usos de cada subzona (pestanya de paràmetres), menys els
  que exclou la fitxa; si la fitxa fixa els seus propis usos (equipaments, abocador…), els d'aquesta.
  La llista d'usos que es reconeixen és `USOS`. Les subzones de sòl no urbanitzable no tenen usos
  estructurats i surten com a «sense dada».
- **Alçada**: la de la fitxa; si no en dona, la de la subzona. «La fitxa no dona xifra» vol dir que
  remet al pla parcial, als plànols adjunts o a alçades per parts.
- Una unitat amb més d'una fitxa compleix els filtres si alguna de les seves parts els compleix.
- La consulta queda a l'adreça (`/explora?pinta=cls&alc=11&usos=hoteler`) i es pot compartir.

## Convenis urbanístics

El volum XI del POUPE (convenis entre el Comú i les propietats) és a `public/fitxes/`, un PDF per conveni (`conveni-CV01.pdf`…), perquè Cloudflare no serveix fitxers de més de 25 MiB i el volum sencer en fa 27.
Al full, la pestanya **`convenis`** en porta una fila per conveni: títol (pel lloc, no pels noms de
les persones), data, de què tracta, les unitats que afecta (`id_ua` separats per `;`), el document i
les pàgines. Cada fitxa afectada en mostra un apartat amb l'enllaç a la pàgina del volum, i «Explora
el pla» té el filtre «Amb conveni urbanístic». Un conveni nou és una fila nova (i, si ve en un
altre document, el PDF a `public/fitxes/`).

## Perímetres que no són al DWG

Algunes àrees diferenciades del sòl no urbanitzable no són a les capes d'unitats del DWG però
coincideixen amb una capa del cadastre. `scripts/recintes-de-capa.py` en copia la geometria com a
recinte de la unitat i en compara la superfície amb la de la fitxa:

    python scripts/recintes-de-capa.py data/cadastre/solana.geojson LA_SOLANA --sup 7933383
    python scripts/recintes-de-capa.py data/cadastre/parcelles.geojson CIRCUIT_SOBRE_GEL --codi 20014 --sup 56084

Així s'han dibuixat La Solana, el Circuit sobre gel, la gasolinera Esso, l'Hotel Pic de Maià i el
Refugi als Pessons. La Concessió de Saetde **no**: la capa del Comú fa 26,2 km² i la fitxa 23,3 km².

## Posicionament i indexació (SEO)

La web és a **`https://www.poupencamp.site`**. `poupencamp.site` i `poupencamp.vercel.app`
redirigeixen (308) cap aquí, perquè Google no vegi tres còpies de la mateixa web.

Cada unitat viu a la seva pròpia adreça, per exemple `www.poupencamp.site/ua/BONS_1`. A cada build
se'n genera una **pàgina estàtica** (`public/ua/BONS_1.html`, servida per `vercel.json`) que ja porta
escrits, sense haver d'executar JavaScript:

- el títol (`Bons 1 · Unitat d'actuació d'Encamp · POUPE`) i la descripció (classificació,
  superfície, clau i què s'hi pot construir);
- el contingut principal de la fitxa: el resum, el que diu la fitxa i els paràmetres de la subzona;
- l'enllaç `canonical`, les etiquetes Open Graph amb el plànol de la unitat com a imatge, i dades
  estructurades (`WebPage`, `Place` a Encamp i `BreadcrumbList`).

Quan el JavaScript arrenca, la SPA substitueix aquest contingut per la fitxa interactiva de sempre.
La portada porta igualment escrita la llista de les 403 unitats amb enllaç a cada fitxa, que és com
Google les troba, i `og.jpg` com a imatge per compartir. L'estil i el codi de la SPA van a
`app.css` i `app.js`, comuns a totes les pàgines.

A cada build també es generen sols:

- **`public/sitemap.xml`** — una URL per unitat publicada, més la portada i «Qui regula què».
- **`public/robots.txt`** — permet indexar-ho tot menys `recintes.html` (l'eina interna), i
  apunta al sitemap.

Res d'això cal tocar-ho a mà. L'única fila opcional és `site_url` a la pestanya `config`: si
mai es canvia de domini, n'hi ha prou de posar-hi la nova adreça i el sitemap, el robots.txt i
les etiquetes canonical ho recullen soles al següent build. Sense aquesta fila, es fa servir
`https://www.poupencamp.site`. (La redirecció de `vercel.app` de `vercel.json` s'hauria de
canviar a mà.)

`og.jpg` (la imatge per compartir) es va fer una sola vegada a partir d'una captura del plànol;
no cal refer-la.

### Visites

Les pàgines carreguen **Cloudflare Web Analytics** (`static.cloudflareinsights.com/beacon.min.js`,
amb el token al `<head>` que genera `scripts/build-data.mjs`): compta visites, pàgines vistes,
països, dispositius i d'on ve la gent, sense galetes ni dades personals (no cal avís de galetes).
Es consulta al tauler de Cloudflare: **Analytics & Logs → Web Analytics**.

### Donar-la d'alta a Google i Bing

Això sí que ho ha de fer algú amb el compte de Google del domini —jo no hi tinc accés:

1. **[Google Search Console](https://search.google.com/search-console)** → afegeix una
   propietat de tipus **«Domini»** amb `poupencamp.site` (cobreix www i sense www), o «Prefix d'URL» amb
   `https://www.poupencamp.site/`. Per verificar-la, la
   manera més senzilla és **«Etiqueta HTML»**: et donarà una línia com
   `<meta name="google-site-verification" content="xxxxx">`. Passa-me'n el valor de `content`
   i te l'afegeixo al `<head>` de la pàgina.
2. Un cop verificada, a **Sitemaps** (al menú de l'esquerra), enganxa `sitemap.xml` i
   **Enviar**. Google la rellegirà periòdicament sola.
3. **[Bing Webmaster Tools](https://www.bing.com/webmasters)** — l'opció «Importar des de
   Google Search Console» fa tota la feina (dóna d'alta el lloc i el sitemap) en un parell de
   clics, un cop tinguis fet el pas 1.

Indexar-ho tot no és immediat: Google sol trigar dies o setmanes a rastrejar les 400 i escaig
unitats. Des de Search Console (*Inspecció d'URL*) es pot demanar la indexació d'una pàgina
concreta si convé que surti abans.

## Els plànols

**Ja hi són tots**, convertits: 492 plànols del Drive passats a WebP (1600 px d'amplada,
qualitat 80), 96 MB en comptes dels 330 MB dels PNG originals. Les 405 unitats en tenen, com a
mínim, un.

Venen a part, en quatre zips (`planols-1de4.zip` … `planols-4de4.zip`), perquè no cabien en un
sol enviament. **Descomprimeix-los tots dins de `public/planols/`**, sense subcarpetes, abans de
fer el primer commit. Han de quedar-hi 492 fitxers `.webp`.

La pàgina busca cada plànol a `public/planols/<id_fitxa>.webp` — per exemple
`public/planols/TORRENTS_DE_L_OBAC_1__III__M01.webp` — i el noms surten tal qual del Drive, o
sigui que no cal reanomenar res. Clicant la imatge s'obre a mida completa. Si un fitxer no hi és,
la pàgina ho diu i, si el full de dades en guarda l'identificador del Drive, ofereix el botó per
obrir-lo allà.

Quan surtin plànols nous o revisats, es tornen a convertir i es fa commit del resultat:

```bash
pip install pillow
python scripts/converteix-planols.py \
    --entrada /ruta/a/Planols_POUPE \
    --sortida public/planols
```

També es pot fer des de Google Colab muntant el Drive; la capçalera del guió porta les
instruccions.

## El plànol interactiu

A la portada, sota el cercador, hi ha el plànol de la parròquia: s'hi pot arrossegar i fer zoom
amb la roda o pessigant. Les unitats van pintades segons la classificació del sòl, i de prop en
surten els noms. Amb ratolí, passar per sobre d'una unitat n'ensenya el nom i clicar-la obre la
fitxa; sense ratolí, el primer toc ensenya el nom i el segon obre la fitxa.

**El dibuix i l'assignació van per separat.** `data/geometria.json` porta els perímetres, un per
recinte i sense dir de qui són. Qui diu de quina unitat és cada recinte és **`data/recintes.csv`**,
que viu al repositori al costat de la geometria i no al full: són dades del plànol, canvien quan
canvia el plànol, i així cada assignació queda amb el seu commit i es pot veure qui la va fer i
quan. Qui l'escriu és `recintes.html`, no s'ha d'editar a mà.

La columna `id_ua` és una **llista separada per `;`**: un recinte pot ser de més d'una unitat, i
una unitat pot ocupar més d'un recinte. El vincle va als dos sentits.

### Quan arriba un plànol nou

Demana'l **en GeoJSON**: és obert, porta el sistema de coordenades a dins i qualsevol SIG l'exporta
(el QGIS obre el DWG i el treu sense res més). Si només hi ha DWG, també serveix; cal LibreDWG per
convertir-lo primer:

**I demana que cada recinte porti el nom de la unitat a dins.** És el que estalvia més feina de
totes. Al DWG d'avui el nom és un text solt escrit a sobre del dibuix, i endevinar de quin recinte
és cada text costa el que costa. Si el plànol ve amb el nom **com a atribut del polígon** —un camp
`nom_ua` amb el nom tal com surt a la fitxa, o millor encara un camp `id_ua` amb l'identificador—
el guió l'agafa directament: aquests recintes surten ja assignats, marcats a `assignat_per` com a
**`plànol`** en comptes de `proposta`, i queden fora del repartiment d'etiquetes perquè no li
prenguin el nom al veí. El guió també accepta `nom_dwg`, `nom`, `NOM` o `unitat`, i avisa dels
noms que no lliguen amb cap unitat ni cap àlies.

```bash
dwgread -O JSON -o planol.json Parcelles_UAs.dwg
```

Després, deixa el fitxer a `data/planol-nou.geojson` (o `.json`) del repositori — des del web de
GitHub, arrossegant-lo. El workflow *Plànol nou* el compara amb el full i deixa el resultat a
Actions. També es pot fer a mà:

```bash
pip install pyproj
python scripts/planol-nou.py planol.geojson sortida/ data/recintes.csv unitats.csv
```

Cada recinte surt marcat a la columna `canvi`:

- **IGUAL** — hi era i no ha canviat. No el toquis.
- **NOU** — no hi era. Si porta un nom escrit a dins que coincideix amb una unitat, ve amb la
  proposta feta; si no, l'`id_ua` queda buit.
- **CANVIAT** — hi era però ara té una altra forma. Val la pena mirar si segueix sent de qui era.
- **DESAPAREGUT** — ja no és al plànol. Queda `retirat`, no s'esborra.

Del que en surt, els quatre fitxers —`recintes.csv`, `geometria.json`, `recintes.geojson` i
`etiquetes.json`— van a `data/`. Les assignacions que ja hi havia es conserven totes: el guió mai no toca l'`id_ua` d'una
fila que ja en té.

### Les figures de l'annex 01

Les normes citen els dibuixos de l'annex 01 pel número —«segons la figura 14 de l'Annex 01»— i
fins ara t'havies d'anar a buscar el PDF. Ara la pàgina els ensenya: les imatges van a
`public/figures/` amb el nom **`annex 01_figura NN.png`** (dos dígits: `01`, `09`, `14`) i, allà on
un text cita una figura, hi surt un botó **«Veure figura NN»** que l'obre en una finestra flotant.

Els números els troba la pàgina sola llegint el text, i entén les tres maneres que fa servir la
norma: una de sola («figura 14»), una llista («figures 01, 02, 03 i 04») i un interval («figures
10-13», que obre la 10, la 11, la 12 i la 13). No es confon amb «configuració» ni amb «els edificis
que figuren a l'apartat 3». Si una figura encara no és a la carpeta, en clicar-hi ho diu.

Es miren els textos planers, el text literal de la norma, els articles citats i les descripcions
de les claus. Per canviar com es diuen els fitxers, posa una fila `figures_patro` a la pestanya
`config` amb el patró, on `{n}` és el número: per defecte, `figures/annex 01_figura {n}.png`.

### La carta de colors i els dibuixos dels annexos

Igual que amb les figures, allà on un text cita la **carta de colors** («seguint els colors
establerts a la Carta de Colors de l'Annex 03») hi surt un botó que l'obre. La imatge va a
`public/colors/annex 03_carta colors.png`; per canviar-ne el nom, fila `carta_colors` a `config`.

Els dibuixos que no es poden endevinar del text —els detalls de l'annex 04, per exemple— s'enganxen
a mà amb la columna **`imatge`** de `claus_parametres`: hi va el camí dins de `public/`, i se'n
poden posar uns quants separats per `;`. Cada un pot dur la seva etiqueta després d'una barra
vertical, que és el que llegirà la gent:

```
annex04/annex 04_rafec-350.png|ràfecs de menys de 3,50 m;annex04/annex 04_rafec+350.png|ràfecs de 3,50 m o més
```

Els PNG s'obren en la finestra flotant; els PDF, en una pestanya nova. Si el fitxer no hi és, en
clicar-hi ho diu.

### Posar-hi capes

El plànol de la portada pot ensenyar més coses que les unitats: equipaments, zones de risc,
protecció de ribera, aparcaments, el que tinguis en GeoJSON. Cada capa és una fila de la pestanya
**`capes`** del full i un fitxer a `data/`. Dos passos:

1. Puja el GeoJSON a `data/` del repositori (arrossegant-lo des del web de GitHub). Ha d'estar en
   **graus, EPSG:4326** —el que treu qualsevol SIG quan li demanes «GeoJSON»—; si ve en
   coordenades del cadastre, el build s'atura i t'ho diu.
2. Afegeix una fila a `capes`:

| Columna | Què hi va |
|---|---|
| `id_capa` | Un nom curt sense accents ni espais: `equipaments`, `inundable`. Ha de ser únic |
| `nom_public` | Com surt al selector: «Equipaments», «Zones inundables» |
| `fitxer` | El camí dins del repositori: `data/equipaments.geojson` |
| `ordre` | Més petit que 10, es dibuixa **sota** les unitats; més gran, **a sobre**. Les unitats són el 10 |
| `color` | En hexadecimal de sis xifres: `#8C4526`. El farciment surt translúcid tot sol |
| `per_defecte` | `SÍ` si ha de sortir encesa la primera vegada. La tria de cadascú es recorda al seu navegador |
| `clicable` | `SÍ` perquè, en clicar-hi, surti un quadre amb les dades d'aquella forma. `NO` per a capes de fons |
| `font` | D'on surt. Es veu al peu del quadre de dades |
| `visible` | `NO` l'apaga sense haver d'esborrar la fila |
| `etiquetes` | `SÍ` escriu el nom de cada forma quan t'hi acostes; `lluny` també de lluny (la toponímia) |
| `cerca` | Els camps que busca el cercador, separats per `;` (buit: la capa no es busca) |
| `ordre_menu` | La posició al selector de capes (1, 2, 3…), independent de l'ordre de dibuix. Les unitats sempre surten primer |
| `amb_capa` | Si s'omple (`parcelles;edificis`), la capa **no surt al selector** i es veu quan alguna d'aquestes és encesa. Així van els codis cadastrals |

La fila `unitats` ja hi és i no s'ha de tocar: les unitats les dibuixa el build pel seu compte.

Funciona amb polígons (també amb forats), línies i punts, i amb les versions múltiples de cada un.
De cada forma se'n guarda el nom —el camp `nom`, `name`, `NOM`, `nom_public`, `etiqueta` o
`descripcio`, el primer que hi trobi— i fins a vuit camps més per ensenyar-los en clicar-hi. La
geometria se simplifica a 2 m, que al plànol no es nota i estalvia molt de pes; el build et diu
quant ocupa cada capa.

Si una capa no es pot llegir —el fitxer no hi és, o ve en un altre sistema de coordenades— **el
build s'atura i no es publica res**. És a posta: val més quedar-se amb la web d'ahir que publicar-ne
una de mig trencada. El missatge diu quina capa és i què li passa.

### La taula de treball: `public/recintes.html`

`R0184` no diu res mirant-lo, i per això el build genera **`public/recintes.html`**, que és una
eina de manteniment i no forma part de la web pública (va amb `noindex` i cap enllaç no hi porta).

Té tres columnes. A l'esquerra, **dues llistes**: la de *recintes* —sense unitat, per revisar,
revisats o tots— i la d'*unitats* —les que no quadren, les que no tenen cap recinte, o totes—,
amb cercador. Al mig, **el plànol** amb l'ortofoto: taronja el que no té unitat, verd el que sí,
i destacat el que tens triat. A la dreta, **la fitxa**: totes les dades del recinte tal com són
al CSV, els seus vincles, i quan hi ha unitat oberta la seva classificació, superfície, claus,
els recintes que té amb el compte de si sumen, i **el plànol de la fitxa**, que és el que de debò
et diu quina forma té la unitat. Si en té dues, hi ha un botó per volum.

Tot està lligat: cliques una unitat i el plànol hi va i te la pinta sencera; cliques un dels seus
recintes i t'hi acostes; cliques un recinte del plànol i te'n surt la unitat.

**El vincle va als dos sentits.** Des d'un recinte pots afegir-hi unitats i treure-n'hi; des d'una
unitat pots afegir-hi recintes —buscant-los, o clicant-los directament al plànol— i treure-n'hi.
Cada vincle de la llista porta la seva creu per desfer-lo.

**Res no s'assigna fins que ho confirmes.** Triar una unitat només la proposa: surt un quadre que
diu què passaria —«R0029 a Cabeca? la unitat quedaria amb 175.111 dels 174.827 m² de la fitxa ✓»—
i fins que no pitges *Assignar* no es toca res. Si el recinte ja és d'alguna unitat, o la unitat
ja té recintes, el quadre els llista **amb una casella cadascun**: desmarca només els que vulguis
treure i deixa marcats els que es queden. Així afegir un segon recinte a una unitat i moure'l
d'una unitat a una altra són la mateixa operació, i la diferència és una casella.

En pitjar *Assignar* el vincle es fa i la caixa de cerca es queda oberta i buida, dient «assignar-hi
una altra unitat»: no arrossega res de l'anterior i queda a punt per al següent.

**Revisat.** Les assignacions que va proposar el guió del plànol pel nom escrit a dins surten com
a `proposta`; les que confirmes tu passen a `revisat`. El filtre *Per revisar* és, literalment, la
llista del que et queda per mirar. La columna del CSV és `assignat_per`, i el guió del plànol nou
no torna a tocar mai una fila revisada.

**Desar.** A dalt a la dreta hi ha el compte de canvis pendents i el botó **Desar al repositori**.
Escriu `data/recintes.csv` a GitHub amb l'API de continguts: llegeix el fitxer que hi ha ara,
hi canvia només les files que has tocat —i només les columnes `id_ua` i `assignat_per`— i el torna
a pujar en **un sol commit per tanda**. No cal desar després de cada assignació: fes-ne les que
vulguis i desa un cop.

El primer cop et demanarà el **repositori**, la **branca** i un **token**. Fes-te'n un de
*fine-grained* a GitHub (Settings → Developer settings → Personal access tokens → Fine-grained),
limitat **només a aquest repositori**, amb el permís **Contents: read and write**. Queda desat al
teu navegador i no surt d'aquí: la pàgina parla directament amb GitHub. Si el token caduca o el
canvies, la rodeta del costat del botó el torna a demanar.

**El que assignes es desa al navegador** (`localStorage`) mentre no ho hagis desat al repositori,
o sigui que tancar la pestanya per error no s'emporta la feina. Quan el commit ha anat bé, això
passa a ser el nou punt de partida i el compte de pendents torna a zero.

**Una unitat pot tenir més d'un recinte**, i no és cap raresa: n'hi ha 24, i Molina en té sis. I
un recinte pot ser de més d'una unitat, quan el cadastre dibuixa d'una peça el que el pla separa:
per això `id_ua` és una llista amb `;`. Per això la pàgina no diu si una unitat «ja té recinte» —que no vol dir res—
sinó **si els que té sumen la superfície que diu la fitxa**: «6 recintes · li falten 7.381 m²».
Quan el recinte que tens obert és justament el que faria quadrar una unitat, la seva fila surt
marcada.

Aquesta comparació és també la manera de trobar els recintes mal repartits. Per exemple R0029,
que fa 103.440 m² i porta escrits dos noms a dins: amb ell, Cabeca passa de 71.670 a 175.111 m²
contra els 174.827 que diu la fitxa, o sigui que és seu, i el nom de «Costes 1» que hi ha a dins
és una etiqueta amb línia de guia que hi ha caigut a sobre.

Enganxa al full **només les files que no diguin IGUAL**, omple l'`id_ua` de les noves i posa-hi
`assignat_per = revisat`. El guió no toca mai una fila revisada, i els identificadors es mantenen
perquè aparella per lloc i superfície, no per ordre.

El sistema de coordenades: el cadastre va en NTF (Paris) / Lambert Sud, `EPSG:27563`. El GeoJSON
surt en graus (`EPSG:4326`), que és el que demana el format, i la geometria del navegador en Web
Mercator (`EPSG:3857`), que és el dels mosaics de fons.

**Una cosa que diu el guió cada vegada:** al DWG d'avui hi ha **nou recintes dibuixats dues
vegades**, un damunt de l'altre. No fan mal, però val la pena dir-ho a qui manté el dibuix.

### Els noms del plànol

Una unitat té **un nom i prou**. Si dins d'un recinte hi cauen quaranta noms no vol dir que en
tingui quaranta: vol dir que aquell dibuix se'ls empassa. Per això les etiquetes es reparteixen de
manera **exclusiva**: cada nom va a un sol recinte i cada recinte porta un sol nom. Guanya qui el
té a dins i és més petit, i després qui el té més a prop.

Abans d'això cal reconèixer quines etiquetes són noms d'unitat: els noms llargs es dibuixen en
dues o tres línies i cada línia és un text a part —«Torrents de l'Obac» + «2»—, i a la capa hi ha
text que no és cap unitat, sobretot noms de riu. De 616 textos en surten 568 etiquetes bones.

El resultat és que **429 dels 439 recintes porten el nom de la seva unitat**, i això fa la feina
d'assignar gairebé automàtica: amb els noms repartits bé, dels 32 recintes sense unitat en queden
dos.

A la taula de treball es poden veure **les etiquetes tal com són al DWG**, amb el botó *Etiquetes
del DWG*: un punt allà on el delineant va escriure el nom. És el senyal més directe que hi ha, i
ensenya de seguida quan una etiqueta ha caigut damunt del recinte del veí.

**Recintes dibuixats dues vegades.** Al DWG n'hi ha nou, un damunt de l'altre. Si es fessin servir
tots dos, la unitat comptaria la seva superfície el doble i semblaria que no quadra —passava a
Moixa, Pastoressos Alts, Prat del Salt i Pardines 2. El guió els marca amb `estat = duplicat`: no
s'esborren, però ni es dibuixen ni compten.

### Les capes del cadastre del Comú

Parcel·les, edificis, codis cadastrals, discrepàncies territorials, la concessió de Saetde, la
Solana d'Andorra i les zones de dipòsit temporal de materials són una **còpia** de les capes del
visor de cadastre del Comú (https://www.comuencamp.ad/serveis/cadastre/cadastre). Viuen a
`data/cadastre/` i cada una té la seva fila a la pestanya `capes`.

No hi ha cap connexió amb el visor: la web publica la còpia. Quan vulguis comprovar si el cadastre
ha canviat (o demanar-ho a Claude):

```bash
node scripts/cadastre-comu.mjs --prova   # diu què ha canviat, sense escriure res
node scripts/cadastre-comu.mjs           # actualitza data/cadastre/
```

El guió obre el visor com un navegador, n'agafa l'adreça actual de cada capa, la descarrega i en
desa només els camps útils (cap dada personal). Compara cada element amb la còpia anterior
(`data/cadastre/estat.json`) i deixa a `sortida/cadastre-canvis.md` els nous, els trets i els
modificats de cada capa. Cal Playwright amb Chromium.

La geometria de cada capa la parteix el build en `public/capes/<id>.json`, que la pàgina només
baixa quan algú encén la capa: les parcel·les soles pesen més que tota la resta de la web. Una
capa de punts amb `etiquetes = SÍ` (els codis cadastrals) es dibuixa com a text, i només de prop.

### La toponímia

`data/toponims.geojson` són els 93 noms de lloc del plànol de toponímia del Comú (PDF al Drive,
`POUPE 2019/toponimia-encamp.pdf`). Al PDF els noms són dibuixos de lletres, no text: es van
llegir amb OCR i revisar a mà, i el plànol es va situar fent coincidir el límit de la parròquia
que hi surt dibuixat amb el del cadastre (diferència mitjana d'1,8 m). Si un nom és incorrecte,
es corregeix directament al fitxer. A la pestanya `capes`, `etiquetes = lluny` fa que es llegeixin
des de tota la parròquia (els codis, `SÍ`, només de prop), i `cerca = nom` els posa al cercador.

### Més capes

La pestanya `capes` diu quines capes es dibuixen: nom, fitxer, color i si surt encesa. Afegir-ne
una és deixar el GeoJSON a `data/` i escriure-hi la fila. El DWG ja en porta tres que no publiquem
i que gairebé no pesen —sòl privat en SNU per risc (143 recintes), protecció 15 m (27) i sòl
comunal (3)— i les parcel·les del cadastre (4.432), que són l'única que pesa de debò: 188 KB
contra els 84 KB de totes les unitats juntes.

### El mapa de fons

Es tria amb els botons de dalt a l'esquerra: *Ortofoto* (World Imagery d'Esri), *Mapa*
(OpenStreetMap) o *Cap*. Tots dos són gratuïts i només demanen que se'n digui la procedència, cosa
que la pàgina fa a sota dels botons. Per canviar de proveïdor n'hi ha prou amb tocar l'objecte
`FONS` de `src/index.html`; si algun dia es vol Google Maps, cal una clau de l'API amb facturació
activada i fer servir el seu SDK, perquè les seves condicions no permeten agafar-ne els mosaics
pel seu compte.

## Unitats amb més d'una fitxa

Una mateixa unitat pot sortir a dos volums del pla: el de la vall (o el dels Cortals, o el del
Pas de la Casa, o el de sòl urbanitzable) i el de sòl no urbanitzable. Quan passa, la unitat té
**dues fitxes amb dues classificacions**, dues superfícies, dos plànols i dos jocs de paràmetres.
Passa a 91 de les 405: per exemple Arenal (SUBLE de 36.848 m² al volum VI i SNUBLE de 104 m² al
VII), Nanta Alta 1 o Ajustants de Dalt 2.

Fins ara la web només n'ensenyava una i l'altra quedava amagada. Ara cada unitat guarda una
llista de **parts**, una per volum, i la fitxa comença amb un grup de botons per triar-ne una:
canviar de part canvia la classificació, la superfície, la clau, el plànol, el resum, els avisos
i tots els punts de la norma. Mentre no se'n triï cap val la primera, que és sempre la urbana
(la de sòl no urbanitzable va l'última). Els filtres de zona i subzona es buiden en canviar de
part, perquè les zones d'una no són les de l'altra.

Al plànol, cada part es reparteix pel seu compte: es busca el recinte que fa la superfície
d'aquella fitxa, no la de la unitat sencera. Això n'ha arreglat unes quantes que abans anaven a
parar al recinte del veí (Ajustants de Dalt 2, per exemple, és exactament el recinte de 4.423 m²).

Si una unitat de dues parts no diu la superfície d'una d'elles, aquella part es queda sense
superfície en comptes d'heretar la de la unitat sencera: repetir-la a totes dues enganyava el
lector i feia que el plànol la comptés dos cops.

La **classificació** de cada part surt de la seva fitxa (`Parametres.classificacio`). Si aquella
fila no la diu, es mira la fila de la pestanya `UA` d'aquell volum, si n'hi ha; i si tampoc, el
volum decideix: el VII és, per definició, sòl no urbanitzable. Abans en aquest cas s'heretava la
classificació de la unitat, i una part de sòl no urbanitzable sortia com a urbanitzable (passava a
Boixader i a Envalira de Dalt 3).

Cada part porta el seu **tipus de fitxa**, tret de la fitxa i no de la unitat: Salitar és «UA per
subzona» a la part urbana i «àrea diferenciada» a la de sòl no urbanitzable.

A la pestanya `UA` del full, un parell d'unitats (Salitar, Lloset 2) tenen **una fila per volum**
en comptes d'una de sola. No són duplicats: són la mateixa unitat amb dues qualificacions. Com que
les parts surten de les pestanyes `Fitxes` i `Parametres`, el build es queda una fila per unitat
—la urbana, que és la que porta el nom que encapçala la fitxa— i les parts hi són igualment.

## Claus amb més d'un tipus

Alguna clau del pla no és una sola cosa. La subzona 11, per exemple, en són dues: la **11-A**
(unihabitatge i hotels) i la **11B** (hotels de natura), totes dues a l'article 78. Les fitxes
urbanístiques, però, diuen «Clau 11» a seques, i la web no pot endevinar quina toca.

La solució viu al full, no al codi: a `claus_public` cada tipus té la seva fila amb la columna
**`clau_mare`** apuntant a la clau que surt a la fitxa, i els valors de `valors_public` van a la
clau concreta (`11A`, `11B`), no a la mare. Quan una unitat porta una clau amb tipus, la pàgina hi
posa un grup de botons perquè l'usuari triï; mentre no en triï cap val el primer.

Funciona igual per a qualsevol altra clau: n'hi ha prou amb omplir `clau_mare`. Ara ho aprofiten
la subzona 11 i les unitats la fitxa de les quals diu «Subzona 5», «7» o «8» sense concretar-ne la
lletra.

## La pàgina «Qui regula què»

`src/esquema.html` és una segona pàgina, independent de la consulta per unitats: explica **quin
nivell del pla decideix cada paràmetre**. Hi ha quatre nivells —la fitxa de la unitat, la subzona
(articles 67–80), la zona (61–66) i les normes genèriques del volum II— i la gràcia és que el
nivell concret sovint no dona el valor sinó que hi remet: l'article 67.h envia les alçades a la
fitxa i el 67.i envia la manera de mesurar-les a l'article 30.

La pàgina es filtra per nivell i per text, i cada fila s'obre amb **el text de la norma**. Els
articles de zona i subzona no s'hi mostren tal com surten —hi encabeixen els divuit paràmetres en
un sol apartat inacabable—, sinó partits per lletra a partir de `Claus_parametres`, que és com es
llegeixen de veritat.

El build els incrusta sols: llegeix `src/esquema.html`, en treu els `Article NN` que cita i hi posa
el text de `Normativa_apartats` i els paràmetres de `Claus_parametres`. Afegir una fila nova a la
taula és tocar l'array `FILES` del final del fitxer; si cita un article que abans no hi era, el text
hi apareix tot sol al següent build.

La correspondència entre paràmetre i nivell és lectura de la norma, no un camp del full: si en
canvia alguna, es corregeix a `FILES`.

## Com es fa un canvi

> **Quan surt una modificació al BOPA, segueix [`NOVA-MODIFICACIO.md`](NOVA-MODIFICACIO.md)**:
> és la llista pas a pas, des del Drive fins a la publicació.

| Cas | Què toques |
|---|---|
| **Unitat nova** | Fila a `unitats` · fila a `documents` · fila a `fitxes` (vigent = SÍ) · el plànol al Drive i el seu id a la fitxa · el recinte, a `recintes.html`, quan arribi el plànol · una línia a `canvis` |
| **Modificació (M05…)** | La fitxa d'ara: `vigent = NO` i `vigent_fins_a` · fila nova a `fitxes` · document i plànol nous |
| **Unitat derogada** | A `unitats`, `estat = derogada` · totes les seves fitxes a `vigent = NO` · treure-li els recintes a `recintes.html` |
| **Canvi de clau o d'article** | Còpia de la fila vella al final amb `vigent = NO` i `vigent_fins_a`; a l'original, el text nou i la `modificacio`; els textos planers tornen a `revisat = NO` (mira el pas 4 de [`NOVA-MODIFICACIO.md`](NOVA-MODIFICACIO.md)) |
| **Capa nova al plànol** | El GeoJSON a `data/` i una fila a `capes` (mira «Posar-hi capes») |

Sense el pas del recinte, una unitat nova ja funciona: surt al cercador i té fitxa; només no es
pinta al plànol.

## La migració del full vell

`scripts/migra-full.py` munta el full nou a partir del vell. No reescriu cap dada a mà i es pot
tornar a executar tantes vegades com calgui:

```bash
pip install openpyxl
python scripts/migra-full.py poupe_full.json contingut.xlsx data/recintes.csv nou/
```

En surten els CSV i un `POUPE_full_nou.xlsx` per importar a Google Sheets. El que fa, pestanya
per pestanya, és al capdamunt del guió.

Comprovat: generant el `data.json` amb el full vell i amb el nou, les 403 unitats surten idèntiques
tret de dos codis de clau que abans s'escrivien en majúscula («ÉA» contra «éa»), que són soroll de
l'extracció i no afecten res.

## Què queda per fer

- **Cerca per referència cadastral.** La pestanya `Cadastre` del full de dades encara és buida.
- **Revisar els textos planers.** A `valors_public` i `claus_public` la majoria de files encara
  tenen `revisat = NO`: són redaccions fetes llegint la norma, però sense validar una per una.
  Cada frase corregida es propaga a totes les unitats que fan servir aquella clau.

## urbacad.ad (Cloudflare)

La mateixa web es publica també a **urbacad.ad**, amb Encamp a `urbacad.ad/encamp` i una portada
per a totes les parròquies. `npm run build:cf` la genera a `dist/`:

1. `build-data.mjs` amb `SITE_URL=https://urbacad.ad/encamp`: totes les pàgines porten
   `<base href="/encamp/">` i els enllaços canònics a urbacad.ad. Els enllaços interns són
   relatius, i la SPA treu i posa el prefix (`BASE`) a l'adreça.
2. `scripts/cloudflare.mjs` copia `public/` a `dist/encamp/`, hi posa la marca d'Urbacad
   (`static/urbacad/`), escriu la portada, el 404, el sitemap, el robots.txt, `_redirects`
   (les adreces antigues de les unitats) i `_headers`.

Cloudflare (Workers Builds, connectat a GitHub) executa `npm run build:cf` i `npx wrangler deploy`
amb `wrangler.jsonc`. Cloudflare no serveix fitxers de més de 25 MiB: els que en passen es
deixen fora i `_redirects` els envia a la còpia de poupencamp.site.

### Administració (`urbacad.ad/admin/`)

Les eines internes (recintes d'Encamp, revisió i encaix de Canillo) són a `/admin/`, protegit amb
**Cloudflare Access** (Zero Trust, pla Free): aplicació «Urbacad · administració» sobre
`urbacad.ad/admin`, entrada amb codi per correu i **2FA amb una app d'autenticació** (TOTP), i una
política que només deixa passar el correu de l'administrador.

Per desar, les pàgines criden `/admin/api/fitxer` (GET per llegir, PUT per escriure), que atén
`src/worker.mjs`: torna a validar el testimoni d'Access (signatura, emissor, audiència i caducitat),
només accepta escriptures des de la mateixa web i només els fitxers de la seva llista
(`data/recintes.csv`, `data/canillo/revisio.json`, `data/canillo/encaix.json`). Escriu a GitHub
amb el secret **`GITHUB_TOKEN`** del worker `urbacad` (un token *fine-grained* limitat a aquest
repositori amb *Contents: read and write*), que es posa al panell de Cloudflare: Workers →
urbacad → Configuració → Variables i secrets. Cada desament és un commit a `main`, i Workers Builds
torna a publicar la web.

## Cadastre de les altres parròquies

- **Ordino i La Massana:** `node scripts/cadastre-comu.mjs ordino` (o `massana`). Fan servir el mateix
  visor de Tecnogeo que Encamp; les capes es desen a `data/<parròquia>/cadastre/`. Els informes PDF
  de cada parcel·la i edifici segueixen el patró
  `https://tecnogeows-documents.s3.amazonaws.com/storage-<parròquia>-ad/{parcel|edif}/<codi>.pdf`.
- **Andorra la Vella:** `node scripts/cadastre-arcgis.mjs`, del servei ArcGIS obert del Comú
  (sit.andorralavella.ad). Les observacions no es copien: sovint porten noms de propietaris.
  L'informe cadastral d'aquest Comú es genera al moment des del seu visor; no té adreça fixa.

## Canillo (urbacad.ad/canillo)

El POUP de Canillo (POUPC) no ve d'un full de càlcul sinó directament del BOPA: la modificació 5
(BOPA núm. 33, 1 d'abril del 2026) és un text refós amb tot el pla. Tot surt d'aquest PDF:

| Guió | Què fa | Escriu |
|---|---|---|
| `scripts/canillo/fitxes.py` | parteix les 251 fitxes (PA, SUC, SUNC, SUBLE) en apartats | `norma/canillo/fitxes.json` |
| `scripts/canillo/normes.py` | els 171 articles de les normes, amb apartats | `norma/canillo/articles.json` |
| `scripts/canillo/fulls-a-o7.py`, `georef-o7.py` | situa els plànols al mapa: cada full al plànol O.7 pels codis de parcel·la, i O.7 al món amb les adreces del Govern | `data/canillo/georef.json` |
| `scripts/canillo/georef-bta.py` | afina O.7 → món fent coincidir els contorns d'edifici dels fulls O.4 amb els edificis de la BTA 2019 del Govern (`IDE/bta5c1m2019`, capa 4, `layer='carto_polygons_Canillo'`); mediana d'1,1 m (amb les adreces era de 7 m). Després cal tornar a executar `cadastre.py` i `perimetres.py` | `data/canillo/georef.json` |
| `scripts/canillo/ajust.mjs` + `/admin/canillo/encaix` | correcció fina sobre l'ortofoto d'Esri: a l'eina s'arrosseguen unes quantes UA fins que quadren i es desa `data/canillo/encaix.json`; al build, cada UA encaixada va exactament on s'ha deixat (el seu desplaçament, escala i gir), i les altres i el cadastre es desplacen amb la mitjana dels desplaçaments propers (ponderada per distància, 400 m) | la web |
| `src/canillo-editor.html` → `/admin/canillo/editor` | editor de perímetres: es redibuixa a mà una UA (moure, afegir i treure vèrtexs, peces noves) sobre l'ortofoto, amb el plànol de la fitxa al costat; es desa a `data/canillo/perimetres-manuals.json`, que el build fa servir en lloc del perímetre automàtic (ja en la posició final) | la web |
| `scripts/canillo/perimetres-fitxa.py` | (experimental) perímetre des del plànol vectorial de cada fitxa: georeferència per les etiquetes d'UA comunes amb els fulls O.3/O.4 i ICP; la UA, pel ressaltat o pels límits des de l'etiqueta de la fitxa | — |
| `scripts/canillo/perimetres.py` | el perímetre de cada unitat, omplint des de la seva etiqueta als plànols O.3 i O.4 | `data/canillo/recintes.geojson` |
| `scripts/canillo/cadastre.py` | les parcel·les del plànol O.7 (cadastre a 13/09/2020), amb el seu codi | `data/canillo/cadastre/` |
| `scripts/canillo/actius.py` | el PDF de cada fitxa, el plànol en imatge i el PDF de les normes | `static/canillo/` |

`norma/canillo/claus.json` és escrit a mà: per a cada clau (1, 2, 3, 4, 5.1, 5.2, 6.1, 6.2, 7.1, 7.2),
el text de la norma i la versió planera de cada paràmetre. `scripts/canillo/build.mjs` ho ajunta
tot en la mateixa forma que les dades d'Encamp i genera `dist/canillo/` (el crida `cloudflare.mjs`).

Quan surti una modificació nova del POUPC amb text refós, n'hi ha prou de tornar a passar els guions
amb el PDF nou (i revisar claus.json si canvien les normes de les zones).

## Ordino (urbacad.ad/ordino)

El POUP d'Ordino és la **revisió excepcional** (aprovació definitiva, octubre del 2025), amb la
**1a modificació** (febrer del 2026), que substitueix les fitxes de les UA 14a i 14c. Surt dels PDF
del volum II (*Normes urbanístiques. Fitxes unitats d'actuació*) i de la modificació; el cadastre és
el del Comú d'Ordino (`data/ordino/cadastre/`, `scripts/cadastre-comu.mjs ordino`).

| Guió | Què fa | Escriu |
|---|---|---|
| `scripts/ordino/fitxes.py VOLII.pdf MODIFICACIO.pdf` | llegeix les 171 fitxes (13 PAU, 16 SUNC, 140 SUBLE, 2 SUC) per posició: les pàgines són girades, a dues columnes d'etiqueta i valor, amb la taula de sistemes i zones; la modificació substitueix les fitxes que repeteix | `norma/ordino/fitxes.json` |
| `scripts/ordino/georef.py VOLII.pdf` | situa els plànols índex (pàgines 6–13, 1:5.000) pel parcel·lari dibuixat (blau fosc fi) contra el cadastre del Comú: correlació i ICP (mediana 0,3–0,9 m) | `data/ordino/georef.json` |
| `scripts/ordino/perimetres.py VOLII.pdf MODIFICACIO.pdf norma/ordino/fitxes.json data/ordino/recintes.geojson` | el perímetre de cada UA, des del plànol de qualificació de la seva fitxa, on la unitat és l'única ressaltada amb el límit gruixut: es situa amb les etiquetes dels plànols índex, se'n troba l'escala i la posició pel parcel·lari (ICP amb el cadastre del Comú) i es tanca el contorn ressaltat | `data/ordino/recintes.geojson`, `data/ordino/georef-fitxes.json` |
| `scripts/ordino/actius.py VOLII.pdf MODIFICACIO.pdf` | el PDF de cada fitxa (pàgina de text + plànol en imatge) i el plànol retallat al voltant de la unitat | `static/ordino/fitxes/`, `static/ordino/planols/` |
| `scripts/ordino/apartats.py`, `claus.py`, `planer_claus.py` | correccions dels apartats dels articles; claus de zona (articles 105–121) i la seva versió en llenguatge planer, escrita a mà | `norma/ordino/articles.json`, `norma/ordino/claus.json` |
| `scripts/ordino/modificacions.py`, `figures.py` | la 2a modificació (articles 110, 111, 142 i 148) i la fitxa derogada de la 1a; els croquis de l'annex a l'article que els regula | `norma/ordino/articles.json`, `fitxes.json`, `figures.json` |
| `scripts/ordino/cataleg.py BOPA130.pdf` | el catàleg comunal (article 6 de les seves ordinacions, taula girada): 351 béns amb categoria, nivell, posició i unitat d'actuació | `norma/ordino/cataleg.json` |
| `scripts/ordino/convenis.py BOPA130.pdf` | els 76 convenis de l'annex 2 de la memòria: data, tram, tipus, a favor de qui, finalitat, parcel·les i unitat; sense signants ni noms | `norma/ordino/convenis.json` |
| `scripts/ordino/build.mjs` | la web, amb la mateixa aplicació i les capes del cadastre del Comú (parcel·les, edificis, codis i l'informe de cada element), el catàleg i els convenis; les eines d'administració són les de Canillo | `dist/ordino/`, `/admin/ordino/…` |

**Falta el volum I (normes urbanístiques):** sense el text dels articles no hi ha claus de zona
(ZU1, ZP2…) amb paràmetres ni «Qui regula què». Quan es tingui el PDF, es pot fer com a Canillo
(`normes.py` i un `claus.json`).
