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
└── Modificacions/
    └── M05 – BOPA núm. 123 (12-03-2027)/
        ├── BOPA_123.pdf                         ← el butlletí sencer, tal com surt
        ├── fitxes/  NomUnitat_Vol_III_M05_POUPE 2019.pdf
        ├── planols/ NOM_UNITAT__III__M05.png    ← el nom és l'id de la fitxa (vegeu el pas 3)
        └── dwg/     (si n'hi ha de nou: millor en GeoJSON)
```

- [ ] Els PDF de les fitxes, amb el mateix patró que els d'ara: `Nom_Vol_<volum>_M<nn>_POUPE 2019.pdf`.
- [ ] Copia'ls també a la carpeta del volum (`Vol_III-VII/` o `Vol_I_II_IX_X_XI/`), que és on
      els busca la web pel seu id del Drive.
- [ ] Apunta't en una nota a la mateixa carpeta: número i data del BOPA, quins volums toca i
      quines unitats diu que canvien. Amb això n'hi ha prou per saber de què va.

## 2. Saber què canvia

Una modificació pot tocar tres coses. Marca les que toquin:

- [ ] **Fitxes d'unitats** (volums III a VII): unitats que canvien, que es creen o que es deroguen.
- [ ] **Normes** (volum II: articles, claus, paràmetres de zona i subzona).
- [ ] **Plànol** (recintes nous o redibuixats).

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

- [ ] Si només tens els PDF de les fitxes (el cas normal), treu-ne el plànol directament:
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
