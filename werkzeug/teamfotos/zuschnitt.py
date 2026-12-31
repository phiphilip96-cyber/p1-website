"""Teamfotos aus Philips Bildern vom 31.12.2026: nur Zuschnitt – an den Personen wird nichts verändert.

- Giuseppe, Chris: Bildschirmfotos einer Instagram-Ansicht. Die Einblendungen der App (Zähler oben rechts, Lautsprecher
  unten rechts, Rand unten) liegen außerhalb des Ausschnitts; die Farben werden von Display P3 nach sRGB umgerechnet.
- Elvan, Cagla: Fotos von einer Veranstaltung, auf denen jeweils eine zweite Person steht. Der Ausschnitt endet rechts
  vor dieser Person – deshalb sitzt das Gesicht nicht mittig, und bei Elvan ist die erhobene linke Hand nicht im Bild.
- Cagla: Das gelieferte Bild ist klein (1200×800, im Ausschnitt 420×488). Wie bei Benjamin (portrait.py) wird einmal
  sauber auf das Doppelte vergrößert und leicht nachgeschärft, damit Handys nicht selbst hochrechnen müssen.

Aufruf: zuschnitt.py <Zielordner>
"""
import io, sys
import numpy as np
from PIL import Image, ImageCms
from scipy.ndimage import gaussian_filter

U = '/mnt/user-data/uploads/'
BILDER = {   # Zieldatei: (Quelle, Ausschnitt links/oben/rechts/unten, Vergrößerung, Schärfe)
    'team-giuseppe-barletta.jpg': (U + '0ae81114-image.jpg', (265, 12, 1015, 884), 1, 0),
    'team-chris.jpg':             (U + '6a91618a-image.jpg', (266, 2, 1036, 897), 1, 0),
    'team-elvan-ibar.jpg':        (U + '5b1334b0-image.jpg', (400, 25, 1095, 833), 1, 0),
    'team-cagla-kresic.jpg':      (U + 'd26ddad0-image.jpg', (228, 12, 648, 500), 2, 0.5),
}


def laden(pfad):
    im = Image.open(pfad)
    icc = im.info.get('icc_profile')
    im = im.convert('RGB')
    if icc:
        im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile('sRGB'),
                                       renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC, outputMode='RGB')
    return im


def gross(im, faktor, schaerfe):
    """Auf das faktor-Fache vergrößern (Lanczos) und unscharf maskieren – wie die Person in portrait.py."""
    if faktor == 1:
        return im
    a = np.asarray(im.resize((im.width * faktor, im.height * faktor), Image.LANCZOS), dtype=np.float32)
    if schaerfe > 0:
        w = np.dstack([gaussian_filter(a[..., i], sigma=0.7 * faktor, mode='nearest') for i in range(3)])
        a = a + schaerfe * (a - w)
    return Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8))


if __name__ == '__main__':
    ziel = sys.argv[1]
    nur = sys.argv[2:]
    for name, (pfad, box, faktor, schaerfe) in BILDER.items():
        if nur and name not in nur:
            continue
        b = gross(laden(pfad).crop(box), faktor, schaerfe)
        b.save(f'{ziel}/{name}', quality=92, optimize=True, progressive=True, subsampling=0)
        print(name, b.size, round(b.width / b.height, 3))
