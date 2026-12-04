# Historial · POUPEE (Escaldes-Engordany)

El seguiment detallat de cada modificació (què canvia, estat, documents) és a `modificacions.md`.

## 2026-12-03 · Càrrega inicial i consolidació dels articles
- Base: primera revisió del POUPEE (decret del 25-6-2018, BOPA núm. 44 del 18-7-2018): 177 articles (`articles-2018.json`).
- Aplicades als articles les modificacions definitives:
  - **III** (19-8-2019): art. 24.2, 119, 121, 127 i 175 (sencers o per apartats) i nota del croquis 10 bis a l'art. 18;
  - **VIII** (20-3-2023): art. 118 sencer, 25.1, 25.5, 19.3, 121.4.3 i 129.4.3.
- Marcats «en tràmit» (només hi ha l'acord provisional): IV (art. 172), V (art. 19, 117, 118, 119, 127 i 174) i VI (art. 124).

## 2026-12-04 · Fitxes de les unitats d'actuació
- Base: volums IIIa (UA en SUC, 12), IIIb (PA, 12), IIIc (UA en SUNC, 10) i IIId (UA en SUble, 45): 79 fitxes
  (`fitxes-2018.json`), amb dades físiques, dades per al desenvolupament, apartats de text i quadre d'usos.
- Aplicades les modificacions definitives (`fitxes.json`, el text anterior queda a `historial` de cada fitxa):
  - **I** (26-2-2019): UA-SUble-11 (dades, desenvolupament i paràmetres);
  - **II** (4-2-2019, resolucions de la CTU): UA-SUC-01, UA-SUble-10, UA-SUble-04.2 i UA-SUble-45 (només el plànol);
  - **III** (19-8-2019): UA-SUble-21 i UA-SUble-30 (el text no canvia: canvia el plànol), PA-14, UA-SUNC-08,
    UA-SUNC-09, UA-SUble-25, UA-SUble-13 i UA-SUble-08.
- Marcades «en tràmit» per la V modificació (acord provisional): PA-06, PA-14 i UA-SUC-01.
- Pendent: plànols (1–12, modificacions II —clau 5a de l'Hotel Panorama—, III i VII), catàleg (VIII).

## 2026-12-04 · Plànols d'ordenació
- 43 fulls (O.1 a O.12, amb els subfulls O3.x, O4.a–d, O7.x i O8.x): `planols.json` i `planols.md`; imatges reduïdes dels
  fulls d'ordenació a `static/escaldes/planols/` (els PDF originals no es copien).
- La III modificació torna a publicar els fulls sencers O4.a, O4.b, O4.c i O.10: són els vigents. Cada full nou s'ha
  alineat amb el del 2018 i se n'han localitzat i revisat les zones canviades (O4.a, O4.b i O4.c). L'O.10 està
  redibuixat sencer: cal revisar-lo a mà.
- Pendent: annexos de la VII modificació (O.5, O.12 i O.10); comprovar si el full O4.c de la III ja recull la clau 5a de
  l'Hotel Panorama (II modificació); catàleg (VIII).

## 2026-12-04 · Modificacions IV, V, VI, VII (plànols) i IX; X en tràmit
- **IV i V**: el text de la VIII cita l'aprovació definitiva de la V al BOPA núm. 102 del 27-11-2019. S'apliquen amb el
  text de l'acord provisional: art. 172 (IV) i art. 19.2, 117 (4.1 i 4.2), 119.4.1, 127.4.3 i 174.3 (V); l'art. 118 ja el
  recull la VIII. Fitxes: PA-06 i UA-SUC-01 substituïdes, PA-14 suprimit (passa a la UA-SUC-1.3).
- **VI** (vigent per indicació de l'usuari; BOPA definitiu no localitzat): art. 124 i adaptació topogràfica dels art. 122,
  124, 125 i 128.
- **VII**: fulls O.5, O.12 i O.10 substituïts (l'O.10 encadena la III i la VII); comparats amb la versió anterior.
- **IX** (decret del 29-4-2024): límit de la UA-SUble-28 i de la UA-SUC-1.4 (nota a les fitxes).
- **X** (acord provisional del 9-1-2024): suspensió de llicències de nova planta i de planejament derivat fins als
  estudis de capacitat de càrrega: avís general (`document.json`, `estat_tramit`).

## 2026-12-04 · Claus de zona, perímetres i revisió de la VII
- **Claus de zona** (`claus.json`, `scripts/escaldes/claus.py`): 19 claus (1a a 8e) amb els paràmetres de les taules dels
  articles 114-139 ja consolidats i el quadre d'usos de cada zona. Falta la versió planera («pl»).
- **Perímetres** (`data/escaldes/recintes.geojson`, `scripts/escaldes/perimetres.py`): les 79 unitats, tretes del
  plànol O.9 (2018) i situades casant-ne l'ortofoto amb la del Govern (error mitjà ~2 m). Són els límits del 2018: les
  modificacions III, V i IX n'han canviat alguns (UA-SUNC-08 i 09, UA-SUble-25, PA-06, PA-14, UA-SUble-28).
- VII, fulls O.10 i O.12: el full nou està redibuixat (canvia el traç dels límits) i la comparació automàtica no aïlla
  els canvis; el canvi substantiu és el que diu el decret.
- Perímetres refets: base O.9 (2018) i, on coincideixen, les peces dels fulls O4.a, O4.b i O4.c de la III modificació
  (2019, 1:2.500), situats sobre l'O.9 per les etiquetes comunes (error < 0,1 punts). 74 de les 103 peces ja són de 2019.
  Les canvis de la V (PA-06, PA-14) i la IX (UA-SUble-28) no tenen plànol d'ordenació: el perímetre no els recull.
- **Croquis** (`figures/`, `figures.json`, `scripts/escaldes/croquis.py`): els 25 gràfics annexos del 2018 retallats del
  PDF de les normes (OCR del rètol «Croquis NN»), amb el 10 bis, el 19, el 23 i el 24 de la III i l'11 i el 13 de la VI.
  Cada croquis va a l'article que el cita.
- **Catàleg comunal** (`cataleg.json`, `cataleg.md`): 242 elements en 11 classes (monuments, paisatge cultural, zones
  arqueològiques i EPA, conjunts, béns i edificis inventariats, edificis d'interès, itineraris, elements d'interès i
  documentables), amb les dades de les 32 fitxes del capítol 3 (sense l'apartat «Dades d'interès»). VIII: el pont de la
  CG2 passa a Element documentable (el decret en diu «Eli 19», el número de la fitxa; a la llista és l'ELi.22).
