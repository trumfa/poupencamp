# Historial · POUPSJL (Sant Julià de Lòria)

El seguiment detallat de cada modificació (què canvia, estat i documents) és a `modificacions.md`.

## 2026-12-04 · Càrrega inicial

### Normes

- **Base:** text refós de les normes urbanístiques publicat amb el decret del 7-7-2021 (BOPA núm. 87 del 4-8-2021).
  - 166 articles (`articles-2021.json`, de `scripts/sant-julia/normes.py`).
  - Les taules es guarden com un apartat per fila.
- **Modificacions definitives aplicades** (`articles.json`, amb el text anterior a `historial`):
  - **M2023B** (22-11-2023, BOPA núm. 146): articles 48, 70, 72, 75, 129 i 134; articles nous 167 a 171.
  - **M2025B** (25-6-2025, BOPA núm. 80): articles 107, 110, 128, 130, 131 i 135 (sòl urbà).
    - El text és escanejat i s'ha transcrit a `scripts/sant-julia/sant-julia-2025b.json`.
    - De l'article 135 només canvia la subzona UA1.
- **En tràmit** (acords provisionals del 2026):
  - P2026A: articles 14, 22, 70, 72, 84, 89, 92, 100 i 145;
  - P2026B: articles 26 i 43.

### Figures

- Figures 1 a 19b de les normes (`figures/`, de `scripts/sant-julia/figures.py`).

### Fitxes

- Fitxes de les unitats i polígons d'actuació, llegides per OCR (`scripts/sant-julia/fitxes.py`):
  - base: les del decret del 2021;
  - substitucions i fitxes noves: M2022, M2023B i M2024 (SURB-141).
- La imatge de cada fitxa és a `static/sant-julia/planols/` i es mostra a la web com a original.

### Altres

- Plans parcials i actes de gestió de cada unitat: `planejament.json`.
- Suspensió de llicències (2025, prorrogada el 2026 i ampliada el 23-7-2026): avís a la web.

## 2026-12-04 · Catàleg i claus planeres

- **Catàleg comunal del 2015** (document e del POUP, pàgines 504-534 del BOPA núm. 83), llegit per OCR (`scripts/sant-julia/cataleg.py`):
  - els grups A (béns d'interès cultural), B (béns amb entorn de prohibició) i C (béns amb entorn d'avís), amb la protecció de cada grup;
  - les 25 zones arqueològiques;
  - les dades de cada fitxa (adreça, lloc, accés, època, estil i estat).
- **Ampliació del catàleg** (M2025A): les fàbriques de tabac Reig (cal Rafeló) i CATSA.
- **Claus:** versió planera de les 11 claus i de 15 paràmetres principals (`claus-planer.json`).
- **Web:** pàgina `cataleg` de Sant Julià.
