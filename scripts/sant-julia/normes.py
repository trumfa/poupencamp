# -*- coding: utf-8 -*-
"""Sant Julià de Lòria: les normes urbanístiques del POUPSJL a partir d'un PDF del BOPA amb text.

La base és el text refós de les normes publicat amb el decret del 7-7-2021 (BOPA núm. 87, 4-8-2021, pàgines 9-98).
La mateixa funció llegeix els articles que substitueix el decret del 22-11-2023 (BOPA núm. 146, pàgines 4-18).

  - Es descarten la capçalera i el peu del BOPA (logo, número, data, «www.bopa.ad», dipòsit legal).
  - El text en negreta de cos 11 que comença per «Art. N.» o «Article N.» és el títol d'un article; el de cos més gran
    és un títol, capítol o secció («1. Títol primer…», «1.2. Capítol segon…», «1.2.1. Secció primera…»).
  - Els paràgrafs se separen per l'interlineat (més de 15 punts entre línies).
  - Les taules (detectades per PyMuPDF) es converteixen en un apartat per fila: «Subzona UC1 (c>7,5m) · AR: 19,50 m · …».

    python3 scripts/sant-julia/normes.py PDF PAGINA_INICI PAGINA_FI SORTIDA.json
"""
import json, re, sys
import pymupdf

NN = lambda t: re.sub(r'\s+', ' ', (t or '').replace('­', '')).strip()
ART = re.compile(r'^Art(?:icles?|\.)\.?\s*(\d+)\s*(bis)?\s*[.:]?\s*(.*)$')


def taula_files(t):
    rows = [[NN(c) for c in r] for r in t.extract()]
    if not rows:
        return []
    cap = rows[0]
    out = []
    if len(rows) == 1:
        return [' · '.join(c for c in cap if c)]
    for r in rows[1:]:
        if not any(r):
            continue
        parts = []
        for k, c in enumerate(r):
            if not c:
                continue
            h = cap[k] if k < len(cap) else ''
            parts.append(f'{h}: {c}' if h and k > 0 and h != c else c)
        out.append(' · '.join(parts))
    return out


def paragrafs(doc, p0, p1):
    """[(pàgina, tipus, text)]  tipus: 'titol' (negreta gran), 'negreta', 'text', 'taula'"""
    out = []
    for i in range(p0 - 1, p1):
        pg = doc[i]
        taules = pg.find_tables().tables
        caixes = [pymupdf.Rect(t.bbox) for t in taules]
        posades = set()
        cur, ult = None, None
        for b in pg.get_text('dict')['blocks']:
            for l in b.get('lines', []):
                x0, y0, x1, y1 = l['bbox']
                t = ''.join(s['text'] for s in l['spans'])
                if not t.strip() or y0 < 100 or y0 > 780 or x0 < 40:
                    continue
                dins = next((k for k, c in enumerate(caixes) if c.contains(pymupdf.Point((x0 + x1) / 2, (y0 + y1) / 2))), None)
                if dins is not None:
                    if dins not in posades:
                        posades.add(dins)
                        if cur: out.append(cur); cur = None
                        for f in taula_files(taules[dins]):
                            out.append([i + 1, 'taula', f])
                    continue
                sp = [s for s in l['spans'] if s['text'].strip()]
                bold = all('F5' in s['font'] or 'Bold' in s['font'] or 'Semibold' in s['font'] for s in sp)
                gran = max(s['size'] for s in sp) > 12
                tipus = 'titol' if bold and gran else 'negreta' if bold else 'text'
                if cur and cur[1] == tipus and ult is not None and 0 <= y0 - ult < 15 and not (tipus == 'negreta' and ART.match(t.strip())):
                    cur[2] += ' ' + t.strip()
                else:
                    if cur: out.append(cur)
                    cur = [i + 1, tipus, t.strip()]
                ult = y0
        if cur:
            out.append(cur)
    # un paràgraf de text que continua a la pàgina següent (no acaba en punt i el següent comença en minúscula)
    fus = []
    for p in out:
        if fus and p[1] == 'text' and fus[-1][1] == 'text' and p[0] == fus[-1][0] + 1 and not re.search(r'[.:;]$', fus[-1][2]) \
                and re.match(r'^[a-zà-ú(]', p[2]):
            fus[-1][2] += ' ' + p[2]
        else:
            fus.append(p)
    return fus


APARTAT = re.compile(r'^(\d{1,2}\.(?!\d)|[a-z]\.(?=\s)|[a-z]\)|[–\-•])\s*(.*)$')


def articles(doc, p0, p1):
    arts, cur, ctx = [], None, {'titol_doc': '', 'capitol': '', 'seccio': ''}
    for pg, tipus, t in paragrafs(doc, p0, p1):
        t = NN(t)
        if tipus == 'titol':
            if re.match(r'^\d+\.\s+T[íi]tol', t):
                ctx.update(titol_doc=t, capitol='', seccio='')
            elif re.match(r'^\d+\.\d+\.\s+Cap', t):
                ctx.update(capitol=t, seccio='')
            elif re.match(r'^\d+\.\d+\.\d+\.\s+Sec', t):
                ctx['seccio'] = t
            cur = None if re.match(r'^\d+(\.\d+)*\.\s', t) else cur
            continue
        m = ART.match(t) if tipus == 'negreta' or (re.match(r'^Article\.\s*\d+\.\s', t) and len(t) < 90) else None
        if m:
            n = int(m.group(1)) if not m.group(2) else f'{m.group(1)} bis'
            cur = {'n': n, 'titol': m.group(3).rstrip('. '), **ctx, 'pagina': pg, 'apartats': []}
            arts.append(cur)
            continue
        if cur is None:
            continue
        if tipus == 'taula':
            cur['apartats'].append({'n': '', 't': t, 'taula': True})
            continue
        mm = APARTAT.match(t)
        if mm and mm.group(2):
            cur['apartats'].append({'n': mm.group(1), 't': mm.group(2)})
        else:
            cur['apartats'].append({'n': '', 't': t})
    for a in arts:
        for ap in a['apartats']:
            if not ap.get('taula'):
                ap.pop('taula', None)
    return arts


if __name__ == '__main__':
    pdf, a, b, sortida = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    A = articles(pymupdf.open(pdf), a, b)
    json.dump(A, open(sortida, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ns = [x['n'] for x in A if isinstance(x['n'], int)]
    print(f'{len(A)} articles ({min(ns)}-{max(ns)}); falten: {sorted(set(range(min(ns), max(ns) + 1)) - set(ns))}; '
          f'repetits: {sorted(n for n in set(ns) if ns.count(n) > 1)}')
