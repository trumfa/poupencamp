# Seguiment de les modificacions del POUPSJL (Sant Julià de Lòria)

## Base i fonts

**Base:** revisió del POUPSJL, aprovada definitivament per l'edicte del 26-11-2015 (BOPA núm. 83 del 9-12-2015).

El decret del 7-7-2021 torna a publicar sencers:
- el text refós de les normes urbanístiques (juliol del 2021);
- els gràfics annexos;
- totes les fitxes de les unitats i polígons d'actuació.

Per això és el text de partida de la consolidació.

Els documents són a la carpeta del Drive «Sant Julià de Lòria». Aquest fitxer és el registre de treball de la consolidació (vegeu
`../INSTRUCCIONS.md`, procediment B).

**Llegenda:**
- ✅ aplicat;
- ⏳ en tràmit (només acord provisional);
- ⚠️ falta document o confirmació.

## Modificacions

| Id | Data i estat | Què canvia | Estat |
|---|---|---|---|
| **M2021** | Decret 7-7-2021 (definitiva, BOPA núm. 87 del 4-8-2021); acord provisional del 24-2-2021 (decret del 12-3-2021, BOPA núm. 33) | Text refós de les normes (art. 1-166), figures 1-19b i totes les fitxes (SUCS-N, SUNC, SUNC-N, SUCS-U, SURB) | ✅ base (`articles-2021.json`, `fitxes.json`, `figures/`) |
| **M2022** | Decret 2-11-2022 (definitiva, BOPA núm. 132 del 9-11-2022); acord provisional del 31-5-2022 (BOPA núm. 68) | Usos de les unitats SUNC-01, SURB-43, SURB-46, SURB-47, SURB-48 i SURB-86 (fitxes noves) | ✅ fitxes |
| **M2023A** | Decret 28-2-2023 (definitiva, BOPA núm. 40 del 22-3-2023); acord provisional del 31-1-2023 (BOPA núm. 17) | Reordenació del front est de la plaça Major. Els 623,75 m² de sostre de la plaça (UC1) es redistribueixen: la meitat (311,88 m²) a la parcel·la de l'Hotel Sol Park (carretera de Fontaneda, zona UC1) i la meitat (918,67 m², pel valor de repercussió més baix) a la SUCS-N-15 (Borda Sabaté, zona CE2) | ✅ nota a la SUCS-N-15 (els plànols del projecte no canvien cap fitxa) |
| **M2023B** | Decret 22-11-2023 (definitiva, BOPA núm. 146 del 29-11-2023); acords provisionals del 4-5-2023 (BOPA núm. 60) i del 20-7-2023 (BOPA núm. 93; errata al núm. 110) | Articles 48, 70, 72, 75, 129 i 134 (text nou), articles nous 167-171 (densitat i usos en alçada, sostenibilitat dels plans parcials, cobertes planes) i 21 fitxes de SURB (divisions i usos) | ✅ articles · ✅ fitxes |
| **M2024** | Decret 20-6-2024 (definitiva, BOPA núm. 72 del 26-6-2024); acord provisional del 15-2-2024 (BOPA núm. 22) | Nova unitat SURB-141 (permuta amb el Comú lligada a la plaça Major) | ✅ fitxa nova |
| **M2025A** | Decret 25-6-2025 (definitiva, BOPA núm. 80 del 2-7-2025); acord provisional del 3-10-2024 (BOPA núm. 106, publicació íntegra al núm. 107) | Catàleg comunal: s'hi afegeixen el conjunt de l'antiga fàbrica de cal Rafeló i la fàbrica de tabacs Reig, i la fàbrica de tabacs CATSA | ✅ `cataleg.json` (catàleg del 2015 per OCR + els dos elements nous, D-1 i D-2) |
| **M2025B** | Decret 25-6-2025 (definitiva, BOPA núm. 80 del 2-7-2025); acord provisional del 30-1-2025 (BOPA núm. 12) | Sòl urbà: parcel·la mínima, densitat, ocupació i edificabilitat per cotes (art. 107, 110, 128, 130, 131 i 135) | ✅ articles (transcrits de l'escanejat: `scripts/sant-julia/sant-julia-2025b.json`) |
| **P2026A** | **Acord provisional** del 23-7-2026 (BOPA núm. 85) | Cessió obligatòria del 10 % al 15 %; places d'aparcament segons l'art. 20 del Reglament de construcció; usos provisionals amb 5.000 m² de terreny lliure (art. 14, 22, 70, 72, 84, 89, 92, 100 i 145) | ⏳ marcat «en tràmit» als articles |
| **P2026B** | **Acord provisional** del 24-9-2026 (BOPA núm. 111) | Ordenació volumètrica OV-1 a OV-4: art. 26 i 43 i nou art. 66 bis | ⏳ marcat «en tràmit» als articles |

## Suspensió de llicències

- **Decret del 30-1-2025 (BOPA núm. 12):** suspèn les llicències de parcel·lació i de noves urbanitzacions d'iniciativa privada
  durant la revisió del POUP. No afecta les llicències d'edificació en sòl urbà ni els equipaments.
- **Pròrroga:** decret del 28-1-2026 (BOPA núm. 7). ⚠️ No és a la carpeta; se'n coneix l'existència pel decret del 23-7-2026.
- **Ampliació:** decret del 23-7-2026 (BOPA núm. 85).
  - Zona 1: no es donen llicències d'habitatge, residencial i hoteler a les zones industrials i comercials.
  - Zona 2: no es donen llicències d'edificació en els terrenys marcats al plànol.

El POUP no canvia: es diu a la web com a avís.

## Plans parcials i actes de gestió

Són a `planejament.json`. Es mostren a la fitxa de la unitat:
- SUNC-01: 2014, 2017, 2018, 2022 i 2023;
- SURB-087: 2020;
- SURB-002A: 2023 i 2024;
- SURB-111: 2025;
- SUCS-U-23B: reparcel·lació del 2015;
- SUCS-U-26D: execució subsidiària del 2021.

## Ordre i criteris

1. Base: el text refós del 2021, perquè ja recull la revisió del 2015 i les modificacions anteriors.
2. Modificacions definitives, per ordre de data:
   - cada article o fitxa substituït guarda el text d'abans a `historial` (articles) o a `abans` (fitxes);
   - quan una fitxa canvia més d'una vegada (SURB-46, -47, -48 i -86 el 2022 i el 2023), val la darrera.
3. Les fitxes són escanejades i es llegeixen per OCR (`scripts/sant-julia/fitxes.py`).
   - A la web s'hi mostra la imatge de la fitxa original, que és la referència.
   - Les errades de lectura es corregeixen a `scripts/sant-julia/fitxes-correccions.json`.
4. No es copien noms de persones (promotors, signants).

## Pendent

- **Perímetres de les unitats al plànol web.** Els plànols d'ordenació del 2015 (BOPA núm. 83, pàgines 110-147) i del 2021
  (BOPA núm. 87, pàgines 350-382) són vectorials, però no porten els codis de les unitats com a text, i per això no es poden
  assignar automàticament. Caldria un fitxer del Comú (SIG/DWG) o fer-ho a mà amb els plànols d'emplaçament de les fitxes.
- Versió planera de la resta de paràmetres de les claus (n'hi ha 15 de fets, a `claus-planer.json`).
