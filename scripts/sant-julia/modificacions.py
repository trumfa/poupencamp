# -*- coding: utf-8 -*-
"""Sant Julià de Lòria: consolida les normes urbanístiques del POUPSJL.

Base: articles-2021.json (text refós de juliol del 2021, decret del 7-7-2021, BOPA núm. 87). S'hi apliquen, per ordre, les
modificacions definitives que canvien articles:
  - M2023B (decret del 22-11-2023, BOPA núm. 146): substitueix els articles 48, 70, 72, 75, 129 i 134 i n'afegeix de nous
    (167 a 171). El text es llegeix del PDF del BOPA amb normes.py (pàgines 4-18).
  - M2025B (decret del 25-6-2025, BOPA núm. 80): normes del sòl urbà (parcel·la mínima, densitat i edificabilitat); el text
    és escanejat i es llegeix de l'OCR revisat (sant-julia-2025b.json, al mateix directori que aquest guió).
Cada article modificat guarda a «historial» el text d'abans. Les modificacions en tràmit (acords provisionals del 2026) es
marquen a «en_tramit» dels articles que toquen.

    python3 scripts/sant-julia/modificacions.py PDF_DECRET_22-11-2023
"""
import json, os, re, sys
import pymupdf
sys.path.insert(0, os.path.dirname(__file__))
from normes import articles  # noqa: E402

D = 'norma/sant-julia'
A = json.load(open(f'{D}/articles-2021.json', encoding='utf-8'))
per_n = {a['n']: a for a in A}
NN = lambda t: re.sub(r'\s+', ' ', t).strip()


def text(a):
    return '\n'.join(((ap['n'] + ' ') if ap['n'] else '') + ap['t'] for ap in a['apartats'])


def aplica(nous, per, data, nota):
    for b in nous:
        a = per_n.get(b['n'])
        if a is None:          # article nou: es posa al final del seu títol
            b = {**b, 'pagina': None, 'historial': [{'per': per, 'data': data, 'tipus': 'nou', 'nota': nota}]}
            for k in ('titol_doc', 'capitol', 'seccio'):
                b[k] = A[-1][k] if not b.get(k) else b[k]
            A.append(b); per_n[b['n']] = b
            continue
        a.setdefault('historial', []).append({'per': per, 'data': data, 'tipus': 'modificat', 'abans': a['apartats'],
                                              **({'titol_abans': a['titol']} if a['titol'] != b['titol'] else {}), 'nota': nota})
        a['apartats'], a['titol'] = b['apartats'], b['titol'] or a['titol']


# ---- M2023B
nous = articles(pymupdf.open(sys.argv[1]), 4, 18)
for b in nous:
    b['titol_doc'] = b['capitol'] = b['seccio'] = ''
aplica(nous, 'M2023B', '2023-11-29', "Modificació del 22-11-2023 (BOPA núm. 146 del 29-11-2023): text nou de l'article.")

# ---- M2025B (OCR revisat)
F25 = os.path.join(os.path.dirname(__file__), 'sant-julia-2025b.json')
if os.path.exists(F25):
    aplica(json.load(open(F25, encoding='utf-8')), 'M2025B', '2025-07-02',
           "Modificació del 25-6-2025 (BOPA núm. 80 del 2-7-2025): normes del sòl urbà (parcel·la mínima, densitat i edificabilitat).")

# ---- en tràmit
TRAMIT = {
    'P2026A': ([14, 22, 70, 72, 84, 89, 92, 100, 145], "Acord provisional del 23-7-2026 (BOPA núm. 85): en tràmit una modificació d'aquest article "
               "(cessió obligatòria del 10 % al 15 %, aparcaments, usos provisionals amb 5.000 m² de terreny lliure). Encara no és definitiva."),
    'P2026B': ([26, 43], "Acord provisional del 24-9-2026 (BOPA núm. 111): en tràmit una modificació d'aquest article per crear el sistema "
               "d'ordenació per definició volumètrica (àmbits OV-1 a OV-4, nou article 66 bis). Encara no és definitiva."),
}
for per, (ns, nota) in TRAMIT.items():
    for n in ns:
        if n in per_n:
            per_n[n].setdefault('en_tramit', []).append({'per': per, 'nota': nota})

A.sort(key=lambda a: (int(re.match(r'\d+', str(a['n'])).group()), str(a['n'])))
for a in A:
    a['text'] = text(a)
json.dump(A, open(f'{D}/articles.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f"{len(A)} articles; modificats: {[a['n'] for a in A if a.get('historial')]}")
