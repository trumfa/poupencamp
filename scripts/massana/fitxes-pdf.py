# -*- coding: utf-8 -*-
"""La Massana: un PDF per fitxa (static/massana/fitxes/<id>.pdf), perquè la web el serveixi ella mateixa en lloc d'enllaçar
el Drive (com Canillo).

Les fitxes dels documents 05a, 05b i 05c són pàgines escanejades (A4 a 300 ppp, 2–3 MB cada una) i algunes pàgines de
text. Per no omplir el repositori (norma/INSTRUCCIONS.md, principi 4: res a mida completa), les pàgines escanejades es
tornen a fer a 150 ppp en JPEG (qualitat 60) i les de text es copien tal qual.

    python3 scripts/massana/fitxes-pdf.py SUC.pdf SUNC.pdf SUBLE.pdf
"""
import io, json, os, sys
import pymupdf

ARREL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
OUT = os.path.join(ARREL, 'static', 'massana', 'fitxes')
os.makedirs(OUT, exist_ok=True)
docs = {}
for p in (sys.argv[1:sys.argv.index('--prova')] if '--prova' in sys.argv else sys.argv[1:]):
    k = 'SUBLE' if 'suble' in p.lower() else 'SUNC' if 'sunc' in p.lower() else 'SUC'
    docs[k] = pymupdf.open(p)
fitxes = json.load(open(os.path.join(ARREL, 'norma', 'massana', 'fitxes.json'), encoding='utf-8'))
PROVA = sys.argv[sys.argv.index('--prova') + 1:] if '--prova' in sys.argv else None
total = 0
for f in fitxes:
    if PROVA and f['nom'] not in PROVA: continue
    d = docs[f['cls']]
    nou = pymupdf.open()
    for pg in (f.get('pagines') or [f['pagina']]):
        p = d[pg - 1]
        escanejada = any(im[2] >= 1500 or im[3] >= 1500 for im in p.get_images(full=True))      # amb la pàgina escanejada
        if not escanejada:
            nou.insert_pdf(d, from_page=pg - 1, to_page=pg - 1)
            continue
        pm = p.get_pixmap(dpi=120)
        jpg = pm.tobytes('jpeg', jpg_quality=50)
        q = nou.new_page(width=p.rect.width, height=p.rect.height)
        q.insert_image(q.rect, stream=jpg)
    fn = os.path.join(OUT, f"{f['id']}.pdf")
    nou.save(fn, garbage=4, deflate=True)
    total += os.path.getsize(fn)
print(f'{len(os.listdir(OUT))} PDF a static/massana/fitxes/ ({total / 1e6:.1f} MB)')
