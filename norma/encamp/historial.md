# Historial · POUPE (Encamp)

Fins al desembre del 2026 la normativa d'Encamp era al full de càlcul de Google. Ara és a `taules/` i `web/`, en JSON.
Aquest historial recull les modificacions del POUPE (revisió any 2019) i què se n'ha carregat.

## Modificacions del POUPE

| Id | Aprovació definitiva | BOPA | Què canvia | Estat a les taules |
|---|---|---|---|---|
| M00 | Decret del 28-5-2021 (primera revisió) | núm. 62, 2-6-2021 | Text de partida: normes (Vol II), fitxes (Vol III a VII), catàleg (Vol IX) i plànols (Vol VIII) | ✅ |
| M01 | Decret del 28-10-2022 | núm. 129, 2-11-2022 | 62 fitxes | ✅ |
| M02 | Decret del 28-7-2023 | núm. 96, 2-8-2023 | 17 fitxes | ✅ |
| M03 | Decret de l'1-12-2023 | núm. 147, 6-12-2023 | 4 fitxes | ✅ |
| M04 | Decret del 31-10-2025 | núm. 135, 12-11-2025 | Text sencer del Vol II (normes, annexos 01 a 04) i 28 fitxes | ✅ (l'annex 03, carta de colors, és gràfic i no s'ha transcrit; de les làmines de les illes de l'annex 04 només hi ha les E i F) |
| M05 | Decret del 25-9-2026 | núm. 111, 30-9-2026 | Article 72 (subzona 6); annex 04, làmines Illa E i Illa F; fitxes Baronia 1, Rigoder 3 i Rigoder 7; plànols del Vol VIII | ✅ article 72 i fitxes · ✅ illes E i F (des del 4-12-2026) · ⏳ plànols |
| M06 | Decret del 27-11-2026 | núm. 141, 2-12-2026 | Article 42: aparcaments en obres de reforma o rehabilitació (s'hi afegeix «d'una antiguitat superior a 15 anys») | ✅ (des del 4-12-2026) |

Cada article, apartat o fitxa substituït es conserva a les taules amb `vigent = NO` i `vigent_fins_a`.

## 2026-12-04 · Correccions arran de l'auditoria

- **M06:** article 42 nou (`scripts/encamp/aplica_m05_m06.py`).
- **M05:** illes E i F de l'annex 04. A la Illa E, l'edifici 14 passa de casa a cobert. A la Illa F, l'edifici 21 pot augmentar 3,00 m. Es conserva també la redacció de la M04.
- **`document.json`:** els títols de les fonts M01 i M04 eren erronis (error de `scripts/encamp/norma.py`); corregits.
- **Última actualització:** BOPA núm. 141 del 2-12-2026.

## 2026-12-04 · Planejament derivat, convenis i preus de repercussió

Ho fa `scripts/encamp/afegeix_pp_convenis_preus.py`.

- **`taules/plans_parcials.json` (nova):** els 9 plans parcials aprovats entre el 2023 i el 2026, sense noms de promotors.
  - Casa Areny 1 (només els àmbits 1 i 6 del sector S1), Mirador del Mig 1, Calcinera 3, Aviar 4, Ajustants del Mig,
    Aviar 2, Clos 1, Nanta Alta i Hortal de Vila.
  - A la web, la fitxa de la unitat diu que el pla parcial ja està aprovat, en lloc de l'avís genèric «cal aprovar un pla
    parcial». Si el pla només n'ordena una part (Casa Areny 1), es manté l'avís i s'hi afegeix la nota.
- **`taules/preus_repercussio.json` (nova):** el preu de repercussió del sòl sobre el sostre edificat de 112 unitats en
  SUC i SUCc (decret del 23-9-2022, BOPA núm. 115). Surt a «Quant pots construir».
  - «Pasturessos Alts» no correspon a cap unitat del POUPE vigent.
- **`web/convenis.json`:** 5 convenis nous (CV10 a CV14, 2023-2026), sense noms de les parts privades.
  - El CV10 (eixamplament d'un vial) no diu a quina unitat afecta i no surt a cap fitxa.

## 2026-12-04 · Neteja de l'OCR, estructura i figures

- **Neteja de l'OCR** (`scripts/encamp/neteja_ocr.py`): 348 camps de fitxes i proteccions, sense tocar la redacció.
  - Fitxes: «m7» → «m2», «parcel lació» → «parcel·lació», «Col.legis» → «Col·legis».
  - Fitxes: les etiquetes i l'escala del plànol colades a la descripció, abans de «Veure plànols…».
  - Proteccions: el text de l'índex del volum IX colat a l'adreça.
  - Títols dels articles 20 i 84. El de l'article 73 («Subzona 7(Clau 7)») és així a l'original i no es toca.
- **Estructura dels articles** (`scripts/encamp/estructura.py`, del volum II de la M04):
  - títol, capítol, secció i pàgina de cada article;
  - l'enllaç de cada article apunta al PDF del decret que el publica (M04, M05 o M06), amb la pàgina;
  - **annex 03 (carta de colors)** afegit, amb els 45 colors (codi NCS o RAL).
- **Figures** (`scripts/encamp/figures.py`, 25): annex 01, annex 03 i les làmines de l'annex 04 (les illes E i F, de la M05).
- **Scripts:** `nova-modificacio.py`, `compara-planol-pdf.py` i `recintes-de-pdf.py` llegeixen les taules i ja no el full de càlcul.
- **`valida.py`:** avisa dels patrons d'OCR típics («m7», «parcel l…», «parcel.l…», text d'índex colat, traços de plànol).

## 2026-12-04 · Editor, illes de les Bons i claus planeres

- **Editor de les taules** a `/admin/encamp/editor-taules` (`src/editor-taules.html`):
  - edita els JSON de `taules/` i `web/` i els desa al repositori a través del worker;
  - a les taules de la norma, «Versió nova» conserva la fila d'abans com a no vigent.
- **Annex 04** (`scripts/encamp/illes_bons.py`): les regles per edifici i els estudis volumètrics (EV01 a EV05) de les
  illes A, B, C, D, G, H, I i J, transcrits de les làmines de la M04. Amb les E i F de la M05, l'annex queda sencer.
- **Claus** (`scripts/encamp/planer_claus.py`):
  - versió planera dels 28 paràmetres que no en tenien;
  - el valor de «13 · Apartat 4» duia enganxat el títol VII.
- **«5A/B» a les fitxes:** són dues claus, la 5A i la 5B. `norma.py` ja les separa, com feia la web.
