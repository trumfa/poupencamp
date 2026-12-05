# -*- coding: utf-8 -*-
"""La Massana: versió planera («pl») dels paràmetres de les claus de zona que no en tenien (norma/massana/claus.json).

scripts/massana/claus.py fa la versió planera automàtica dels paràmetres numèrics i conserva la que hi ha; aquest guió
hi posa la dels textos (usos, sistema d'ordenació, espais lliures, façanes, soterranis, condicions especials…).
Cada versió planera va lligada al començament del text normatiu: si el text canvia, no s'aplica i el guió ho diu.
També treu del text normatiu un tros repetit per l'extracció («… acabat. m. uperfície mínima…»).

    python3 scripts/massana/planer_claus.py
"""
import json, os, re

P = os.path.join(os.path.dirname(__file__), '..', '..', 'norma', 'massana', 'claus.json')
USOS_ZR = ("Usos principals: casa unifamiliar, hoteler (no càmping), residencial i aparcament. També s'hi pot tenir oficina, "
           "comerç, ús educatiu o sanitari si no passa del 25 % de l'habitatge o local (sempre se'n permeten 20 m²) i sense "
           "magatzem de mercaderies, taller artesà de fins a 50 m² i ús agrícola. No es pot combinar hotel i habitatge a la "
           "mateixa parcel·la.")
FACANES_ZR = ("Almenys el 70 % de cada façana ha de ser de pedra (la resta, preferentment fusta). Es pot baixar al 50 % de pedra "
              "si l'altra meitat és tota de fusta natural, aplacat de pedra natural o acer.")
SOT = lambda tot, mes: (f"El soterrani pot ocupar com a màxim {tot} m² i no pot sobresortir més de {mes} m² de l'ocupació de "
                        "l'edifici sobre rasant; ha d'estar sota l'edifici i en continuïtat, no en un altre lloc de la parcel·la.")
PL = {
    "En cas que l’edificació existent s’enderroqui": "Si l'edifici s'enderroca o es reconstrueix, el nou ha de complir les condicions de la zona. En una rehabilitació no es pot canviar el pendent del terreny lliure. El terreny lliure no pot ser aparcament: només jardí o hort, amb un màxim del 33 % pavimentat; es pot tancar amb una paret de pedra natural d'1,20 a 2 m.",
    "Sistema d’ordenació. El sistema d’ordenació serà bàsicament el per alineacions": "Els edificis es construeixen alineats al carrer (amb les precisions dels articles següents).",
    "Alineació de carrer. L’edificació no podrà sobrepassar": "L'edifici no pot sobrepassar l'alineació del carrer, però pot recular. El tros que queda davant continua sent privat, però s'ha de mantenir bé i ha de lligar estèticament amb el carrer.",
    "Ocupació de l’edificació. L’edificació podrà situar-se": "L'edifici es pot situar en qualsevol punt del solar, però a 1 m com a mínim dels parcs i jardins públics (clau PJ) i dels solars que s'han de separar dels límits (s'hi pot fer façana).",
    "Cobertes. Les cobertes seran a dues aigües": "Teulada a dues aigües, amb un pendent del 30 % al 55 % i un ràfec de 0,45 m com a mínim. Si l'edifici no és entre mitgeres, el carener ha d'anar perpendicular al pendent del terreny o al carrer principal.",
    "Façanes. Totes les façanes han d’estar recobertes amb paredat": "Com a mínim el 85 % de cada façana ha de ser de paredat tradicional de pedra. Balcons, finestres i cornises han de seguir la composició tradicional; no s'admeten colors fluorescents o saturats, acabats brillants o sintètics ni contrastos forts amb els veïns.",
    "Cossos i elements volats. Les volades dels balcons": "Els balcons poden volar fins a 0,40 m en carrers de 2 a 5 m d'amplada i fins a 0,60 m en carrers més amples. En carrers sense cotxes, els volats han d'estar a 2,50 m d'alçada com a mínim.",
    "Aparcament. Si el viari al qual es té accés": "Si el carrer no permet el pas de cotxes, no cal fer places d'aparcament.",
    "Tractament de la superfície no ocupada per l’edificació. La superfície empedrada": "El terreny empedrat pot tenir la rampa d'accés al soterrani, amb la mida mínima i paviment dur.",
    "1. En la zona de casc antic s’admeten, com usos principals": "Usos principals: habitatge (unifamiliar obligatori si la façana rehabilitada fa 4,80 m o menys), plurifamiliar, residencial, hoteler (no càmping) i oficines. També s'hi admeten usos sanitaris, socials, educatius, culturals, restauració, petit comerç, artesania (fins a 50 m²), aparcament i agrícola. A Pal es prohibeixen les activitats molestes i s'afavoreixen l'agricultura, l'hoteleria familiar, l'artesania, el petit comerç i l'habitatge principal; no es poden ocupar els carrers amb materials o deixalles.",
    "Alçada de les plantes. L’alçada màxima de la planta baixa": "La planta baixa pot fer com a màxim 4,50 m d'alçada i cada planta pis, 3,50 m.",
    "Tractament de façanes. Es revestiran amb pedra o aplacat": "Almenys el 30 % de cada façana ha de ser de pedra o aplacat de pedra (en les rehabilitacions s'admeten altres acabats).",
    "La coberta de l’edifici haurà de tenir un pendent mínim": "La teulada pot tenir qualsevol pendent (del 0 % al 100 %): s'admet la coberta plana.",
    "1. En la zona urbana, s’admeten com usos principals": "Usos principals: pisos, residencial, hoteler (no càmping), comerç, oficines i aparcament. També s'hi admeten usos sanitaris, socials, educatius, religiosos, culturals, restauració, esportius, recreatius (no discoteques), tallers de vehicles, indústria compatible i magatzems de fins a 300 m².",
    "Tractament de façanes. Es revestiran amb pedra símil": "Almenys el 30 % de cada façana ha de ser de pedra símil país (en les rehabilitacions s'admeten altres acabats).",
    "a) Nombre màxim de plantes: en els terrenys qualificats amb la clau ZU*": "A l'avinguda Sant Antoni (ZU*) es permet una planta més del que marquen els plànols, però per sobre de la cota de l'avinguda l'edifici només pot ocupar el 80 % del solar: el 20 % restant ha de quedar lliure com una franja contínua que obri la vista cap a la vall, amb les condicions que detalla l'article.",
    "Sistema d’ordenació. El sistema d’ordenació serà per edificació aïllada segons parcel·lació, però amb la possibilitat": "Edificis aïllats dins de cada parcel·la, però la façana pot anar alineada al carrer.",
    "Unidats d’edificació": "",
    "Unitats d’edificació. L’edificació en una mateixa parcel·la": "Cada edifici (o conjunt d'edificis a menys de 6 m entre ells) pot tenir com a màxim 2.000 m² de sostre.",
    "Tractament de la superfície no ocupada per l’edificació. Quedarà totalment enjardinada en el 50%. La resta de la superfície (50%) pot anar pavimentada; també s’admeten accessos al soterrani, amb el desenvolupament mínim necessari, tractat amb paviment dur. La zona enjardinada podrà": "El terreny lliure ha de ser jardí almenys en un 50 % (s'hi admet gespa artificial de qualitat); l'altre 50 % es pot pavimentar, amb la rampa del soterrani.",
    "1. En la zona d’eixample urbà, s’admeten com usos principals": "Usos principals: casa unifamiliar, pisos, residencial, hoteler (no càmping), oficines, comerç i aparcament. També s'hi admeten usos sanitaris, socials, restauració, educatius, esportius, culturals, religiosos, recreatius (no discoteques), tallers de vehicles, indústria compatible, magatzems de fins a 300 m² i agrícola.",
    "Tractament de la superfície no ocupada per l’edificació. Quedarà totalment enjardinada en el 90%": "El terreny lliure ha de ser jardí en un 90 %, sense gespa artificial; només el 10 % es pot pavimentar, amb la rampa del soterrani.",
    "Sistema d’ordenació. El sistema d’ordenació serà per edificació aïllada segons parcel·lació. Però": "Edificis aïllats dins de cada parcel·la, però la façana pot anar alineada al carrer.",
    "Tractament de la superfície no ocupada per l’edificació. Quedarà totalment enjardinada en el 50%. La superfície restant": "El terreny lliure ha de ser jardí almenys en un 50 % (es recomana combinar la gespa artificial amb plantes autòctones); la resta es pot pavimentar. El soterrani pot ocupar tota la parcel·la, però fora de la planta de l'edifici hi ha d'haver 0,50 m de terra al damunt.",
    "Façanes. La superfície de les façanes s’ha de tractar preferentment": FACANES_ZR + " En rehabilitacions s'admeten altres acabats.",
    "1. Usos principals:\n- Unihabitatge\n- Hoteler (menys càmping i caravaning)\n- Residencial\n- Aparcament\n2. Usos compatibles": "Usos principals: casa unifamiliar, hoteler (no càmping), residencial i aparcament. També s'hi admeten petit comerç, oficina, restauració, usos sanitaris, socials, educatius, culturals, religiosos, esportius, indústria compatible i agrícola. No es pot combinar hotel i habitatge a la mateixa parcel·la.",
    "Sistema d’ordenació. El sistema d’ordenació serà per edificació aïllada segons parcel·lació.": "Edificis aïllats dins de cada parcel·la, separats dels límits.",
    "Tractament de la superfície no ocupada per l’edificació. Quedarà totalment enjardinada en el 50%. La resta de superfície": "El terreny lliure ha de ser jardí almenys en un 50 % (es recomana combinar la gespa artificial amb plantes autòctones); la resta es pot pavimentar. El soterrani pot ocupar tota la parcel·la, però fora de la planta de l'edifici hi ha d'haver 0,50 m de terra al damunt.",
    "Façanes. La superfície de les façanes hauran de ser tractades preferentment amb pedra i fusta de manera que, com a mínim, un 70% de la seva superfície": FACANES_ZR + " En rehabilitacions s'admeten altres acabats.",
    "1. Usos principals:\n- Unihabitatge\n- Hoteler (menys càmping i caravaning)\n- Residencial\n- Aparcament\n2. En la zona residencial": USOS_ZR,
    "1. En la zona residencial 1, s’admeten": "Només casa unifamiliar. També s'hi pot tenir oficina, comerç, ús educatiu o sanitari si no passa del 25 % de l'habitatge i sense magatzem de mercaderies, taller artesà de fins a 50 m² i ús agrícola.",
    "S’admeten els mateixos usos que la zona residencial 1": "Els mateixos usos que la zona residencial 1: només casa unifamiliar, amb petites activitats compatibles.",
    "En la zona residencial recreativa 3": "Usos esportius i recreatius, aparcament, restauració, comerç, hoteler i estacions de servei.",
    "Tractament de la superfície no ocupada per l’edificació. La superfície lliure de la parcel·la": "El terreny lliure ha de mantenir el sòl natural (que l'aigua s'hi pugui filtrar): com a màxim es poden pavimentar o impermeabilitzar 200 m².",
    "Ocupació de soterranis. L’ocupació màxima en planta soterrani serà de 480m²": SOT('480', '240'),
    "Façanes. La superfície de les façanes hauran de ser tractades preferentment amb pedra i fusta de manera que, com a mínim, un 70% de la superfície": FACANES_ZR,
    "1. Usos principals:\n- Unihabitatge\n- Hoteler (menys càmping i caravàning)": USOS_ZR,
    "Ocupació de soterranis. L’ocupació màxima en planta soterrani serà de 500m²": SOT('500', '250'),
    "Ocupació de soterranis. L’ocupació màxima en planta soterrani serà de 750 m²": SOT('750', '375'),
    "Ocupació de soterranis. L’ocupació màxima en planta soterrani serà de 880 m²": SOT('880', '440'),
    "Ocupació de soterranis. L’ocupació màxima en planta soterrani serà de 550m²": SOT('550', '100'),
    "1. En la zona de serveis, s’admeten com a usos principals": "Usos principals: indústria, magatzem, tallers de vehicles, comerç i aparcament. També s'hi admeten usos recreatius i esportius, estacions de servei, oficines, restauració i un sol habitatge de fins a 150 m² per al guarda.",
    "Superfície no ocupada per l’edificació. Ha d’estar enjardinada": "Almenys el 10 % del terreny lliure ha de ser jardí; la resta, pavimentada.",
    "S’admeten tots els usos principals i compatibles regulats per la zona de serveis": "Els mateixos usos que la zona de serveis (ZS), i a més l'ús sanitari.",
    "Les autoritzacions de sobrevol de propietats privades": "Per poder passar el telecabina per sobre d'un edifici cal respectar els gàlibs i que l'edifici compleixi condicions de seguretat: estructura calculada per a la caiguda del cable, coberta incombustible (2 hores), detecció d'incendis connectada a l'estació i pla d'emergència conjunt.",
    "Els sòls subjectes a aquesta zonificació han de ser preservats": "No s'hi pot edificar: són jardins o espais lliures privats que s'han de mantenir com estan, amb plantes autòctones si s'enjardinen.",
    "1. S’admeten totes les activitats i instal·lacions lligades a l'explotació forestal": "Només activitats i instal·lacions per a l'explotació i la conservació del bosc, i les actuacions excepcionals que preveu la LGOTU.",
    "1. S’admeten els aprofitaments agropecuaris": "Usos agrícoles, ramaders i forestals. Les cases rurals existents es poden rehabilitar i ampliar fins a un 20 % del volum, amb el mateix estil.",
    "1. Les construccions agrícoles i ramaderes que s'autoritzin": "Les construccions agrícoles i ramaderes han de ser aïllades, d'estil rural tradicional, i a 15 m com a mínim dels límits de la finca.",
    "En aquest tipus de sòl no urbanitzable, seran d'aplicació les prohibicions": "Sòl no urbanitzable: s'hi apliquen les prohibicions i les actuacions excepcionals de la LGOTU (la llei d'urbanisme).",
    "1. Tot lo referent al Pla Rector del Parc Natural": "Espai natural (parc del Comapedrosa): no s'hi pot edificar. Els edificis existents es poden conservar i ampliar fins a un 20 % si no són al catàleg; cal mantenir l'arbrat i els plans parcials que l'afectin necessiten estudis ambientals.",
    "Es mantindran els usos existents": "Es mantenen els usos actuals; els canvis s'han d'autoritzar segons la LGOTU i no poden alterar les parcel·les.",
}
PL = {k: v for k, v in PL.items() if v}

d = json.load(open(P, encoding='utf-8'))
n = 0; sense = []
for c, k in d['claus'].items():
    for v in k['valors']:
        no = v.get('no') or ''
        net = re.sub(r'(acabat\.)\s+m\.\s+u?perfície.*$', r'\1', no, flags=re.S)     # tros repetit per l'extracció
        if net != no: v['no'] = no = net
        if v.get('pl'): continue
        cands = [(len(pre), pl) for pre, pl in PL.items() if no.startswith(pre)]
        if cands:
            v['pl'] = max(cands)[1]; n += 1
        else:
            sense.append(f"{c} · {v['p']}")
json.dump(d, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(n, 'versions planeres noves; sense:', sense)
