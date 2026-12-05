# Historial · POUP d'Ordino

Una entrada per modificació, de la més nova a la més antiga. Vegeu `../INSTRUCCIONS.md` (procediment B).

## 2026-12-05 · Ordinacions del catàleg i estudi ambiental per unitat
- **Inventari del BOPA núm. 130** (1.981 pàgines), classificat segons `../INSTRUCCIONS.md` (secció 1 bis): vegeu la taula
  del procediment I.
- **Ordinacions del catàleg** (`cataleg-ordinacions/`, `scripts/ordino/cataleg_ordinacions.py`): els 23 articles del
  catàleg comunal (pàgines 1.309–1.323): disposicions generals, nivells de protecció, valors ambientals, rius, boscos,
  paisatge rural, connectors i integració paisatgística. El llistat de l'article 6 remet a `cataleg.json`. A la web,
  «Catàleg, art. N», enllaçats des dels béns de la unitat (art. 7–9), «Medi ambient i paisatge» (art. 13) i «Rius i
  torrents» (art. 15).
- **Estudi ambiental estratègic** (`ambiental.json`, `scripts/ordino/ambiental.py`): no es carrega sencer (no és norma).
  Les fitxes ja en copien les afectacions per unitat; s'hi afegeix el nom dels 33 codis d'hàbitat que citen (annex VII,
  taules 1 i 2) i l'apartat 7, «Integració ambiental», que l'estudi d'impacte ambiental de cada pla parcial ha de recollir.
  La taula d'afectacions ambientals de l'annex 3 (2022) no es guarda: té els codis d'unitat de la revisió anterior.
- **No es guarden** (categoria 4, enllaç al BOPA): memòries, annexos 1, 3 i 4, fitxes individuals dels béns del
  catàleg, la resta de l'EAE, el pla de mobilitat i el document comprensiu.
- **Pendent:** la Llei 9/2003 del patrimoni cultural (amb la Llei 15/2014), que citen les ordinacions del catàleg: falta
  el text consolidat del Portal jurídic.

## 2026-12-05 · Catàleg, convenis i enllaços oficials (tancament de la revisió)
- **Enllaços:** les fonts de `document.json` enllacen al BOPA (núm. 130 del 2025, 46 i 141 del 2026); la còpia del Drive
  queda a `copia_drive`.
- **Catàleg comunal** (`cataleg.json`, `scripts/ordino/cataleg.py`): els 351 béns del llistat de l'article 6 de les
  ordinacions del catàleg (16 BIC, 9 BI, 64 espais de presumpció arqueològica i 262 de l'inventari comunal:
  construccions, arbres singulars, molleres, itineraris…), amb el nivell de protecció. 211 tenen coordenades i 59 són
  dins d'una unitat d'actuació. A la web: capa del plànol i llista a la fitxa de cada unitat.
- **Convenis** (`convenis.json`, `scripts/ordino/convenis.py`): els 76 convenis de l'annex 2 de la memòria (la majoria,
  cessions al Govern per a l'eixample de la CG-3), amb data, tram, tipus, a favor de qui, finalitat i referències
  cadastrals; 45 situats i 34 dins d'una unitat. No es copien els signants ni el text de l'objecte (noms de persones i
  societats). A la web: capa del plànol i apartat a la fitxa de la unitat.

## 2026-12-05 · Versió planera de les claus i apartats corregits
- **Claus** (`scripts/ordino/planer_claus.py`): els 127 paràmetres de les 13 claus amb paràmetres tenen una versió en
  llenguatge planer escrita a partir dels articles 105–121 (abans «pl» eren les primeres frases del text normatiu).
  `scripts/ordino/claus.py` ara hi afegeix els apartats a), b)… que segueixen un paràmetre: les alçades de ZU1, ZU2 i
  ZU3, la parcel·la mínima i les separacions de ZR i la parcel·la mínima de ZP1a, ZP2 i ZP3 quedaven tallades.
- **Apartats** (`scripts/ordino/apartats.py`): les xifres amb punt de milers a començament de línia («2.000 m²»,
  «1.228,66 m²s») es llegien com un apartat nou (articles 118, 120, 121 i taules dels articles 123–125); a l'article 1
  l'apartat «c) Plànols» era enganxat al b).

## 2026-12-05 · Fitxes corregides i croquis de l'annex assignats
- **Fitxes** (`scripts/ordino/fitxes.py`, tornat a passar sobre el volum II i les fitxes de la 1a modificació): 5 taules
  de superfícies tenien zones buides o codis tallats (PAU B, ZU1 i ZU2; SUNC 93; SUBLE 02B, 32A i 89); 128 objectius
  quedaven tallats a la primera línia (p. ex. PAU A). Les files «Cessió de sistemes» i «P-E-A» que sumen el detall es
  marquen `subtotal`. Ara a les 171 fitxes la suma de sistemes i zones és igual a la superfície de l'àmbit.
- **Croquis** (`scripts/ordino/figures.py`, després de `genera.py --figures ordino`): les 28 figures de l'annex
  (pàgines 119–130) eren totes a l'article 275. Ara cada croquis té títol («Croquis N. …») i és a l'article que el
  regula: 1–5, 15 i 16 a l'art. 142 (alçada màxima); 6 i 9 a l'art. 148; 7 i 8 a l'art. 149; 10 a l'art. 163;
  11–13 a l'art. 110; 14 a l'art. 113.

## 2026-12-05 · BOPA oficials, 1a modificació definitiva i 2a modificació
- **BOPA:** revisió excepcional, decret del 3-11-2025 (BOPA núm. 130 del 3-11-2025); 1a modificació, decret del 30-4-2026
  (BOPA núm. 46 del 13-5-2026; aprovació provisional al BOPA núm. 22 del 4-3-2026); 2a modificació, decret del 26-11-2026
  (BOPA núm. 141 del 2-12-2026; aprovació provisional al BOPA núm. 107 del 23-9-2026).
- **1a modificació definitiva:** el text de les normes publicat al BOPA núm. 46 és el mateix que el document de febrer
  que ja teníem (275 articles comparats). Faltava aplicar-ne un punt: les UA 14a i 14b s'uneixen en la 14a i la fitxa
  de la 14b s'elimina. Queda a `fitxes.json` amb `derogada` i la web ja no la publica.
- **2a modificació** (`scripts/ordino/modificacions.py`; text en imatge, transcrit a mà): a les zones ZU1 i ZU2 els
  habitatges unifamiliars poden modificar el terreny natural segons el croquis 5, amb una alçada màxima 3 m més baixa
  (art. 110.7 i 111.7); s'hi afegeixen ZU1 i ZU2 a l'art. 142.8 (amb un paràgraf nou) i a l'art. 148.5. El text anterior
  queda a `historial` de cada article. El croquis 5 també passa a citar ZU1 i ZU2 (la figura no canvia).
- `ultim-bopa.json`: BOPA núm. 141 del 2-12-2026.

## 2026-12-03 · Càrrega inicial: revisió excepcional 2025 + 1a modificació
- Fonts: POUP2025-I (volum I, normes urbanístiques), POUP2025-II (volum II, fitxes), M01 (1a modificació).
- 275 articles, 17 claus de zona, 171 fitxes.
- La 1a modificació substitueix les fitxes de les UA 14a i 14c (ja aplicada a `fitxes.json`).
- Correccions d'extracció: títols enganxats al text als articles 5, 17, 24, 35, 38, 45, 101, 119, 132, 217 i 219
  (els títols bons surten de l'índex del volum I).
