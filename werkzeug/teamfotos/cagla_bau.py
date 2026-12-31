"""Teamfoto Cagla Kresic (weiße Jacke): Auf dem gelieferten Foto steht rechts neben ihr eine zweite Frau.
Sie wird entfernt, damit Cagla mittig in der Karte sitzen kann. In die Lücke kommt echter Hintergrund aus demselben
Foto (das Geländer läuft hinter der zweiten Frau weiter). Wie bei Benjamin: Hintergrund weichgezeichnet und
abgedunkelt; Cagla selbst bleibt unverändert, wird nur auf das Doppelte vergrößert und leicht nachgeschärft.

Die Personenmasken erzeugt freistellen.py (Modelle isnet-general-use und u2net_human_seg).
Aufruf: cagla_bau.py <Ausgabe.jpg>
"""
import sys
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import binary_dilation, binary_erosion
import mitte

QUELLE = '/mnt/user-data/uploads/d26ddad0-image.jpg'    # von Philip am 31.12.2026 geliefert, 1200×800
MASKEN = ('/home/claude/benni/cagla_isnet.png', '/home/claude/benni/cagla_person.png')   # automatische Personenmasken (beide Frauen)

# Caglas Seite: oben durch den Hintergrund zwischen den Köpfen, dann an ihrer Faust, ihrem Ärmel und der Jackenkante entlang
FAUST = [(650, 348), (651, 357), (652, 365), (655, 370), (658, 375), (661, 381), (663, 388), (662, 394), (661, 400)]
AERMEL = [(668, 404), (674, 410), (680, 418), (685, 426), (689, 434), (692, 442)]   # bis dorthin ist der weiße Stoff zu sehen, daneben liegen ihre Haare darüber
UNTEN = [(692, 447), (688, 452), (680, 456), (672, 458), (668, 459), (664, 466), (659, 476), (655, 485), (652, 494),
         (651, 505), (650, 520), (650, 560), (648, 570), (645, 585), (646, 600), (600, 650), (560, 800)]
BEHALTEN = [(0, 0), (648, 0), (648, 330)] + FAUST + AERMEL + UNTEN + [(0, 800)]
AUSSCHNITT = (333, 12, 753, 500)                       # 420×488, Kopf mittig
WEICH, HELL = 5.0, 0.66                                # wie bei Benjamin
VERSATZ = (300, 28)                                    # echter Hintergrund für die Lücke: 300 Pixel weiter rechts, 28 höher (Geländer läuft schräg)


def bauen(faktor=2, schaerfe=0.5, weich=WEICH, hellig=HELL, roh=False, ausschnitt=AUSSCHNITT, versatz=VERSATZ):
    q = mitte.laden(QUELLE)
    bild = np.asarray(q, dtype=np.float32)
    h, b = bild.shape[:2]
    isnet = np.asarray(Image.open(MASKEN[0]).split()[-1], dtype=np.float32) / 255.0
    person = np.zeros((h, b), bool)
    for m in MASKEN:
        person |= np.asarray(Image.open(m).split()[-1]) > 40
    behalten = mitte.flaeche((b, h), BEHALTEN)
    # Hintergrund: ohne beide Personen schätzen und in die Lücke fortsetzen
    gueltig = ~binary_dilation(person, iterations=8)
    grund = mitte.fortsetzen(bild, gueltig.astype(np.float32))
    if versatz:
        # Hinter der zweiten Frau läuft dasselbe Geländer weiter wie rechts von ihr: echten Hintergrund von dort übernehmen
        dx, dy = versatz
        von = np.zeros_like(bild); ok = np.zeros((h, b), bool)
        ys, xs = np.mgrid[0:h, 0:b]
        qy, qx = ys - dy, xs + dx
        drin = (qy >= 0) & (qy < h) & (qx >= 0) & (qx < b)
        von[drin] = bild[qy[drin], qx[drin]]
        ok[drin] = binary_erosion(gueltig, iterations=3)[qy[drin], qx[drin]]
        ziel = (~gueltig) & ok & (xs >= 640) & (xs <= 800)
        wc = (mitte.weich(ziel.astype(np.float32), 5.0) * ok)[..., None]
        grund = grund * (1.0 - wc) + von * wc
    echt = mitte.weich(gueltig.astype(np.float32), 3.0)[..., None]
    grund = bild * echt + grund * (1.0 - echt)         # wo echter Hintergrund ist, bleibt er (weicher Übergang)
    if weich > 0:
        grund = mitte.weich(grund, weich)
    grund = grund * hellig
    # Cagla: automatische Maske, an der Grenze zur zweiten Frau die nachgezeichnete Kante
    alpha = Image.fromarray((isnet * behalten * 255).astype(np.uint8))
    gr = (b * faktor, h * faktor)
    m = alpha.filter(ImageFilter.MinFilter(3)).resize(gr, Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.9 * faktor))
    m = np.asarray(m, dtype=np.float32)[..., None] / 255.0
    def gross(a, wie):
        return np.asarray(Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8)).resize(gr, wie), dtype=np.float32) if faktor != 1 else a
    src = gross(bild, Image.LANCZOS)
    hg = gross(grund, Image.BICUBIC)
    if schaerfe > 0:
        src = np.clip(src + schaerfe * (src - mitte.weich(src, 0.7 * faktor)), 0, 255)
    aus = src * m + hg * (1.0 - m)
    im = Image.fromarray(np.clip(aus + 0.5, 0, 255).astype(np.uint8))
    return im if roh else im.crop(tuple(v * faktor for v in ausschnitt))


if __name__ == '__main__':
    mitte.speichern(bauen(), sys.argv[1])
