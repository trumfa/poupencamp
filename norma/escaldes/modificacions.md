# Seguiment de les modificacions del POUPEE (Escaldes-Engordany)

Base: **primera revisió del POUPEE**, aprovada definitivament pel Comú el 25-6-2018 (BOPA núm. 44, del 18-7-2018).
Documents de la carpeta del Drive «Escaldes Engordany» (`incial/`, `Modificació 1` … `Modificació 8`).

Aquest fitxer és el registre de treball de la consolidació (vegeu `../INSTRUCCIONS.md`, procediment B): què
canvia cada modificació, en quin estat és i si ja és aplicada a `articles.json`, `fitxes.json` i als plànols.

Llegenda:
- ✅ aplicat;
- ⏳ pendent d'aplicar;
- ⚠️ falta document o confirmació.

| Mod. | Data i estat | Què canvia | Documents a la carpeta | Estat |
|---|---|---|---|---|
| **I** | Decret 26-2-2019 (definitiva; acord provisional BOPA 66 del 7-11-2018) | Fitxa UA-SUble-11 Étang Salé (dades físiques i de desenvolupament) | Decret (txt) i annexos 1 i 2 (PDF) | ✅ fitxa |
| **II** | Acord del 4-2-2019 (publicació de fitxes modificades per resolucions fermes de la CTU sobre recursos contra el POUPEE) | Fitxes UA-SUC-01, UA-SUble-10, UA-SUble-45 (plànol) i UA-SUble-04.2 (el fitxer «Suble02» és la UA-SUble-04.2); clau 5a de l'Hotel Panorama (plànol) | Acord (PDF) i fitxes (PDF) | ✅ fitxes · ✅ el full O4.c ja té la parcel·la de l'hotel en clau 5a (ubicació confirmada per l'usuari) |
| **III** | Decret 19-8-2019 (definitiva; acord provisional BOPA 13 del 13-2-2019; Govern 10-4-2019, **excepte la modificació «quinzena»**, que cal tornar a aprovar) | Fitxes UA-SUble-21, PA-14, UA-SUNC-08, UA-SUNC-09, UA-SUble-25, UA-SUble-30, UA-SUble-13 i UA-SUble-08; art. 18 (croquis 10 bis), art. 24.2, art. 175, art. 119, 121 i 127; croquis 19, 23 i 24; plànols O4.a, O4.b, O4.c i O.10 (UA-SUC-1.3, 1.5, 1.13, 1.15; fora d'ordenació Hortalets de Ribot 6 i 8) | Decret (txt) i 19 annexos (PDF) | ✅ articles, fitxes i plànols (O4.a, O4.b, O4.c, O.10) · ⏳ croquis 19, 23, 24 |
| **IV** | Acord provisional del 19-8-2019 (BOPA 12-9-2019); **aprovació definitiva al BOPA núm. 102 del 27-11-2019** (la cita la VIII) | Art. 172: amplada dels camins (6 m; 3,25 m en sòl urbà consolidat i clau 1a) | Acord provisional (txt) | ✅ |
| **V** | Acord provisional del 19-8-2019; **aprovació definitiva al BOPA núm. 102 del 27-11-2019** | PA-06 (una parcel·la → UA-SUC-1.5); límits UA-SUC-1.11; art. 117.4.2; art. 118.8.1 i 8.4 (després reescrit per la VIII); art. 174.3; Can Diumenge; art. 19.2, 117.4.1, 119.4.1, 127.4.3; elimina el PA-14 (→ UA-SUC-1.3) | Acord (txt) i annexos 1a, 1b i 2 | ✅ articles i fitxes (plànols: només plànols de fitxa) |
| **VI** | Acord provisional del 25-1-2021; **BOPA de l'aprovació definitiva no localitzat** (vigent segons l'usuari) | Art. 124 (parcel·la mínima, densitat, mancomunitat, superfície edificable, plantes, sòl lliure) i adaptació topogràfica als art. 122, 124, 125 i 128 (la del 121 la reescriu la VIII) | Acord provisional (PDF) | ✅ (croquis 11 i 13 aplicats; l'11 bis i el 12 que cita no venen a l'acord) |
| **VII** | Decret 8-6-2022 (definitiva; amb exclusions de la CTU: cul de sac de la Plana i de Sacalma, escales del Falgueró i del carrer Peces Caldes, avinguda de les Escoles) | Plànols O.5 (sistema viari), O.12 (resum) i O.10 (fora d'ordenació: av. del Pessebre 1 i 1b) | Decret (txt) i annexos 1, 2 i 3 | ✅ |
| **VIII** | Decret 20-3-2023 (definitiva; acord provisional 1-8-2022) | Art. 118 (Clot d'Emprivat, clau 2b, gran part del text), art. 25.1 i 25.5, art. 19.3, art. 121 i art. 129; catàleg: Pont de la CG2 passa d'Eli 19 a Edoc | Decret (txt, amb el text nou) i annexos 1 i 2 (PDF) | ✅ articles i catàleg (el pont de la CG2, «Eli 19» al decret i ELi.22 a la llista, passa a Element documentable) |
| **IX** | Decret 29-4-2024 (definitiva, BOPA núm. 51 del 2-5-2024) | Límit de la UA-SUble-28 amb la parcel·la que l'origina: uns terrenys de vialitat de la UA-SUC-1.4 passen a la UA-SUble-28 | Decret (PDF) i plànol de l'annex 1 | ✅ (nota a les fitxes) |
| **X** | **Acord provisional** 9-1-2024 (BOPA núm. 3) | Disposició addicional: suspèn plans parcials, parcel·lacions, urbanitzacions i edificacions de nova planta fins als estudis de capacitat de càrrega (Llei 32/2022) | Decret (PDF) | ⚠️ només acord provisional (no hi ha BOPA de l'aprovació definitiva): suspèn la petició de llicències, el POUPEE no canvia; es diu a la web |

## Ordre i criteris de la consolidació
1. Es carrega el text del 2018 (`articles-2018.json`, fitxes 03A–03D, plànols d'ordenació 1–12).
2. S'apliquen les modificacions **definitives**, per ordre: I, II, III, VII, VIII.
   - Cada article o fitxa modificat guarda a `historial` el text d'abans.
   - Quan un text ha canviat més d'una vegada (art. 118, 119, 121, 127), val el de la darrera modificació.
3. Les modificacions IV, V i VI només s'aplicaran quan se'n tingui l'aprovació definitiva (BOPA), que pot diferir
   de l'acord provisional. Mentrestant, a la web es mostren com a «modificació en tràmit» al costat de l'article.
4. **Plànols finals:** per a cada full d'ordenació es guarda quines modificacions el toquen (O4.a, O4.b, O4.c, O.5,
   O.10, O.12) i es fa el plànol consolidat superposant les zones modificades sobre el del 2018. Cada canvi es
   revisa visualment abans de donar-lo per bo.
5. No es copien noms de particulars que surten als acords (recursos, al·legacions).

## Plànols
El joc consolidat és a `planols.md` / `planols.json`. Els annexos de plànols són fulls sencers: el vigent és el de la darrera
modificació definitiva. Els fulls O4.a, O4.b i O4.c de la III s'han comparat automàticament amb els del 2018 i se n'han
revisat les zones canviades. L'O.10 de la III està redibuixat sencer; el vigent és el de la VII, comparat amb el de la III.

## Altres documents de la carpeta
- Decret del 19-10-2023 de valors unitaris tipus del sòl (valors de cessió per unitat d'actuació): servirà per a la fase de tributs.
- Edictes del Pla especial de la UA-SUble-28 (2023 i 2024) i del desenvolupament de la UA-SUble-04.2 per pla especial (2023-2024):
  planejament derivat, no modifiquen el POUPEE.

## Pendent
- VI modificació: el BOPA de l'aprovació definitiva, si es troba.
- Croquis 11 bis i 12 de la VI (l'acord només porta l'11 i el 13).
