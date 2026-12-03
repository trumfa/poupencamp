# Pla: la norma urbanística de totes les parròquies, ordenada i consultable

Objectiu: tenir la normativa de cada POUP **consolidada, estructurada i indexada** en un sol repositori de
dades, que serveixi alhora per a la web, per fer consultes (també des d'un assistent, via MCP) i, més endavant,
per comparar parròquies i afegir-hi altres matèries (tributs, etc.).

Punt de partida: ja tenim extrets a `data/` els articles i paràmetres d'Encamp (POUPE), Canillo (POUPC refós) i
Ordino (POUP 2025): articles, claus/zones, fitxes de les unitats d'actuació. Cada parròquia té el seu format.

## Fase 0 · Web unificada (fet)
- Portada amb el plànol d'Andorra i transició cap al plànol de cada parròquia.
- Menú global (Inici · Parròquies · Contacte) a totes les pàgines.
- Formulari de contacte que arriba per correu.

## Fase 1 · Un model de dades comú per a la norma
Definir un esquema únic (JSON + JSON Schema) per a qualsevol POUP:
- **Document**: parròquia, pla, versió, data i número del BOPA, modificacions incorporades, vigència.
- **Estructura**: títol › capítol › secció › article › apartat, amb identificadors estables
  (`canillo/poupc/art-31.2`).
- **Article**: text literal, text consolidat (amb les modificacions aplicades), notes de vigència, remissions
  a altres articles o normes (Llei general d'ordenació del territori i urbanisme, Reglament de construcció…).
- **Paràmetres normalitzats** per clau/zona: alçada, plantes, edificabilitat, ocupació, parcel·la mínima,
  separacions, usos admesos/prohibits, aparcament… amb unitat, valor, condicions i l'article d'origen.
- **Glossari** de conceptes (sostre, volum, soterrani, planta baixa…) amb la definició de cada parròquia.

Lliurable: `norma/<parròquia>/<pla>.json` validats amb l'esquema, i un conversor per a Encamp, Canillo i Ordino.

## Fase 2 · Consolidació i qualitat
- Aplicar les modificacions publicades al BOPA a cada article (text consolidat amb historial: què deia i quan
  va canviar).
- Revisar les remissions i completar les normes generals que s'hi citen (Llei general, Reglament de
  construcció).
- Proves automàtiques: tots els articles citats a les fitxes existeixen, tots els paràmetres tenen article
  d'origen, cap clau sense paràmetres.
- Afegir les parròquies que falten (La Massana, Andorra la Vella, Escaldes-Engordany, Sant Julià de Lòria)
  a mesura que es carreguin els seus POUP.

## Fase 3 · Consulta: a la web i amb un MCP
- **Web**: secció «Normativa» al menú global, amb l'índex de cada pla, cercador de text i enllaços
  permanents a cada article.
- **Índex de cerca**: text complet (i, si cal, cerca semàntica) sobre articles i paràmetres.
- **API de lectura** (worker de Cloudflare): `/api/norma/cerca`, `/api/norma/article/<id>`,
  `/api/norma/parametres?parroquia=&clau=`.
- **Servidor MCP** (també al worker, transport HTTP) amb eines com:
  `cerca_norma`, `llegeix_article`, `parametres_de_zona`, `fitxa_unitat`, `compara_parametre`.
  Respon sempre citant article i pla, i avisa que no té valor oficial.
- Valoració: cost (Workers gratuït o de pagament segons ús), manteniment i qui hi tindrà accés (públic o
  restringit amb Cloudflare Access).

## Fase 4 · Comparativa entre parròquies
- Taules comparatives per concepte: alçades, edificabilitat, aparcament, soterranis, usos, cessions…
- Fitxes «com es regula X a cada parròquia», amb el text de cada article al costat.
- Plànol d'Andorra pintat pel paràmetre triat (reutilitzant el de la portada).

## Fase 5 · Altres matèries
- Tributs i taxes urbanístiques comunals (llicències, plusvàlues, impost sobre la construcció…), amb les
  ordinances fiscals de cada comú.
- Altres normes sectorials que afectin el sòl (patrimoni, riscos, aigües…).
- Mateix model: document › article › paràmetre, amb vigència i font al BOPA.

## Ordre proposat
1. Fase 1 amb Canillo, que ja té el text refós i ens serveix de model.
2. Encamp i Ordino al mateix esquema.
3. Secció «Normativa» a la web i API de lectura.
4. MCP de prova (accés restringit) per validar l'ús.
5. Comparativa i, després, tributs.
