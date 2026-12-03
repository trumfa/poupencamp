# Historial · POUP de la Massana

Una entrada per modificació, de la més nova a la més antiga. Vegeu `../INSTRUCCIONS.md` (procediment B).

## 2026-12-03 · Càrrega inicial: segona revisió, document per a l'aprovació provisional (octubre 2026)
- **No vigent**: és el document en tràmit. Quan es publiqui l'aprovació definitiva al BOPA, s'ha de comparar
  amb aquest text (procediment C) i passar `estat` a buit a `document.json`.
- 222 articles (títols 1 i 2), 30 claus de zona (capítols 6 i 9), 38 figures.
- Errada de numeració del document: el segon «article 186» (entre el 208 i el 209) és `208 bis`.
- 236 fitxes d'unitats d'actuació (74 SUC, 13 SUNC, 149 SUBLE), llegides per OCR de les pàgines escanejades
  (`scripts/massana/fitxes.py`). Les dades dubtoses porten `_revisar`: el percentatge de cessió (l'OCR llegeix
  «154» per «15%»; s'ha deduït) i 4 superfícies totals no llegides (A-18, A-48, A-57, A-58).
- Errades del document original, anotades a la fitxa: AE-048 i AE-108 (els totals no quadren), A-16 (sense
  total), A-33 (repetida en dues pàgines).
- Versió planera automàtica per a 73 dels 148 paràmetres de les claus (els numèrics); la resta, pendent.
- Pendent: plànols d'ordenació (07) i perímetres de les unitats.
