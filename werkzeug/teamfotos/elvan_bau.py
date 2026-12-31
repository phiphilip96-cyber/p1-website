"""Teamfoto Elvan Ibar (blaue Handschuhe): Auf dem gelieferten Foto steht rechts neben ihr eine zweite Frau,
vor der Elvan die Faust hebt. Sie wird entfernt, damit Elvan mittig in der Karte sitzen kann. Der unscharfe, dunkle
Hintergrund wird in die Lücke fortgesetzt. Elvan selbst bleibt unverändert (Originalpixel).

Die Personenmasken erzeugt freistellen.py (Modelle isnet-general-use und u2net_human_seg).
Aufruf: elvan_bau.py <Ausgabe.jpg>
"""
import sys
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import distance_transform_edt, binary_dilation
import mitte

QUELLE = '/mnt/user-data/uploads/5b1334b0-image.jpg'   # von Philip am 31.12.2026 geliefert, 1600×1066
MASKEN = ('/home/claude/benni/elvan_isnet.png', '/home/claude/benni/elvan_person.png')   # automatische Personenmasken (beide Frauen)

# Linker Rand der zweiten Frau (Haare, Ärmel), rund 12 Pixel in den Hintergrund versetzt; darunter die linke Kante der Bandage
GRENZE = [(1203, 0), (1195, 20), (1187, 40), (1180, 60), (1175, 80), (1172, 100), (1171, 120), (1172, 160), (1174, 200),
          (1166, 220), (1158, 240), (1152, 260), (1149, 280), (1142, 300), (1131, 320), (1115, 340), (1100, 360), (1093, 380),
          (1093, 420), (1083, 440), (1079, 460), (1090, 480), (1108, 497), (1108, 560), (1114, 580), (1128, 602), (1146, 628),
          (1146, 1066)]
# Elvans erhobener Arm vor der zweiten Frau: Faust, Handschuh, Bandage, Unterarm, Ellbogen – von Hand nachgezeichnet
ARM = [(1150, 617), (1154, 610), (1158, 598), (1160, 585), (1159, 570), (1155, 560), (1150, 555),
       (1146, 545), (1141, 531), (1137, 518), (1135, 505), (1136, 497), (1140, 488), (1145, 478), (1150, 468), (1156, 454), (1163, 441), (1170, 433),
       (1183, 429), (1198, 429), (1212, 432), (1227, 437), (1241, 445), (1252, 454), (1261, 465), (1271, 470), (1279, 480), (1285, 494), (1289, 510),
       (1291, 526), (1288, 541), (1281, 553), (1274, 563), (1266, 572), (1260, 580), (1254, 590), (1248, 600),
       (1246, 625), (1244, 650), (1240, 662), (1239, 690), (1228, 703),
       (1222, 722), (1221, 760), (1219, 780), (1216, 800), (1210, 820), (1204, 840), (1200, 860), (1196, 880), (1189, 895),
       (1180, 905), (1168, 911), (1158, 915), (1150, 918), (1130, 914), (1130, 640)]
# Unscharfer Zuschauer im Hintergrund zwischen Elvans Schulter und ihrer Faust (Gesicht und Ohr): wird abgedunkelt
ZUSCHAUER = [(985, 500), (1118, 498), (1152, 560), (1170, 625), (1156, 708), (1130, 730), (1095, 704), (1040, 644), (985, 562)]
ZUSCHAUER_HELL = 0.55
DUNKEL = np.array([26.0, 24.0, 24.0], dtype=np.float32)     # Ton, auf den der ergänzte Hintergrund weit weg vom echten zuläuft
AUSSCHNITT = (495, 15, 1315, 945)


def grenze_x(h):
    """x der Grenze je Bildzeile."""
    ys = np.array([p[1] for p in GRENZE], dtype=np.float32); xs = np.array([p[0] for p in GRENZE], dtype=np.float32)
    return np.interp(np.arange(h), ys, xs)


def waagrecht(bild, voll, h, b, bis=(430, 480), laenge=70.0):
    """Oberhalb der Faust grenzt echter Hintergrund an die Lücke. Seine Farbe an der Grenze läuft nach rechts aus,
    damit Geländer und Lichter nicht an der früheren Kontur abbrechen."""
    gx = grenze_x(h)
    aus = voll.copy()
    xx = np.arange(b, dtype=np.float32)
    streifen = np.zeros((h, b, 3), np.float32); anteil = np.zeros((h, b), np.float32)
    for y in range(bis[1]):
        x0 = int(gx[y])
        farbe = bild[y, x0 - 12:x0 - 3].mean(axis=0)
        streifen[y, x0 - 3:] = farbe
        anteil[y] = np.where(xx >= x0 - 3, np.exp(-np.maximum(xx - x0, 0) / laenge), 0.0) * float(1.0 - mitte.stufe(np.float32(y), bis[0], bis[1]))
    # senkrecht leicht glätten – mit dem Anteil vorab multipliziert, sonst dunkelt die schräge Grenze nach
    vor = np.dstack([mitte.gaussian_filter(streifen[..., i] * anteil, sigma=(2.5, 0)) for i in range(3)])
    anteil = mitte.gaussian_filter(anteil, sigma=(2.5, 0))[..., None]
    return aus * (1.0 - anteil) + vor


def bauen(ausschnitt=AUSSCHNITT, roh=False, zuschauer=ZUSCHAUER_HELL):
    q = mitte.laden(QUELLE)
    bild = np.asarray(q, dtype=np.float32)
    h, b = bild.shape[:2]
    person = np.zeros((h, b), bool)
    for m in MASKEN:
        person |= np.asarray(Image.open(m).split()[-1]) > 40
    arm = mitte.flaeche((b, h), ARM)
    links = mitte.flaeche((b, h), [(0, 0)] + GRENZE + [(0, h)])
    # echter Hintergrund = weder Person (großzügig) noch rechts der Grenze
    gueltig = (~binary_dilation(person, iterations=10)) & (links > 0.99)
    voll = mitte.fortsetzen(bild, gueltig.astype(np.float32))
    voll = waagrecht(bild, voll, h, b)
    weit = distance_transform_edt(~gueltig).astype(np.float32)
    t = mitte.stufe(weit, 25.0, 190.0)[..., None]
    grund = voll * (1.0 - t) + DUNKEL * t
    grund = grund + mitte.koernung(bild.shape, mitte.rauschmass(bild, gueltig))
    # behalten: alles links der Grenze (weicher Übergang) und der Arm (scharfe Kante, einen Pixel nach innen)
    k_links = mitte.weich(links, 4.0)
    k_arm = np.asarray(Image.fromarray((arm * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.7)),
                       dtype=np.float32) / 255.0
    k = np.maximum(k_links, k_arm)[..., None]
    aus = bild * k + grund * (1.0 - k)
    if zuschauer < 1.0:
        huelle = mitte.weich(mitte.flaeche((b, h), ZUSCHAUER), 12.0)
        elvan = Image.open(MASKEN[0]).split()[-1].filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.6))
        schutz = np.maximum(np.asarray(elvan, dtype=np.float32) / 255.0 * (links > 0.5), k_arm)    # nur Elvan: links der Grenze und ihr Arm
        aus = aus * (1.0 - (1.0 - zuschauer) * (huelle * (1.0 - schutz))[..., None])
    im = Image.fromarray(np.clip(aus + 0.5, 0, 255).astype(np.uint8))
    return im if roh else im.crop(ausschnitt)


if __name__ == '__main__':
    mitte.speichern(bauen(roh='roh' in sys.argv), sys.argv[1])
