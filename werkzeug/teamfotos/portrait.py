"""Teamfoto Benjamin Hauser für die Teamkarte: Ausschnitt aus dem gelieferten Bild (800×800), Hintergrund
weichgezeichnet und abgedunkelt. Die Person selbst wird nicht verändert (nur vergrößert und leicht nachgeschärft).

Das gelieferte Bild ist klein: Im Ausschnitt bleiben 420×488 Pixel. Damit Handys mit hoher Pixeldichte nicht selbst
(und je nach Browser unterschiedlich gut) hochrechnen, wird hier einmal sauber auf das Doppelte vergrößert.

Aufruf: portrait.py <Ausgabe.jpg|.png> [Faktor=2] [Schärfe=0.5]
"""
import sys
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter

QUELLE = '/mnt/user-data/uploads/eea5246e-image.webp'      # von Philip am 29.12.2026 geliefert (IMG_4904.webp)
MASKE = '/home/claude/bild/benni_human.png'                 # Freisteller vom 29.12.2026 (nur die Person), Alphakanal
AUSSCHNITT = (162, 110, 582, 598)                           # 420×488 im Original: Kopf bis verschränkte Arme, Person mittig
WEICH, HELL = 5.0, 0.66                                     # Hintergrund: Weichzeichner (Pixel im Original), Helligkeit


def weich(a, s):
    """Gauß-Weichzeichner (Sigma s) auf einem Float-Feld (H×B oder H×B×3), je Farbkanal."""
    if a.ndim == 2:
        return gaussian_filter(a, sigma=s, mode='nearest')
    return np.dstack([gaussian_filter(a[..., i], sigma=s, mode='nearest') for i in range(a.shape[2])])


def bauen(faktor=2, schaerfe=0.5):
    q = Image.open(QUELLE).convert('RGB')
    alpha = Image.open(MASKE).split()[-1]
    gr = (q.width * faktor, q.height * faktor)
    src = np.asarray(q.resize(gr, Image.LANCZOS) if faktor != 1 else q, dtype=np.float32)
    # Hintergrund ohne die Person schätzen – sonst blutet ihre Farbe als Schein in den Hintergrund
    aussen = 1.0 - np.asarray(alpha.filter(ImageFilter.MaxFilter(9)).resize(gr, Image.BILINEAR), dtype=np.float32) / 255.0
    gew = weich(aussen, WEICH * faktor)
    hg = weich(src * aussen[..., None], WEICH * faktor) / np.maximum(gew, 1e-3)[..., None]
    hg = np.where(gew[..., None] > 0.02, hg, weich(src, WEICH * faktor)) * HELL
    # Person: Kante einen Pixel (im Original) nach innen, dann weich
    m = alpha.filter(ImageFilter.MinFilter(3)).resize(gr, Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.9 * faktor))
    m = np.asarray(m, dtype=np.float32)[..., None] / 255.0
    person = src
    if schaerfe > 0:      # unscharf maskieren, nur auf der Person
        person = np.clip(src + schaerfe * (src - weich(src, 0.7 * faktor)), 0, 255)
    bild = person * m + hg * (1.0 - m)
    box = tuple(v * faktor for v in AUSSCHNITT)
    return Image.fromarray(np.clip(bild + 0.5, 0, 255).astype(np.uint8)).crop(box)


if __name__ == '__main__':
    ziel = sys.argv[1]
    faktor = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    schaerfe = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
    b = bauen(faktor, schaerfe)
    if ziel.endswith('.jpg'):
        b.save(ziel, quality=92, optimize=True, progressive=True, subsampling=0)
    else:
        b.save(ziel)
    print(ziel, b.size)
