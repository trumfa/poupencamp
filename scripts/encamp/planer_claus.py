# -*- coding: utf-8 -*-
"""Encamp: la versió planera (text_planer) dels paràmetres de les claus que no en tenien, i dues correccions (idempotent).

  - 28 paràmetres sense text planer (apartats de les zones ZC, ZA, ZB, ZD, ZR, ZP i de les subzones 5, 7, 8, 9, 9A, 13 i 1-1);
  - el valor de «13::Apartat 4» duia enganxat el títol següent («Títol VII. Proteccions urbanístiques…»), de l'extracció;

    python3 scripts/encamp/planer_claus.py
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from taules import llegeix, desa

PL = {
    'ZC::Apartat 1::1': "Són els nuclis antics de la Vall d'Encamp: Encamp, la Mosquera, el Tremat, les Bons i Vila. Cada nucli es delimita als plànols i a les fitxes.",
    'ZC::Apartat 2::2': "Aquí no hi ha coeficient d'edificabilitat: el que pots construir ve donat pel volum de l'edifici. L'edifici no pot passar de 12,50 m fins al carener, comptats des del punt més baix del terreny o del vial.",
    'ZA::Apartat 1::1': "Els paràmetres de la Zona Urbana A només serveixen per calcular quant sostre pots construir a la parcel·la. Com ha de ser l'edifici (alçades, separacions…) ho diu la subzona.",
    'ZB::Apartat 1::1': "Els paràmetres de la Zona Urbana B només serveixen per calcular quant sostre pots construir a la parcel·la. Com ha de ser l'edifici (alçades, separacions…) ho diu la subzona.",
    'ZD::Apartat 1::1': "Els paràmetres de la Zona Urbana D (l'antiga B1) només serveixen per calcular quant sostre pots construir a la parcel·la. Com ha de ser l'edifici ho diu la subzona.",
    'ZR::Apartat 1::1': "A la Zona Residencial pots construir 0,8 m² de sostre per cada m² de parcel·la neta.",
    'ZP::Apartat 1::1': "Els paràmetres de la Zona del Pas de la Casa només serveixen per calcular quant sostre pots construir a la parcel·la. Com ha de ser l'edifici ho diu la subzona.",
    '5::Apartat 1::1': "Activitats econòmiques primàries (agricultura, ramaderia i bosc). No és una zona concreta del plànol.",
    '5::Apartat 2::2': "Als plànols d'ordenació surt amb la clau 5.",
    '5::Apartat 5::5': "Té tres subzones: agrícola (5A), ramadera (5B) i forestal (5C).",
    '5::Apartat 3::3': "L'agricultura es pot fer a qualsevol zona i tipus de sòl. La ramaderia, a tot arreu menys al sòl urbà consolidat. L'activitat forestal, al sòl urbanitzable i a tot el sòl no urbanitzable.",
    '7::Apartat 1::1': "Activitats econòmiques terciàries: serveis privats diversos, per diversificar l'economia de la parròquia.",
    '7::Apartat 2::2': "Als plànols d'ordenació surt amb la clau 7.",
    '7::Apartat 7::7': "Té cinc subzones: serveis (7A), arrendaments (7B), concessions administratives (7C), domini esquiable o lúdic d'hivern (7D) i domini lúdic d'estiu (7E).",
    '7::Apartat 3::3': "Les activitats terciàries són compatibles amb les altres zones del sòl urbà i urbanitzable, menys amb la indústria intensa. El domini esquiable és compatible amb les zones del sòl no urbanitzable.",
    '8::Apartat 1::1': "És la zona de protecció.",
    '8::Apartat 2::2': "Als plànols d'ordenació surt amb la clau 8.",
    '8::Apartat 8::8': "Té subzones de protecció natural (8A), cultural (8C), d'aigües i de serveis (totes dues amb la lletra 8D al text de la norma) i de riscos naturals (8E).",
    '9::Apartat 1::1': "Edificis de titularitat pública.",
    '9::Apartat 2::2': "Als plànols d'ordenació surt amb la clau 9.",
    '9A::Apartat 1::1': "Edificis que està previst que passin a ser de titularitat pública.",
    '9A::Apartat 2::2': "Als plànols d'ordenació surt amb la clau 9A.",
    '13::Apartat 1::1': "Zona per renovar i dinamitzar el teixit urbà, sobretot al centre de la població.",
    '13::Apartat 2::2': "L'edificació s'ordena per definició volumètrica: la forma de l'edifici la dona la fitxa, no un coeficient.",
    '13::Apartat 3::3': "Als plànols d'ordenació surt amb la clau 13.",
    '13::Apartat 4::4': "Les alçades, l'ocupació i la resta de paràmetres els fixa la fitxa de cada unitat. Les façanes només poden ser de color negre, gris, verd fosc o de la família del marró.",
    '1-1::Modificació del terreny::j': "No es pot modificar el terreny per fer-hi l'edifici.",
    '1-1::Composició i acabats de façanes::p': "Les façanes han de ser d'un sol material. Els edificis nous s'han de revestir amb pedra com la de les Bons (característiques, textura, to i manera de col·locar-la), d'un sol tipus per edifici, i no s'admeten plaques o llosetes de pedra. Abans de col·locar-la, el Comú n'ha de validar una mostra. Si s'amplia un edifici, la pedra nova ha de ser idèntica a l'existent.",
}
cp = llegeix('claus_parametres')
n = 0
for p in cp['files']:
    if p.get('vigent') == 'NO':
        continue
    if p['id_valor'] in PL and not p.get('text_planer'):
        p['text_planer'] = PL[p['id_valor']]; n += 1
    if p['id_valor'] == '13::Apartat 4::4' and 'Títol VII' in p.get('valor_original', ''):
        p['valor_original'] = re.sub(r'\s*Títol VII\..*$', '', p['valor_original']); n += 1
desa('claus_parametres', cp)

print(f'{n} paràmetres')
