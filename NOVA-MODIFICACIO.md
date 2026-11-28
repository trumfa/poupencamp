# Quan surt una modificació del POUPE

Aquesta guia és per al dia que surt al BOPA una modificació del pla (M05, M06…) i ja no recordes
com es feia. Segueix-la de dalt a baix. Si fas la feina amb Claude, passa-li aquest fitxer i el
paquet del pas 1.

> **Regla d'or:** res no s'esborra. Una fitxa modificada **no s'edita**: se'n fa una de nova, i
> la vella es queda amb `vigent = NO`.

---

## 0. Abans de començar (2 minuts)

- [ ] Al full, pestanya **`config`**, posa la fila `publicar` a **`NO`** (si no hi és, crea-la:
      `clau = publicar`, `valor = NO`).
      Mentre digui NO, la web pública **no canvia**, encara que pugis plànols o altres fitxers
      a GitHub a mitja feina. Pots deixar el full a mitges dies seguits.
- [ ] Fes una còpia del full: *Fitxer → Fes una còpia* → `POUPE_full_nou – còpia abans de M05`.
      Si alguna cosa es torça, en tens una de bona.

## 1. Fer el paquet al Drive

Crea una carpeta per a la modificació, no per volum:

```
POUPE 2019/
└── Modificacions/          ← compartida amb enllaç: la web obre els PDF des d'aquí
    └── M06 – BOPA núm. 123 20270312/
        ├── Decret BOPA M06_Poupe.pdf
        ├── Vol_II_M06_POUPE 2019.pdf            ← si toca les normes
        ├── Rigoder 3_Vol_VI_M06_POUPE 2019.pdf  ← una per fitxa
        ├── Nota M06                             ← BOPA, què toca, quan s'ha publicat
        └── (el plànol nou, en GeoJSON o DWG, si n'hi ha)
```

- [ ] Els PDF de les fitxes, amb el patró de sempre: `Nom_Vol_<volum>_M<nn>_POUPE 2019.pdf`.
      El guió del pas 2 se'n refia per saber de quina unitat i volum és cada una.
- [ ] Tots a la mateixa carpeta, sense subcarpetes.

## 2. Saber què canvia: el guió

Descarrega la carpeta del paquet (al Drive, botó dret → *Baixa*) i:

```bash
python scripts/nova-modificacio.py "<carpeta del paquet>" --mod M06 --bopa 123 --data "12 de març del 2027"
```

Deixa a `sortida/M06/`:

- **`informe.md`**: què canvia, unitat per unitat i article per article, amb el text tret i
  afegit marcat (`[-tret-]` `{+afegit+}`). Avisa de les unitats noves i de les pàgines que són
  només dibuixos (annexos).
- **`documents.csv`, `fitxes_noves.csv`, `fitxes_antigues.csv`**: les files per al full, ja amb
  els identificadors, `vigent`, `substituida_per` i les dates.
- **`apartats.csv`, `claus_parametres.csv`, `articles.csv`**: els canvis de la norma; la columna
  `accio` diu si cada fila s'afegeix al final o en substitueix una.
- **`planols/`**: el plànol de cada fitxa, retallat i en WebP.

- [ ] Llegeix l'informe amb els PDF al costat. El guió no s'inventa res, però l'extracció de
      text no és perfecta: un número que falta o una paraula partida surten com a canvi.
- [ ] Si una modificació ja està entrada, el guió ho diu («ja entrada · coincideix amb el PDF»):
      serveix també per comprovar la feina feta.

Els passos 3 i 4 expliquen què vol dir cada fila, per si ho fas a mà o vols entendre els CSV.

## 3. Fitxes d'unitats

Els identificadors segueixen sempre el mateix patró:
`id_fitxa = <ID_UA>__<VOLUM>__M<nn>` (per exemple `BONS_1__III__M04`).

**Una unitat que es modifica:**

- [ ] `documents`: una fila nova (`DOCnnnn` el següent número lliure; `bopa_num`, `bopa_data`,
      `volum`, `modificacio = M05`, `fase_aprovacio`).
- [ ] `fitxes`: **fila nova** amb el nou `id_fitxa`, `vigent = SÍ`, `vigent_des_de` = data del BOPA
      i les dades de la fitxa nova.
- [ ] `fitxes`: a la fila **vella**, posa `vigent = NO`, `vigent_fins_a` = data del BOPA i
      `substituida_per` = l'id de la fitxa nova. **No esborris res més.**

**Una unitat nova:** com abans, i a més una fila a `unitats` (`estat = vigent`, `visible = SÍ`).

**Una unitat derogada:** a `unitats`, `estat = derogada`; totes les seves fitxes a `vigent = NO`;
i després, a `recintes.html`, treure-li els recintes.

**Plànols de les fitxes:**

- [ ] El guió del pas 2 ja els deixa a `sortida/<mod>/planols/`. Si cal fer-ne un a part:
      ```bash
      python scripts/planol-de-pdf.py "Rigoder 3_Vol_VI_M05_POUPE 2019.pdf" public/planols/RIGODER_3__VI__M05.webp
      ```
      Mira el resultat abans de pujar-lo.
- [ ] Si en tens els PNG, converteix-los a WebP:
      ```bash
      pip install pillow
      python scripts/converteix-planols.py --entrada "<carpeta planols del paquet>" --sortida public/planols
      ```
      (o des de Colab: les instruccions són a la capçalera del guió).
- [ ] Puja **només els `.webp` nous** a `public/planols/` del repositori.

**Les fitxes en PDF:**

- [ ] Copia el PDF de cada fitxa nova a `public/fitxes/`, amb el nom de l'`id_fitxa` del full
      (per exemple `public/fitxes/RIGODER_3__VI__M05.pdf`). La web l'obre des d'allà.
      Si no hi és, la web obre la còpia de Drive (`pdf_drive_id`), així que una fitxa que
      encara no s'ha copiat no queda mai sense enllaç.

## 4. Normes (només si toca el volum II)

Les pestanyes `articles`, `apartats`, `claus` i `claus_parametres` guarden versions, com les
fitxes: el text vell **no se sobreescriu**. Per a cada fila que la modificació canviï:

- [ ] **Copia la fila** i enganxa-la al final de la pestanya. Aquesta còpia és la versió antiga:
      posa-hi `vigent = NO` i `vigent_fins_a` = data del BOPA. No en toquis res més.
- [ ] A la fila **original**, canvia el text pel nou i posa `modificacio` = la nova (`M05`, `M06`…).
      Als `articles`, canvia també `font` i `bopa`.
- [ ] Una fila nova (un apartat o un paràmetre que abans no hi era) va amb `modificacio` = la nova
      i `vigent = SÍ`. Una que es deroga es queda amb `vigent = NO` i prou.

El build només publica les files vigents. Si troba dues files vigents del mateix identificador,
s'atura i et diu quina és. A la fitxa, el paràmetre surt marcat «Modificat per la M05», i en obrir
«El que diu la norma» s'hi veu també la redacció anterior.
- [ ] Si canvien dibuixos de l'annex 04 (les illes de les Bons, per exemple), substitueix les
      pàgines corresponents de `public/annex04/annex 04_illes les bons.pdf`
      (`pdfseparate` + `pdfunite`).
- [ ] Per a cada paràmetre o clau que canviï, posa `revisat = NO` al seu text planer: cal tornar
      a llegir-lo.

## 5. Plànol (només si n'hi ha un de nou)

**Si només hi ha el PDF del BOPA** (el cas de la M05): els plànols d'ordenació del volum VIII
són vectorials i se'n poden treure les unitats que canvien:

```bash
pip install pymupdf opencv-python-headless numpy pyproj
python scripts/recintes-de-pdf.py BOPA.pdf --pagina 21 --unitats "Baronia 1,Rigoder 3,Rigoder 7" --mod M05 --bopa 111 --prova
```

Tria una pàgina on les unitats surtin senceres (no tallades pel marc del full). El guió les situa
al mapa fent coincidir les veïnes que no canvien i diu el residu de cada una i la superfície que
en surt contra la de la fitxa. Si quadra a un 1–2 % i la imatge `sortida/recintes-de-pdf.png`
es veu bé, torna'l a executar sense `--prova`: escriu els recintes nous a `data/` i deixa els
vells amb `estat = retirat`. Després, repassa'ls a `recintes.html`.

**Si hi ha un DWG o un GeoJSON nou:**

- [ ] Segueix «Quan arriba un plànol nou» al README: deixa `data/planol-nou.geojson` al repositori,
      descarrega el resultat de la pestanya *Actions*, puja els quatre fitxers a `data/` i
      **esborra `data/planol-nou.geojson`**.
- [ ] A `recintes.html`, repassa els recintes marcats NOU o CANVIAT i desa.

## 6. Comprovar

- [ ] A GitHub → *Actions* → **Dades** → *Run workflow*. Ha de sortir verd i dir
      l'avís «publicar = NO». Si surt vermell, el missatge diu quina fila
      del full falla (vegeu també «Si el build es queixa» al README).
- [ ] Si vols veure la web abans de publicar-la: a Vercel, l'últim desplegament de la branca de
      treball (*Preview*) ja surt amb les dades noves.
- [ ] Mira dues o tres de les unitats modificades: classificació, superfície, plànol i paràmetres.

## 7. Publicar

- [ ] A `config`, `publicar` → **`SÍ`**.
- [ ] Vercel → *Deployments* → els tres punts de l'últim desplegament de producció → **Redeploy**.
- [ ] Obre la web i comprova una unitat modificada.
- [ ] A la carpeta del paquet al Drive, afegeix a la nota: «Publicat el dd-mm-aaaa».
- [ ] Al full, pestanya `canvis`, una fila: data del BOPA, `modificació`, què canvia i el BOPA.

---

### Si alguna cosa va malament

- **La web ha publicat una cosa trencada:** a Vercel, *Deployments*, tria el desplegament
  d'abans → *Promote to Production*. Torna a la web d'ahir en un minut.
- **He fet malbé el full:** fes servir la còpia del pas 0 (*Fitxer → Historial de versions* també
  serveix).
- **No sé si un canvi és una modificació o una correcció d'errata:** si surt al BOPA, és una
  modificació (fitxa nova). Si és un error d'extracció nostre, es corregeix la fila tal qual.
