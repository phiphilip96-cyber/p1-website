"""Teamfotos Giuseppe und Chris: Zuschnitt aus Philips Bildschirmfotos (Instagram-Ansicht, 31.12.2026).
Die Einblendungen der App (Zähler oben rechts, Lautsprecher unten rechts, Rand unten) liegen außerhalb des Ausschnitts.
Farben: Die Bildschirmfotos sind in Display P3 – hier nach sRGB umgerechnet. Sonst nichts verändert."""
import io, sys
from PIL import Image, ImageCms

BILDER = {
    'team-giuseppe-barletta.jpg': ('/mnt/user-data/uploads/0ae81114-image.jpg', (265, 12, 1015, 884)),
    'team-chris.jpg':             ('/mnt/user-data/uploads/6a91618a-image.jpg', (266, 2, 1036, 897)),
}

def laden(pfad):
    im = Image.open(pfad)
    icc = im.info.get('icc_profile')
    im = im.convert('RGB')
    if icc:
        im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile('sRGB'),
                                       renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC, outputMode='RGB')
    return im

if __name__ == '__main__':
    ziel = sys.argv[1]
    for name, (pfad, box) in BILDER.items():
        b = laden(pfad).crop(box)
        b.save(f'{ziel}/{name}', quality=92, optimize=True, progressive=True, subsampling=0)
        print(name, b.size, round(b.width / b.height, 3))
