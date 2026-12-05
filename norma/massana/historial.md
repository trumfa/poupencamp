# Historial · POUP de la Massana

Una entrada per modificació, de la més nova a la més antiga. Vegeu `../INSTRUCCIONS.md` (procediment B).

## 2026-12-05 · Fitxes servides per la web, catàleg de béns protegits i validacions
- **Fitxes en PDF** a `static/massana/fitxes/<id>.pdf` (`scripts/massana/fitxes-pdf.py`): les pàgines escanejades a 120 ppp
  (53 MB en total); la web ja no enllaça el Drive. `document.json` porta l'enllaç oficial del Comú (`portal_oficial`,
  https://www.lamassana.ad/portal-poup, el que cita el decret d'aprovació provisional).
- Els plànols de les fitxes AE-069b, AE-171, AE-172 i AE-173 tenien encara el nom antic del codi: reanomenats.
- **Catàleg comunal de béns protegits** (document 10, `cataleg.json`, `scripts/massana/cataleg.py`): 242 béns
  (conjunts, elements arquitectònics, béns arqueològics, socioculturals, naturals i paisatgístics) amb categoria, nivell
  de protecció, quart i pàgina de la fitxa. Les coordenades de les fitxes són en Lambert III Sud (EPSG:27563): 171 béns situats, 115 dins d'una unitat dibuixada.
  A la web: capa «Béns del catàleg» al plànol i llista a cada unitat. No es copien noms de persones (els noms són els
  de les cases i els elements).
- **valida.py**: avisos nous per a codis de fitxa sospitosos d'OCR, desglossaments que no sumen el total i textos que
  comencen amb una paraula tallada.

## 2026-12-05 · Perímetres de les unitats, zones exactes i claus en llenguatge planer
- **Plànol 03 (qualificació del sòl, 1:2.000, 30 fulls escanejats del document 07) situat al mapa** (`data/massana/georef.json`,
  `scripts/massana/georef03.py`): l'escala real és la del text (la barra d'escala dels fulls és errònia) i el gir, 0,52°.
  19 fulls per correlació amb el cadastre del Comú (residu 1–3 m) i 11 per la quadrícula regular dels fulls.
- **Etiquetes de les unitats** llegides als fulls (`data/massana/etiquetes03.json`, `scripts/massana/etiquetes03.py`):
  178 unitats. Al plànol 03 no tots els límits entre unitats veïnes hi són dibuixats, i el perímetre no se'n pot treure.
- **Perímetres** (`data/massana/recintes.geojson`, `scripts/massana/perimetres-fitxa.py`) a partir del plànol de cada
  fitxa, on la unitat surt amb tots els colors i la resta esvaïda: escala del text del plànol, posició per correlació
  amb el mosaic del plànol 03 (o amb el cadastre) i contorn de la zona no esvaïda.
  Resultat: 198 unitats dibuixades (superfície entre 0,7 i 1,4 vegades la de la fitxa, etiqueta del plànol 03 a dins si n'hi ha, i posició segura); 33 amb perímetre dubtós, que no es dibuixen (A-02, A-05, A-13, A-16, A-18, A-25, A-31, A-44, A-47, A-48, AE-093, AE-102a, AN-08, E-009, E-012, E-017, E-022, E-053, E-061, E-070, E-071, E-081, E-099a, E-106, E-116, E-121, E-138, E-157, N-16, N-18, N-19, N-21, N-22); 5 sense perímetre (A-12, E-016, E-072, E-103b, E-158).
- **Zones exactes** de cada unitat (ZR2, ZRD, ZS1, Vp…) del document 06: la web les enllaça amb la seva clau.
- **Claus:** versió planera dels 75 paràmetres de text que faltaven (148/148, `scripts/massana/planer_claus.py`); el
  segon «Sistema d'ordenació» de la ZC és «Alineació de carrer»; «Espais lliures» i «Cossos i elements volats» fan servir
  els noms del vocabulari comú (`../INSTRUCCIONS.md`, secció 7); fora un tros repetit als textos de façanes de ZRB–ZRE.

## 2026-12-05 · BOPA núm. 122 (28-10-2026) i contrast de les fitxes amb el document 06
- **Aprovació provisional** de la 2a revisió: decret del 23-10-2026 (BOPA núm. 122). Comporta la **suspensió necessària
  de llicències** (art. 3; art. 91 i 92 de la LGOTU) en els sectors on canvia el règim urbanístic. Avís a la web.
  La 2a revisió encara no és vigent: el pla vigent és la 1a revisió (2016).
- **Dues modificacions puntuals del pla vigent** (1a revisió), aprovades definitivament el mateix dia (BOPA núm. 122):
  - E-124: de zona residencial (ZR) a zona de serveis (ZS1) i ajust del límit amb la E-125. La 2a revisió ja ho recull
    (el document 06 posa la E-124 en ZS1): no canvia cap fitxa, es posa un avís a E-124 i E-125.
  - N-012: les edificabilitats dels lòbuls 3, 6A, 6B, 6C i 7 tornen a les del 2016. Afecta el pla vigent; les xifres de la
    2a revisió (fitxa N-12 i document 06) no canvien. Avís a la N-12.
- **Document 06** (estudi d'edificabilitat global, text de veritat): `edificabilitat.json` (`scripts/massana/edificabilitat.py`),
  232 unitats amb les zones i els sistemes per clau exacta (ZR2, ZRD, ZS1, Vp…).
- **Contrast de les fitxes** (`scripts/massana/contrasta-06.py`):
  - codis mal llegits per OCR: AE-069Bb → AE-069b, AE-1/1 → AE-171, AE-17/2 → AE-172, AE-17/3 → AE-173;
  - 13 fitxes amb el desglossament corregit amb el 06 (a la fitxa llegida no sumava i el total coincidia): A-06, A-08,
    A-18, A-20, A-27, A-30, A-31, A-33, A-37, A-42, A-43, A-61 i AN-08. El valor llegit queda a `ocr_abans`;
  - 16 fitxes amb una diferència amb el 06 que no es pot resoldre sense mirar l'original (`discrepancia_06`, avís a la web);
  - `quadra` ara exigeix que els sistemes sumin el seu total, que les zones sumin el seu i que tot sumi la superfície;
    no quadren: AE-048, AE-056, AE-102a, AE-108, AN-06, N-12, N-18 i N-21;
  - restes d'OCR: «rea d'…» → «Àrea d'…» i l'etiqueta «BIC /EPA» enganxada al principi del camp.
- `ultim-bopa.json`: BOPA núm. 122 del 28-10-2026.

## 2026-12-03 · Càrrega inicial: segona revisió, document per a l'aprovació provisional (octubre 2026)
- **No vigent**: és el document en tràmit. Quan es publiqui l'aprovació definitiva al BOPA, s'ha de comparar
  amb aquest text (procediment C) i passar `estat` a buit a `document.json`.
- 222 articles (títols 1 i 2), 30 claus de zona (capítols 6 i 9), 38 figures.
- Errada de numeració del document: el segon «article 186» (entre el 208 i el 209) és `208 bis`.
- 236 fitxes d'unitats d'actuació (74 SUC, 13 SUNC, 149 SUBLE), llegides per OCR de les pàgines escanejades
  (`scripts/massana/fitxes.py`). El percentatge de cessió (que l'OCR llegeix «154» per «15%») s'ha comprovat a la
  imatge en totes les fitxes: coincideix (l'E-012a és del 30%; l'N-12 té un guió; l'N-16, «Segons conveni»).
- Omissions i errades del document original, anotades a la fitxa (`nota`): A-16, A-18, A-48, A-57 i A-58 no tenen el
  total de la unitat omplert; als totals de l'AE-048 i l'AE-108 no quadren; l'A-33 surt repetida en dues pàgines.
- Versió planera automàtica per a 73 dels 148 paràmetres de les claus (els numèrics); la resta, pendent.
- Pendent: plànols d'ordenació (07) i perímetres de les unitats.
