# -*- coding: utf-8 -*-
"""Escaldes-Engordany: el joc de plànols d'ordenació consolidat del POUPEE.

Els annexos de plànols de les modificacions són fulls sencers que substitueixen el full del 2018 (la III modificació
torna a publicar els fulls O4.a, O4.b, O4.c i O.10). El plànol consolidat de cada full és, doncs, la darrera versió
aprovada definitivament. Per revisar cada substitució, el guió alinea el full nou amb el del 2018 (ORB + homografia
amb OpenCV), en marca les zones que canvien i escriu una làmina «abans / després» de cada zona.

Escriu:
  - norma/escaldes/planols.json: els fulls, la versió vigent de cada un, l'historial amb les zones canviades
    (coordenades relatives al full, 0–1) i el que queda pendent;
  - static/escaldes/planols/<full>.webp: la imatge reduïda de la versió vigent dels fulls d'ordenació (no els PDF);
  - DIRECTORI_REVISIO/<full>.jpg i <full>-zones.jpg: el full amb les zones marcades i les làmines abans/després.

    python3 scripts/escaldes/planols.py DIRECTORI_PLANOLS DIRECTORI_ANNEXOS DIRECTORI_REVISIO

DIRECTORI_PLANOLS té els PDF de la carpeta «incial» (o1.pdf … o12.pdf); DIRECTORI_ANNEXOS, els de les modificacions.
"""
import io, json, os, re, sys
import cv2, numpy as np, pymupdf
from PIL import Image

PL, AN, REV = sys.argv[1:4]
os.makedirs(REV, exist_ok=True)
os.makedirs('static/escaldes/planols', exist_ok=True)

# (full, títol, escala, pdf del 2018, pàgina, imatge a la web)
FULLS = [
    ('O.1', 'Qualificació del sòl no urbanitzable', '1:17.000', 'o1', 0, True),
    ('O.2', 'Classificació del sòl urbà i urbanitzable', '1:5.000', 'o2', 0, True),
    ('O.3', "Delimitació de les unitats d'actuació", '1:5.000', 'o3', 0, True),
    ('O3.1', 'Classificació del sòl: sòl urbà consolidat', '1:5.000', 'o3', 1, True),
    ('O3.2', 'Classificació del sòl: sòl urbà no consolidat', '1:5.000', 'o3', 2, True),
    ('O3.3', 'Classificació del sòl: sòl urbanitzable', '1:5.000', 'o3', 3, True),
    ('O.4', "Zonificació del sòl urbà i urbanitzable (full de conjunt)", '1:5.000', 'o4', 0, True),
    ('O4.a', 'Zonificació del sòl urbà i urbanitzable (full A)', '1:2.500', 'o4', 1, True),
    ('O4.b', 'Zonificació del sòl urbà i urbanitzable (full B)', '1:2.500', 'o4', 2, True),
    ('O4.c', 'Zonificació del sòl urbà i urbanitzable (full C)', '1:2.500', 'o4', 3, True),
    ('O4.d', 'Zonificació del sòl urbà i urbanitzable (full D)', '1:2.500', 'o4', 4, True),
    ('O.5', 'Sistema viari', '1:5.000', 'o5', 0, True),
    ('O.6', 'Sistemes generals', '1:5.000', 'o6', 0, True),
    ('O.7', 'Catàleg (full de conjunt)', '', 'o7', 0, False),
    ('O7.A', 'Catàleg (full A)', '', 'o7', 1, False),
    ('O7.B', 'Catàleg (full B)', '', 'o7', 2, False),
    ('O7.C', 'Catàleg (full C)', '', 'o7', 3, False),
    ('O7.D', 'Catàleg (full D)', '', 'o7', 4, False),
    ('O8.1', 'Xarxes bàsiques: àmbit de la conca', '', 'o8', 0, False),
    *[(f'O8.2{x}', f'Xarxa bàsica de subministrament d\'aigua{" (full " + x + ")" if x else ""}', '1:2.500' if x else '1:5.000', 'o8', i, False)
      for i, x in enumerate(['', 'A', 'B', 'C', 'D'], 1)],
    ('O8.3', 'Xarxa bàsica de subministrament d\'electricitat (conjunt)', '1:5.000', 'o8', 6, False),
    *[(f'O8.3{x}', f'Xarxa bàsica de subministrament d\'electricitat (full {x})', '1:2.500', 'o8', i, False) for i, x in enumerate('ABCD', 7)],
    ('O8.4', 'Xarxa bàsica de telecomunicacions (conjunt)', '1:5.000', 'o8', 11, False),
    *[(f'O8.4{x}', f'Xarxa bàsica de telecomunicacions (full {x})', '1:2.500', 'o8', i, False) for i, x in enumerate('ABCD', 12)],
    *[(f'O8.5{x}', f'Xarxa bàsica de sanejament{" (full " + x + ")" if x else " (conjunt)"}', '1:2.500' if x else '1:5.000', 'o8', i, False)
      for i, x in enumerate(['', 'A', 'B', 'C', 'D'], 16)],
    ('O.9', "Unitats d'actuació sobre vista aèria", '1:5.000', 'o9', 0, True),
    ('O.10', 'Edificacions afectades (fora d\'ordenació)', '1:5.000', 'o10', 0, True),
    ('O.11', "Hàbitats i riscos de les unitats d'actuació", '1:5.000', 'o11', 0, True),
    ('O.12', 'Plànol resum', '1:5.000', 'o12', 0, True),
]
# fulls substituïts per modificacions definitives: (full, modificació, data, annex, què canvia)
SUBST = [
    ('O4.a', 'M03', '2019-08-19', 'm3a4.pdf', "III modificació, annex 4: límits de les UA-SUble-13 i 14 i del PA-10, de la UA-SUble-08 i de "
                                               "les UA-SUble-07.1 i 07.2 amb la UA-SUC-03. Algunes zones marcades només canvien el traç del "
                                               "límit parroquial.", 'revisat'),
    ('O4.b', 'M03', '2019-08-19', 'm3a3.pdf', "III modificació, annex 3: el sòl sense designació específica (8e) del voltant de la "
                                               "UA-SUC-1.15, entre les UA-SUble-38 i 44 (Engolasters), passa a la clau 4b.", 'revisat'),
    ('O4.c', 'M03', '2019-08-19', 'm3a5.pdf', "III modificació, annex 5: nova subzona 5a.1 a les UA-SUNC-08 i 09 i al costat de la "
                                               "UA-SUble-25 (Obac), nous límits d'aquestes unitats i una peça de clau 1a al nucli d'Engordany.", 'revisat'),
    ('O.10', 'M03', '2019-08-19', 'm3a7.pdf', "III modificació, annex 7: edificacions fora d'ordenació (UA-SUC-1.3, 1.5, 1.13 i 1.15; "
                                               "Hortalets de Ribot 6 i 8). El full nou està redibuixat sencer: la comparació automàtica no "
                                               "aïlla els canvis i cal revisar-lo a mà.", 'pendent de revisió manual'),
    ('O.5', 'M07', '2022-06-08', 'm7a1.pdf', "VII modificació, annex 1: sistema viari (alineacions). La CTU en va excloure el cul de sac "
                                              "de la Plana i el de Sacalma, les escales del Falgueró i del carrer Peces Caldes i l'avinguda "
                                              "de les Escoles: on el full ho dibuixi, no és vigent.", 'revisat'),
    ('O.12', 'M07', '2022-06-08', 'm7a2.pdf', 'VII modificació, annex 2: plànol resum.', 'revisat'),
    ('O.10', 'M07', '2022-06-08', 'm7a3.pdf', "VII modificació, annex 3: l'avinguda del Pessebre 1 i 1b passen a fora d'ordenació.", 'revisat'),
]
NOTES = {
    'O4.c': ["II modificació (acord del 4-2-2019): l'Hotel Panorama (carrer de l'Obac 64) i el seu terreny passen a la clau 5a. La II no publica plànol. Al full O4.c (2018 i III) la parcel·la de l'hotel, al costat del PA-06 a la carretera de l'Obac, ja és 5a: recollit (ubicació confirmada per l'usuari)."],
}
PENDENTS = {}
for f in ('O.2', 'O.3', 'O3.2', 'O3.3', 'O.4', 'O.9'):
    PENDENTS.setdefault(f, []).append("La III modificació canvia límits d'unitats als fulls O4.a i O4.c però no torna a publicar "
                                      "aquest full: on no coincideixin, val el full O4 modificat.")
for f in ('O.3', 'O3.1', 'O4.a', 'O4.b', 'O4.c', 'O.12'):
    PENDENTS.setdefault(f, []).append("La V (2019) i la IX (2024) modifiquen límits d'unitats (PA-06, PA-14 suprimit, UA-SUC-1.3, 1.5, "
                                      "1.11, Can Diumenge, UA-SUC-1.4 i UA-SUble-28) només amb plànols de fitxa: val la fitxa.")
TRAMIT = {}

DPI = 60


def img(pdf, i, dpi=DPI):
    p = pymupdf.open(pdf)[i]
    pix = p.get_pixmap(dpi=dpi)
    return np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, pix.n)[:, :, :3].copy()


def compara(A, B):
    """B alineat sobre A i les zones que canvien (x, y, w, h en píxels de A)"""
    ga, gb = cv2.cvtColor(A, cv2.COLOR_RGB2GRAY), cv2.cvtColor(B, cv2.COLOR_RGB2GRAY)
    orb = cv2.ORB_create(20000)
    ka, da = orb.detectAndCompute(ga, None)
    kb, db = orb.detectAndCompute(gb, None)
    m = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(db, da), key=lambda x: x.distance)[:3000]
    H, inl = cv2.findHomography(np.float32([kb[x.queryIdx].pt for x in m]), np.float32([ka[x.trainIdx].pt for x in m]), cv2.RANSAC, 3.0)
    Bw = cv2.warpPerspective(B, H, (A.shape[1], A.shape[0]), borderValue=(255, 255, 255))
    d = cv2.absdiff(cv2.GaussianBlur(A, (3, 3), 0), cv2.GaussianBlur(Bw, (3, 3), 0)).max(axis=2)
    mask = (d > 35).astype(np.uint8)
    h, w = mask.shape
    mask[int(h * .865):, :] = 0                                  # caixetí i llegenda
    mask[:, :int(w * .03)] = 0; mask[:, int(w * .975):] = 0; mask[:int(h * .035), :] = 0
    mask[:int(h * .07), :int(w * .1)] = 0                        # rètol «Annex N»
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    mask = cv2.dilate(mask, np.ones((25, 25), np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats(mask)
    caixes = sorted([tuple(int(v) for v in st[k][:4]) for k in range(1, n) if st[k][4] > 2500], key=lambda c: -c[2] * c[3])
    return Bw, caixes, int(inl.sum()), len(m)


def webp(arr, fitxer, amplada=2600):
    im = Image.fromarray(arr)
    if im.width > amplada:
        im = im.resize((amplada, round(im.height * amplada / im.width)), Image.LANCZOS)
    im.save(fitxer, 'WEBP', quality=55, method=6)


per_full = {f[0]: f for f in FULLS}
out = []
for full, titol, escala, pdf, pag, web in FULLS:
    e = {'full': full, 'titol': titol, 'escala': escala, 'font_2018': {'document': f'Plànols d\'ordenació {re.sub(r"\D", "", pdf)}', 'pagina': pag + 1},
         'vigent': 'REV1', 'historial': []}
    ant_pdf, ant_pag, ant_nom = os.path.join(PL, pdf + '.pdf'), pag, '2018'
    for _, mod, data, annex, nota, revisio in [x for x in SUBST if x[0] == full]:
        nou_pdf = os.path.join(AN, annex)
        A, B = img(ant_pdf, ant_pag), img(nou_pdf, 0)
        Bw, caixes, inl, nm = compara(A, B)
        H, W = A.shape[:2]
        if revisio != 'revisat':
            caixes = []
        zones = [[round(x / W, 3), round(y / H, 3), round(w / W, 3), round(h / H, 3)] for x, y, w, h in caixes]
        e['vigent'] = mod
        e['historial'].append({'per': mod, 'data': data, 'annex': annex, 'nota': nota, 'revisio': revisio, 'compara_amb': ant_nom,
                               'alineacio': f'{inl}/{nm} punts', 'zones_canviades': zones})
        nomr = f'{full}-{mod}'
        vis = (Bw * .85 + 255 * .15).astype(np.uint8)
        for k, (x, y, w, h) in enumerate(caixes, 1):
            cv2.rectangle(vis, (x, y), (x + w, y + h), (220, 0, 0), 3)
            cv2.putText(vis, str(k), (x + 4, y + 28), cv2.FONT_HERSHEY_SIMPLEX, 1, (220, 0, 0), 2)
        Image.fromarray(vis).save(os.path.join(REV, f'{nomr}.jpg'), quality=70)
        A2, B2 = img(ant_pdf, ant_pag, 150), img(nou_pdf, 0, 150)
        Bw2, _, _, _ = compara(A2, B2)
        f2 = 150 / DPI
        trossos = []
        for k, (x, y, w, h) in enumerate(caixes[:10], 1):
            m = 40
            X0, Y0 = max(0, int((x - m) * f2)), max(0, int((y - m) * f2))
            X1, Y1 = min(A2.shape[1], int((x + w + m) * f2)), min(A2.shape[0], int((y + h + m) * f2))
            a, b = A2[Y0:Y1, X0:X1], Bw2[Y0:Y1, X0:X1]
            fila = np.hstack([a, np.full((a.shape[0], 12, 3), 255, np.uint8), b])
            cap = np.full((34, fila.shape[1], 3), 255, np.uint8)
            cv2.putText(cap, f'{full} zona {k}: {ant_nom} (esquerra) / {mod} (dreta)', (6, 24), cv2.FONT_HERSHEY_SIMPLEX, .7, (0, 0, 0), 2)
            trossos.append(np.vstack([cap, fila]))
        if trossos:
            amp = max(t.shape[1] for t in trossos)
            trossos = [np.hstack([t, np.full((t.shape[0], amp - t.shape[1], 3), 255, np.uint8)]) for t in trossos]
            lam = Image.fromarray(np.vstack(trossos))
            if lam.width > 2400:
                lam = lam.resize((2400, round(lam.height * 2400 / lam.width)))
            lam.save(os.path.join(REV, f'{nomr}-zones.jpg'), quality=72)
        print(f'{full}: {mod} (sobre {ant_nom}) · {len(caixes)} zones · alineació {inl}/{nm}')
        ant_pdf, ant_pag, ant_nom = nou_pdf, 0, mod
    if web:
        webp(img(ant_pdf, ant_pag, 110), f'static/escaldes/planols/{full}.webp')
    if web:
        e['imatge'] = f'static/escaldes/planols/{full}.webp'
    if full in PENDENTS:
        e['pendent'] = PENDENTS[full]
    if full in NOTES:
        e['notes'] = NOTES[full]
    if full in TRAMIT:
        e['en_tramit'] = TRAMIT[full]
    out.append(e)

json.dump({'_nota': "Plànols d'ordenació del POUPEE: versió vigent de cada full (REV1 = primera revisió del 2018; Mnn = full "
                    "substituït per la modificació). Generat per scripts/escaldes/planols.py. Les zones canviades són "
                    "rectangles relatius al full [x, y, amplada, alçada] trobats comparant el full nou amb el del 2018.",
           'fulls': out}, open('norma/escaldes/planols.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'{len(out)} fulls; substituïts: {len(SUBST)}; amb pendents: {len(PENDENTS)}')

# la vista en markdown (per llegir-la al repositori)
md = ['# Plànols d\'ordenació del POUPEE (Escaldes-Engordany)\n',
      '> Generat per `scripts/escaldes/planols.py` a partir de `planols.json`. No s\'edita a mà.\n',
      'Cada full és la darrera versió aprovada definitivament: el del 2018 (REV1) o el que ha publicat una modificació. '
      'Les imatges són reduïdes; els PDF originals són a la carpeta del Drive.\n',
      '| Full | Títol | Escala | Versió vigent | Canvis | Pendent / en tràmit |', '|---|---|---|---|---|---|']
for e in out:
    canvis = '; '.join(f'{h["per"]} ({h["data"]}): {h["nota"]}' for h in e['historial'])
    pend = ' '.join(e.get('notes', []) + e.get('pendent', []) + e.get('en_tramit', []))
    nom = f'[{e["full"]}](../../{e["imatge"]})' if e.get('imatge') else e['full']
    md.append(f'| {nom} | {e["titol"]} | {e["escala"]} | {e["vigent"]} | {canvis} | {pend} |')
open('norma/escaldes/planols.md', 'w', encoding='utf-8').write('\n'.join(md) + '\n')
