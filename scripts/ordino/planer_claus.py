# -*- coding: utf-8 -*-
"""Ordino: versió planera («pl») dels paràmetres de les claus de zona (norma/ordino/claus.json).

scripts/ordino/claus.py posa a «pl» les primeres frases del text normatiu («no»), que no és una versió planera. Aquí
s'hi posa, per a cada clau i paràmetre, el resum en llenguatge planer, escrit a mà a partir dels articles 105–121
(text vigent, amb la 2a modificació). Si una modificació canvia el text normatiu d'un paràmetre, cal revisar-ne la
versió d'aquí. Els paràmetres que no hi són conserven la que tenen i el guió els llista.

    python3 scripts/ordino/claus.py > norma/ordino/claus.json && python3 scripts/ordino/planer_claus.py
"""
import json, os

P = os.path.join(os.path.dirname(__file__), '..', '..', 'norma', 'ordino', 'claus.json')

RECULADA = ("Es pot recular si millora el conjunt: el tros de davant continua sent privat però ha de lligar amb el carrer, i "
            "les mitgeres veïnes s'han de tapar o tractar. El projecte ho ha de justificar.")
FACANES_NUCLI = ("Teulada de pissarra natural a dues aigües, amb un pendent mínim del 40 %, i façana principal perpendicular al "
                 "pendent (si la fitxa de la unitat no diu una altra cosa). Cal conservar les cobertes i els ràfecs tradicionals. "
                 "La façana pot ser tota arrebossada amb morter tradicional o, com a mínim en un 70 %, de pedra del país; la "
                 "resta pot ser de fusta, formigó texturitzat, arrebossat a la calç, ferro, bronze o coure. No s'admeten colors "
                 "llampants ni acabats reflectants. Les mitgeres, de pedra o amb el mateix acabat que la façana.")
SOTERRANI = ("Es poden fer soterranis si queden sota el terreny natural i respecten les feixes: l'edifici s'adapta al terreny, "
             "sense fer plataformes. La coberta del soterrani no pot passar del punt més alt del terreny, ha de ser plana i "
             "almenys el 66 % ha de ser jardí amb 40 cm de terra.")
PROF_TOTA = "Es pot edificar tota la fondària de la parcel·la, si es compleixen els altres paràmetres."
PROF_16 = "16,5 m de fondària màxima, mesurats allà on sigui l'edifici (no cal comptar-los des del carrer)."
ALC_NUCLI = ("10,50 m com a màxim fins al carener, des del punt més baix del terreny, i 3 plantes (PB+2). La planta més baixa "
             "no pot quedar a més de 3 m per sobre del terreny o del carrer d'accés.")
USOS_NUCLI = "S'hi admeten tots els usos, inclosa la indústria compatible amb l'habitatge, menys la indústria i la ramaderia intensiva."
USOS_URB = ("S'hi admeten tots els usos, inclosa la indústria compatible amb l'habitatge. No s'hi admeten la indústria ni els usos "
            "agrícola (llevat d'hivernacles), forestal i ramader, si no és com a ús temporal o provisional.")
SEP_ZU = ("Davant de la CG-3, l'edifici ha d'estar a 10 m de l'eix de la carretera; a partir de la Cortinada, on la carretera fa "
          "15 m, hi queda a més una franja de 2,5 m d'espai verd privat, sense tancar (croquis 12 i 13). Davant dels altres "
          "carrers, a 7,5 m de l'eix{minim}. A les altres partions: 5 m si la parcel·la toca a la CG-3 (10 m entre edificis) i 4 m "
          "en la resta (8 m entre edificis); es pot baixar a 4 m i 3 m si els edificis veïns són més a prop. Els volats de fins a "
          "1 m poden sortir del límit a partir del primer pis. L'espai de davant ha de ser enjardinat (llevat dels accessos) i "
          "a ±0,60 m de la vorera.")
ACAB_URB = ("Com a mínim el {verd} % de l'espai lliure ha de ser verd, i la meitat d'aquest verd amb arbres; el {pav} % restant es "
            "pot pavimentar, i també la rampa del soterrani. Cal mantenir els arbres i camins que hi hagi i fer servir plantes "
            "autòctones que gastin poca aigua.")
ACAB_NUCLI = ("Almenys el {verd} % de l'espai lliure ha de ser jardí; la resta es pot pavimentar, i també la rampa del soterrani. "
              "Es recomanen plantes autòctones.")
ALC_EXIST = " Els edificis que ja hi eren poden pujar 40 cm per aïllar-los millor."

# zona de protecció rural (ZP1a, ZP2, ZP3)
AILLADA = "Edificis aïllats dins la parcel·la."
SOSTRE_ZP = ("450 m² de sostre (un volum) per cada {sol} m² de terreny net, o 900 m² si és per a ús ramader; si l'àmbit és "
             "més petit, el sostre es redueix en proporció.")
PARC_ZP = ("Parcel·les de {sup} m² nets i 20 m de façana al carrer com a mínim. {agrup} Una unitat d'actuació més petita es "
           "pot desenvolupar sense dividir-la, amb el sostre reduït en proporció.")
ALC_ZP = ("10,50 m com a màxim fins al carener i 3 plantes (PB+2); si és una sola planta amb altell, 7 m. Les construccions "
          "ramaderes, 2 plantes (PB+1), llevat d'instal·lacions que tècnicament necessitin més alçada. La planta més baixa no "
          "pot quedar a més de 3 m per sobre del terreny o del carrer d'accés.")
DIM_ZP = ("Els edificis han de formar conjunts com els tradicionals, amb reculades, canvis de pla i d'alçada. {hab} Ús "
          "ramader: 1.200 m² en planta, i hi pot haver un habitatge de la granja de fins a 450 m²{fluvial}. Ús agrícola i "
          "forestal: 450 m² en planta, sense agrupar-los. Altres usos: 600 m² en planta.")
SEP_ZP = ("A 3 m de les partions (10 m en usos agrícoles, forestals i ramaders). {vial} A 10 m dels rius i torrents. Entre "
          "edificis de la mateixa parcel·la, 6 m.")
OCUP_ZP = "{max} % de la parcel·la com a màxim ({ram}), comptant els volats."
FAC_ZP = ("Teulada de pissarra a dues aigües (pendent mínim del 40 %) i façana principal perpendicular al pendent. Façanes "
          "amb un 70 % de pedra del país com a mínim; la resta, de fusta o altres materials tradicionals. Les construccions "
          "agrícoles, forestals i ramaderes poden tenir acabats més senzills (fusta, formigó texturitzat, arrebossat a la "
          "calç, metall) amb coberta negra o gris fosc. No s'admeten colors llampants ni acabats reflectants.")
ACAB_ZP = ("L'espai lliure s'ha d'integrar al paisatge i cal conservar els elements de valor marcats als plànols. Si hi ha "
           "aparcament en superfície, un arbre per cada dues places.")
USOS_ZP = ("Habitatge (cases i pisos), residencial, turisme rural (casa rural, borda, agroturisme) i càmping (no glàmping), "
           "restauració, petit comerç, equipaments (educatiu, cultural, esportiu, sanitari, social), aparcament, oficines, "
           "artesania i tallers, i construccions agrícoles, forestals i ramaderes. No s'hi admeten la indústria no compatible "
           "ni el glàmping.")

PL = {
    'Z1': {
        "Sistema d'ordenació": "Edificis alineats al carrer, entre mitgeres. " + RECULADA,
        'Ocupació màxima de la parcel·la': "Es pot ocupar tota la parcel·la, respectant el carrer mínim de 3,25 m d'amplada del nucli antic.",
        'Alçades reguladores': "12,50 m com a màxim fins al carener, des del punt més baix del terreny, i 4 plantes (PB+3). Cap façana no pot passar de 12,50 m.",
        'Profunditat edificable': "Es pot edificar tota la fondària de la parcel·la.",
        'Composició i acabats de façanes': FACANES_NUCLI,
        'Usos': ("S'hi admeten tots els usos menys la indústria i els usos agrícola (llevat d'hivernacles), forestal i ramader. "
                 "La indústria compatible, només per a construccions rurals com assecadors."),
    },
    'Z2A': {
        "Sistema d'ordenació": ("Edificis alineats al carrer, en volums rectangulars semblants als tradicionals. Es poden adossar "
                                "si es diferencien (esglaonats, reculats o amb acabats diferents). " + RECULADA),
        'Ocupació màxima de la parcel·la': "Entre el 50 % i el 70 % del solar.",
        'Dimensió màxima en planta': "Proporcions i mides de l'arquitectura tradicional andorrana del mateix tipus.",
        'Profunditat edificable': PROF_TOTA,
        'Planta soterrani': SOTERRANI,
        "Coeficient màxim d'edificabilitat": "1,05 m² de sostre per m² de parcel·la.",
        'Alçades reguladores': ("7,50 m com a màxim fins al carener (des del punt més baix de la façana al carrer o del terreny) i "
                                "2 plantes (PB+1). La planta més baixa no pot quedar a més de 3 m per sobre del terreny o del carrer d'accés."),
        'Composició i acabats de façanes': FACANES_NUCLI,
        'Usos': USOS_NUCLI,
        'Acabats de la parcel·la lliure d’edificació': ACAB_NUCLI.format(verd=20),
    },
    'Z2B': {
        "Sistema d'ordenació": ("Edificis alineats al carrer en volums rectangulars, que es poden adossar si es diferencien. Si el "
                                "veí té una mitgera sense acabar, s'ha de tapar; si hi té façana, cal separar-se'n 3 m. Totes les "
                                "mitgeres noves han de tenir acabat de façana. Es pot recular si millora el conjunt, i el tros de "
                                "davant continua sent privat."),
        'Parcel·la mínima': "Les parcel·les noves han de fer 200 m² i 7 m de façana al carrer com a mínim.",
        'Ocupació màxima de la parcel·la': "Entre el 33 % i el 50 % del solar.",
        'Dimensió màxima en planta': "Proporcions i mides de l'arquitectura tradicional andorrana.",
        'Profunditat edificable': PROF_TOTA,
        'Planta soterrani': SOTERRANI,
        "Coeficient màxim d'edificabilitat": "1,05 m² de sostre per m² de parcel·la.",
        'Alçades reguladores': ALC_NUCLI,
        'Composició i acabats de façanes': FACANES_NUCLI,
        'Usos': USOS_NUCLI,
        'Acabats de la parcel·la lliure d’edificació': ACAB_NUCLI.format(verd=50),
    },
    'Z2C': {
        "Sistema d'ordenació": "Edificis aïllats dins de cada parcel·la, integrats en l'entorn; el planejament derivat en concreta els paràmetres.",
        'Parcel·la mínima': ("Les parcel·les noves han de fer 400 m² i 20 m de façana com a mínim. Les més petites inscrites al "
                             "Registre abans de l'aprovació provisional del POUP són edificables, però no es poden dividir."),
        'Ocupació màxima de la parcel·la': "35 % de la parcel·la com a màxim.",
        'Dimensió màxima en planta': ("Mides de l'arquitectura tradicional. L'edifici ha d'estar a 3 m de les partions (6 m entre "
                                      "edificis) i a 5 m de l'eix del carrer, amb un mínim de 3 m al límit del carrer."),
        'Profunditat edificable': PROF_16[:-1] + ", comptant-hi els volats coberts.",
        "Coeficient màxim d'edificabilitat": "1,05 m² de sostre per m² de parcel·la.",
        'Alçades reguladores': ALC_NUCLI,
        'Composició i acabats de façanes': FACANES_NUCLI,
        'Usos': USOS_NUCLI,
        'Acabats de la parcel·la lliure d’edificació': ACAB_NUCLI.format(verd=80),
    },
    'ZU1': {
        "Sistema d'ordenació": "Blocs de pisos aïllats, amb la façana principal de cara al carrer.",
        'Parcel·la mínima': ("Les parcel·les noves han de fer 500 m² i 20 m de façana. Per a una casa unifamiliar de 3 plantes "
                             "(PB+2) i 10,5 m d'alçada com a màxim, n'hi ha prou amb 400 m²."),
        'Ocupació màxima de la parcel·la': "55 % del solar com a màxim.",
        'Dimensió màxima en planta': ("450 m² en planta i 34 m de façana com a màxim. Cada 14 m, la façana al carrer ha de recular "
                                      "1,5 m en un tram de 4 m. Fondària màxima de 16,5 m. Els volats no compten, i les façanes "
                                      "amagades per murs de contenció no tenen límit (croquis 11)."),
        'Separacions a veïns': SEP_ZU.format(minim=''),
        'Profunditat edificable': PROF_16,
        "Coeficient màxim d'edificabilitat": "2,2 m² de sostre per m² de parcel·la.",
        'Alçades reguladores': ("Amb carrers de 10 m d'amplada o més: 13,5 m fins al carener i 4 plantes (PB+3). Amb carrers més "
                                "estrets, si la parcel·la és per sobre del carrer (o per sota amb un pendent de fins al 40 %) i "
                                "l'edifici fa més de 165 m² en planta: 13,5 m (PB+3) en el 66 % de la planta com a màxim i 10,5 m "
                                "(PB+2) en almenys el 33 %, coincidint amb les reculades de façana (croquis 1, 2 i 3, i article "
                                "142)." + ALC_EXIST + " Des de la 2a modificació, una casa unifamiliar pot modificar el terreny "
                                "segons el croquis 5, però llavors té 3 m menys d'alçada i 3 plantes (PB+2) com a màxim."),
        'Usos': USOS_URB,
        'Acabats de la parcel·la lliure d’edificació': ACAB_URB.format(verd=70, pav=30),
    },
    'ZU2': {
        "Sistema d'ordenació": ("Blocs de pisos aïllats, amb tota la façana principal de cara al carrer (llevat de parcel·les "
                                "molt fondes). On el plànol d'estructura preveu un carrer cívic o un espai lliure, la façana hi pot "
                                "donar, almenys als baixos no residencials. Les UA 17, 18B i 22 (ZU2 17, ZU2 18B i ZU2 22) "
                                "segueixen el planejament que tenien aprovat abans del POUP."),
        'Parcel·la mínima': ("Les parcel·les noves han de fer 500 m² i 20 m de façana. Per a una casa unifamiliar de 3 plantes "
                             "(PB+2) i 10,5 m d'alçada com a màxim, n'hi ha prou amb 400 m²."),
        'Ocupació màxima de la parcel·la': "55 % del solar com a màxim.",
        'Dimensió màxima en planta': ("350 m² en planta i 26 m de façana com a màxim. Cada 14 m, la façana al carrer ha de recular "
                                      "1,5 m en un tram de 4 m. Fondària màxima de 16,5 m. Els volats no compten, i les façanes "
                                      "amagades per murs de contenció no tenen límit (croquis 11)."),
        'Separacions a veïns': SEP_ZU.format(minim=" i a 2,5 m com a mínim del límit del carrer"),
        'Profunditat edificable': PROF_16,
        "Coeficient màxim d'edificabilitat": "1,65 m² de sostre per m² de parcel·la.",
        'Alçades reguladores': ("10,5 m fins al carener i 3 plantes (PB+2). Si la parcel·la és per sobre del carrer (o per sota amb "
                                "un pendent de fins al 40 %) i l'edifici fa més de 165 m² en planta: 10,5 m en el 66 % de la planta "
                                "i fins a 13,5 m en el 33 % com a màxim, coincidint amb les reculades de façana (croquis 1, 2 i 3)."
                                + ALC_EXIST + " Des de la 2a modificació, una casa unifamiliar pot modificar el terreny segons el "
                                "croquis 5, però amb 3 m menys d'alçada i 2 plantes (PB+1); en el cas anterior, 3 plantes en un "
                                "33 % de la planta com a màxim."),
        'Usos': USOS_URB + " Al carrer del Turer (ZU2*) no es poden fer pisos, pels accessos i l'amplada del carrer.",
        'Acabats de la parcel·la lliure d’edificació': ACAB_URB.format(verd=70, pav=30),
    },
    'ZU3': {
        "Sistema d'ordenació": ("Conjunts residencials de pisos o cases aïllades, situats lliurement dins la parcel·la respectant "
                                "les distàncies, i deixant vistes des de la CG-3 cap al paisatge. Davant d'un carrer cívic o un "
                                "espai lliure previst, la façana hi pot donar."),
        'Parcel·la mínima': "Les parcel·les noves han de fer 800 m² i 20 m de façana com a mínim.",
        'Ocupació màxima de la parcel·la': "40 % del solar com a màxim.",
        'Dimensió màxima en planta': ("Cada edifici ha de cabre en un rectangle de 50 × 25 m. Les façanes paral·leles a la CG-3, "
                                      "25 m com a màxim, i cap pla de façana no pot passar de 20 m sense una reculada de 3 m. "
                                      "Els volats no compten."),
        'Separacions a veïns': ("Davant de la CG-3: a 6 m del límit de la carretera des de l'entrada d'Ordino fins al carrer dels "
                                "Martinets, i a 10 m de l'eix en la resta (amb la franja verda privada de 2,5 m a partir de la "
                                "Cortinada; croquis 12 i 13). Davant dels altres carrers, a 7,5 m de l'eix i 2,5 m del límit del "
                                "carrer. Entre edificis de la mateixa parcel·la, 6 m; a la franja d'entre 6 i 10 m de la CG-3, "
                                "els blocs han d'estar separats 20 m (fins als Martinets) o 10 m (resta) perquè es vegi el "
                                "paisatge. A les altres partions: 5 m si toca a la CG-3 i 4 m en la resta (es pot baixar a 4 i "
                                "3 m si els veïns són més a prop). Volats de fins a 1 m a partir del primer pis. L'espai de "
                                "davant, enjardinat i a ±0,60 m de la vorera."),
        "Coeficient màxim d'edificabilitat": "1,20 m² de sostre per m² de parcel·la.",
        'Alçades reguladores': ("10,5 m fins al carener i 3 plantes (PB+2). Si la parcel·la és per sobre del carrer (o per sota amb "
                                "un pendent de fins al 40 %) i l'edifici fa més de 165 m² en planta: la meitat a 10,5 m i l'altra "
                                "meitat fins a 13,5 m (croquis 1, 2 i 3)."),
        'Usos': USOS_URB,
        'Acabats de la parcel·la lliure d’edificació': ACAB_URB.format(verd=70, pav=30),
    },
    'ZR': {
        "Sistema d'ordenació": ("Cases unifamiliars aïllades. Dues cases es poden mancomunar (amb els seus solars) i llavors no cal "
                                "que estiguin separades 6 m."),
        'Parcel·la mínima': ("600 m² nets i 16 m de façana per casa (unifamiliar o bifamiliar). Excepcions: les urbanitzacions "
                             "Xalets de la Cortinada, la Closa de Llorts i les Salines, i dues parcel·les del carrer de Baró, "
                             "mantenen la superfície que tenien; també les parcel·les més petites entre altres d'edificades "
                             "legalment, les segregacions dins d'urbanitzacions que deixin parcel·les de 400 a 600 m² i, en sòl "
                             "urbà consolidat amb diverses cases antigues fora d'ordenació, 150 m² per casa. Els límits jurídics "
                             "es poden ajustar als reals si tots els propietaris afectats ho demanen i cap parcel·la no hi perd "
                             "superfície."),
        'Densitat màxima habitatges': ("Una casa per parcel·la; dues si és bifamiliar o si són dues cases adossades en una parcel·la "
                                       "de 1.200 m² nets com a mínim. Les urbanitzacions aprovades abans del POUP segueixen "
                                       "l'article 11 del Reglament urbanístic."),
        'Ocupació màxima de la parcel·la': "33 % de la parcel·la com a màxim.",
        'Profunditat edificable': PROF_16[:-1] + ", comptant-hi els volats coberts.",
        'Dimensió màxima en planta': "400 m² en planta i 26 m de façana com a màxim.",
        'Separacions a veïns': ("Davant de la CG-3: a 16 m de l'eix (la tanca, a 10 m), és a dir, a 6 m del límit de la parcel·la "
                                "al primer tram i a 8,5 m a partir de la Cortinada, amb una franja verda privada de 2,5 m "
                                "(croquis 14). Davant dels altres carrers: a 6 m de l'eix i 4 m del límit del carrer. Una casa "
                                "unifamiliar en terreny que puja pot alinear el soterrani al carrer (a 10 m de l'eix a la CG-3) "
                                "si recula la planta baixa 4 m (6 m a la CG-3; croquis 5). A les altres partions: 5 m si toca a "
                                "la CG-3 i 3 m en la resta; les cases adossades, 6 m. Els Xalets de la Cortinada i la Closa de "
                                "Llorts tenen els carrers del POUP i 3,75 m des de l'eix. En parcel·les que ja existien es pot "
                                "acostar fins a la distància del veí, amb un mínim d'1,5 m. L'espai de davant, enjardinat i a "
                                "±60 cm de la vorera."),
        "Coeficient màxim d'edificabilitat": "0,80 m² de sostre per m² de parcel·la (o el del planejament aprovat).",
        'Alçades reguladores': ("10,50 m fins al carener (des del punt més baix de la façana al carrer, o del terreny si la "
                                "parcel·la és per sota del carrer) i 3 plantes (PB+2). Les cases unifamiliars poden modificar el "
                                "terreny segons el croquis 9. La planta més baixa no pot quedar a més de 3 m per sobre del terreny "
                                "o del carrer." + ALC_EXIST),
        'Acabats de la parcel·la lliure d’edificació': ACAB_URB.format(verd=80, pav=20),
        'Usos': ("Casa unifamiliar (i bifamiliar, en plantes diferents). Altres usos que no molestin es poden admetre si el "
                 "planejament derivat ho justifica; queden prohibits els pisos, el gran comerç, els magatzems i la indústria."),
    },
    'ZA': {
        "Sistema d'ordenació": AILLADA,
        'Parcel·la mínima': "Les parcel·les noves han de fer 1.500 m² com a mínim.",
        'Ocupació màxima de la parcel·la': "33 % de la parcel·la com a màxim.",
        'Dimensió màxima en planta': ("400 m² en planta i 26 m de façana com a màxim (16,5 × 26 m). Les façanes paral·leles a la "
                                      "CG-3, 25 m com a màxim, i cap pla de façana de més de 20 m sense una reculada de 3 m. Els "
                                      "volats no compten."),
        'Separacions a veïns': ("Davant de la CG-3: a 16 m de l'eix (la tanca, a 10 m), amb una franja verda privada de 2,5 m a "
                                "partir de la Cortinada (croquis 14). Davant dels altres carrers: a 6 m de l'eix i 4 m del límit "
                                "del carrer. A les altres partions, 4 m; entre edificis de la mateixa parcel·la, 6 m. Volats de "
                                "fins a 1 m a partir del primer pis. L'espai de davant ha de ser enjardinat."),
        "Coeficient màxim d'edificabilitat": "0,80 m² de sostre per m² de parcel·la.",
        'Alçades reguladores': "10,5 m fins al carener i 3 plantes (PB+2).",
        'Usos': USOS_URB,
        'Acabats de la parcel·la lliure d’edificació': ("L'espai lliure ha de ser jardí amb arbres, sense pavimentar ni "
                                                         "impermeabilitzar, mantenint els arbres i camins que hi hagi."),
    },
    'ZAE': {
        "Sistema d'ordenació": "Edificis aïllats que donen continuïtat al carrer i a l'espai públic.",
        "Coeficient màxim d'edificabilitat": "1,65 m² de sostre per m² de parcel·la (o el del planejament aprovat).",
        'Ocupació màxima de la parcel·la': "70 % de la parcel·la com a màxim, comptant els volats.",
        'Separacions a veïns': ("A 6 m del límit del carrer, a 4 m de les altres partions i a 6 m entre edificis de la mateixa "
                                "parcel·la (els soterranis no compten)."),
        'Alçades reguladores': "10,5 m i 3 plantes (PB+2), sobre el terreny natural.",
        'Acabats de la parcel·la lliure d’edificació': ("L'espai lliure s'ha d'integrar al paisatge, amb plantes autòctones que "
                                                         "gastin poca aigua. Si hi ha aparcament en superfície, un arbre per "
                                                         "cada dues places."),
        'Usos': "S'hi admeten tots els usos menys l'habitatge i la ramaderia.",
    },
    'ZP1a': {
        "Sistema d'ordenació": AILLADA,
        "Coeficient màxim d'edificabilitat": SOSTRE_ZP.format(sol='2.500') + " A la UA 63a (ZP1a*), 0,8 m² de sostre per m² de sòl.",
        'Parcel·la mínima': PARC_ZP.format(sup='2.000', agrup=(
            "Per cada 2.000 m² es poden agrupar fins a 3 volums de 450 m² (1.350 m²), però només 1 en ús agrícola o forestal "
            "(450 m²) o ramader (900 m²).")),
        'Densitat màxima habitatges': "Fins a 3 habitatges per cada volum de 450 m² de sostre.",
        'Alçades reguladores': ALC_ZP + (" Llevat dels usos agrícoles, forestals i ramaders, es pot fer una planta més (13,50 m) en "
                                         "un 33 % de la coberta com a màxim, o en tot l'edifici si és a menys de 20 m d'edificis "
                                         "de PB+3 o més en sòl consolidat."),
        'Dimensió màxima en planta': DIM_ZP.format(
            hab="Habitatge: 350 m² en planta com a màxim, en un volum de 16 × 25 m, amb trams de façana de 14 m com a màxim i reculades d'1,5 m.",
            fluvial=" (fora de la zona de protecció del Parc Fluvial)"),
        'Separacions a veïns': SEP_ZP.format(vial="A 20 m de l'eix de la CG-3 i a 10 m de l'eix dels altres carrers."),
        'Ocupació màxima de la parcel·la': OCUP_ZP.format(max=25, ram='30 % en ús ramader') + " A la UA 63a (ZP1a*), 33 %.",
        'Composició i acabats de façanes': FAC_ZP,
        'Acabats de la parcel·la lliure d’edificació': (ACAB_ZP + " L'aparcament ha de ser de paviment drenant amb vegetació. A la "
                                                         "vora del riu cal conservar i restaurar la natura (vegetació de ribera, "
                                                         "murs de pedra, bardisses), no obrir camins nous, no tancar (o fer-ho amb "
                                                         "plantes) i no plantar espècies alienes al riu."),
        'Usos': USOS_ZP,
    },
    'ZP1b': {
        "Sistema d'ordenació": ("Edificis aïllats. Els altres paràmetres són els de la ZP2 (protecció rural de mitja vessant), "
                                "llevat del tractament de l'espai lliure i de les tanques, que segueixen la ZP1a."),
    },
    'ZP2': {
        "Sistema d'ordenació": AILLADA,
        "Coeficient màxim d'edificabilitat": SOSTRE_ZP.format(sol='2.500') + " A la UA 82a i al PAU J (ZP2*), 0,8 m² de sostre per m² de sòl.",
        'Parcel·la mínima': PARC_ZP.format(sup='1.500', agrup=(
            "Per cada 1.500 m² es poden agrupar fins a 2 volums de 450 m² (900 m²), però només 1 en ús agrícola o forestal "
            "(450 m²) o ramader (900 m²).")),
        'Densitat màxima habitatges': "Fins a 3 habitatges per cada volum de 450 m² de sostre.",
        'Alçades reguladores': ALC_ZP,
        'Dimensió màxima en planta': DIM_ZP.format(
            hab="Habitatge: 300 m² en planta com a màxim, en un volum de 16 × 20 m, amb trams de façana de 14 m com a màxim i reculades d'1,5 m.",
            fluvial=" (fora de la zona de protecció del Parc Fluvial)"),
        'Separacions a veïns': SEP_ZP.format(vial=("A 20 m de l'eix de la CG-3 (10 m al costat d'àrees d'especial interès "
                                                   "fluvial) i a 10 m de l'eix dels altres carrers.")),
        'Ocupació màxima de la parcel·la': OCUP_ZP.format(max=25, ram='30 % en usos agrícola, forestal i ramader') + " A la UA 82a i al PAU J (ZP2*), 33 %.",
        'Composició i acabats de façanes': FAC_ZP,
        'Acabats de la parcel·la lliure d’edificació': ACAB_ZP,
        'Usos': USOS_ZP,
    },
    'ZP3': {
        "Sistema d'ordenació": AILLADA,
        "Coeficient màxim d'edificabilitat": SOSTRE_ZP.format(sol='5.000'),
        'Parcel·la mínima': PARC_ZP.format(sup='3.000', agrup="No es poden agrupar volums en una mateixa parcel·la."),
        'Densitat màxima habitatges': "Un habitatge per cada volum de 450 m² de sostre.",
        'Alçades reguladores': ALC_ZP,
        'Dimensió màxima en planta': DIM_ZP.format(hab="Habitatge: 350 m² en planta com a màxim, en edificis aïllats.", fluvial=''),
        'Separacions a veïns': SEP_ZP.format(vial="A 10 m de l'eix del carrer."),
        'Ocupació màxima de la parcel·la': OCUP_ZP.format(max=15, ram='30 % en ús ramader'),
        'Composició i acabats de façanes': FAC_ZP,
        'Acabats de la parcel·la lliure d’edificació': ACAB_ZP,
        'Usos': ("Casa unifamiliar, turisme rural (casa rural, borda, agroturisme), glàmping (però no càmping convencional), "
                 "restauració, petit comerç, equipaments (educatiu, cultural, esportiu, sanitari, social) i construccions "
                 "agrícoles, forestals i ramaderes. No s'hi admeten la indústria no compatible ni el càmping."),
    },
}

d = json.load(open(P, encoding='utf-8'))
n, sense, sobren = 0, [], []
for c, k in d['claus'].items():
    pl = PL.get(c, {})
    for v in k['valors']:
        if v['p'] in pl: v['pl'] = pl[v['p']]; n += 1
        else: sense.append(f"{c} · {v['p']}")
    sobren += [f'{c} · {p}' for p in pl if p not in {v['p'] for v in k['valors']}]
json.dump(d, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(n, 'versions planeres · sense:', sense, '· sobren:', sobren)
