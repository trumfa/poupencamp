# Historial · POUP de Canillo (POUPC)

Una entrada per modificació, de la més nova a la més antiga. Vegeu `../INSTRUCCIONS.md` (procediment B).

## 2026-12-04 · Definicions volumètriques, figures i normes
- **Ordinacions de definició volumètrica** (art. 107-108): les 6 publicades del 2023 al 2025 (BOPA núm. 111/2023,
  33/2024, 76/2024, 112/2024, 80/2025 i 111/2025), a `taules/definicio_volumetrica.json`, amb la unitat i les parcel·les,
  sense noms de promotors ni de tècnics. A la web: apartat a la unitat i dada a la finestra de la parcel·la.
- **Figures** (`scripts/canillo/figures.py`): les taules de les pàgines 50 (art. 83) i 88 (art. 115) es retallen
  sense la resta de la pàgina; les figures 13 i 14 passen a l'article 113; totes porten títol.
- **Normes** (`scripts/canillo/normes.py`):
  - els guions de final de línia («bar-restaurant», «construir-se», «assegurar-ne», «sanitari-assistencials») ja no
    deixen un espai;
  - el quadre d'alçades de l'article 113 passa a l'apartat 2 (abans sortia barrejat al final de l'apartat 5).
- **Parcel·lari:** la capa de parcel·les diu que és el plànol O.7 del setembre del 2020.

## 2026-12-04 · Ordinació de la clau 7 i gestió
- **Ordinació del 26-3-2026** de les construccions provisionals en sòl urbanitzable amb clau 7 (BOPA núm. 33 de
  l'1-4-2026), que substitueix la del 14-10-2024 (BOPA núm. 112) i la seva modificació del 17-4-2025:
  `ordinacio-clau-7/` (articles 1-6, quatre disposicions i els 11 croquis), de `scripts/canillo/ordinacio-clau-7.py`.
  - A la web: resum a les unitats SUBLE amb clau 7 i els articles com a font citada.
- **Taules de gestió** (`taules/`, de `scripts/canillo/gestio.py`), amb el format de les d'Encamp i sense noms:
  - `plans_parcials.json`: SUNC F8.4 (aprovat, BOPA núm. 45/2026), SUBLE 39.5 (aprovat, BOPA núm. 107/2026),
    SUBLE 49.2 i SUBLE 136 (en informació pública, BOPA núm. 128 i 130/2026);
  - `gestio.json`: reparcel·lació econòmica de PA-F2.1 i PA-F2.2 (BOPA núm. 86/2026) i conveni de cessió anticipada
    per a vialitat de la parcel·la 1P00041 (BOPA núm. 56/2026; no s'ha pogut lligar a cap unitat);
  - `equivalents.json`: equivalent econòmic de la cessió per m² de sostre (decret del 8-2-2024, BOPA núm. 19), 113
    valors. Les claus són les de la revisió del 2023. PA-F1, PA-F3 i SUC F9 ja no tenen fitxa a la M05.
  - A la web: apartats «Pla parcial», «Reparcel·lació econòmica» i «Equivalent econòmic de la cessió» de cada unitat.

## 2026-12-04 · Modificació 6 en tràmit i correccions
- Font: M06, aprovació provisional (decret del 8-10-2026, BOPA núm. 116 del 14-10-2026). No és definitiva: el text vigent
  continua sent el de la M05.
  - Abast (annex I): marges dels rius; origen de l'alçada en obres provisionals (SUNC i SUBLE, clau 6); aclariments
    (soterranis, murs, cobertes, sistemes d'ordenació, protecció volumètrica, edificis enrunats anteriors al 1950, casc
    antic); ocupació a la clau 1; separacions a la clau 4 i a les claus 6.1 i 6.2 (se suprimeix l'índex d'edificabilitat);
    obres provisionals a la clau 7; 12 fitxes (PA-C2.1, PA-C2.2, PA-R1, SUNC C13, PA-68.2, PA-69, PA-F15, SUC F15,
    SUBLE 92, SUBLE 95, SUBLE 139, SUNC S8).
  - Suspensió necessària de llicències (art. 3 del decret) en els àmbits afectats, fins a l'aprovació definitiva.
  - A la web: avís a la portada de Canillo i a les fitxes afectades o amb les claus 1, 4, 6.1, 6.2, 7.1 i 7.2
    (`document.json`, `estat_tramit`).
- PA-21: la taula de l'original diu 82,43 m² i el text de l'àmbit, 882,43 m²; es fa servir el del text i la fitxa
  ho diu (`superficie_nota`, correcció a `scripts/canillo/fitxes.py`).
- URL de la M05 a `document.json`.

## 2026-12-03 · Càrrega inicial: modificació 5 (text refós)
- Font: M05, BOPA núm. 33 de l'1 d'abril del 2026.
- 171 articles (títols I i II), 10 claus de zona, 251 fitxes d'unitats d'actuació.
- Les modificacions anteriors (M01–M04) ja són dins el text refós: no tenen historial article per article.
