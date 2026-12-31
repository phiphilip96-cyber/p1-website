"""Teamfotos, auf denen neben der gezeigten Person noch jemand steht: die zweite Person entfernen, den Hintergrund
dahinter ergänzen und die gezeigte Person mittig zuschneiden.

Die gezeigte Person selbst bleibt unverändert (Originalpixel). Verändert wird nur die Fläche, auf der die zweite
Person stand: Dort wird der unscharfe Hintergrund aus der Umgebung fortgesetzt.

Gemeinsame Bausteine für elvan_bau.py und cagla_bau.py.
"""
import io
import numpy as np
from PIL import Image, ImageCms, ImageDraw
from scipy.ndimage import gaussian_filter


def laden(pfad):
    """Bild als sRGB (Fotos vom iPhone liegen oft in Display P3 vor)."""
    im = Image.open(pfad)
    icc = im.info.get('icc_profile')
    im = im.convert('RGB')
    if icc:
        im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile('sRGB'),
                                       renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC, outputMode='RGB')
    return im


def flaeche(groesse, punkte, fein=4):
    """Vieleck als weiche Maske 0..1 (kantengeglättet durch feineres Raster)."""
    b, h = groesse
    m = Image.new('L', (b * fein, h * fein), 0)
    ImageDraw.Draw(m).polygon([(x * fein, y * fein) for x, y in punkte], fill=255)
    return np.asarray(m.resize((b, h), Image.BOX), dtype=np.float32) / 255.0


def weich(a, s):
    if a.ndim == 2:
        return gaussian_filter(a, sigma=s, mode='nearest')
    return np.dstack([gaussian_filter(a[..., i], sigma=s, mode='nearest') for i in range(a.shape[2])])


def stufe(x, a, b):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def fortsetzen(bild, gueltig, teiler=4, sigmas=(1.5, 3, 6, 12, 24, 48, 96, 160)):
    """Hintergrund in die Lücken fortsetzen: normierte Faltung von grob nach fein.
    bild H×B×3 (0..255), gueltig H×B (1 = echter Hintergrund). Ergebnis: weiche Fortsetzung in voller Größe."""
    h, b = gueltig.shape
    hk, bk = h // teiler, b // teiler
    g = np.asarray(Image.fromarray((gueltig * 255).astype(np.uint8)).resize((bk, hk), Image.BOX), dtype=np.float32) / 255.0
    vor = np.dstack([np.asarray(Image.fromarray((bild[..., i] * gueltig).astype(np.float32)).resize((bk, hk), Image.BOX), dtype=np.float32)
                     for i in range(3)])
    aus = None
    for s in reversed(sigmas):
        gw = weich(g, s)
        nc = weich(vor, s) / np.maximum(gw, 1e-6)[..., None]
        if aus is None:
            mittel = vor.reshape(-1, 3).sum(0) / max(g.sum(), 1e-6)
            aus = np.where(gw[..., None] > 1e-4, nc, mittel)
        else:
            sicher = stufe(gw, 0.03, 0.35)[..., None]
            aus = aus * (1.0 - sicher) + nc * sicher
    voll = np.dstack([np.asarray(Image.fromarray(aus[..., i].astype(np.float32)).resize((b, h), Image.BICUBIC), dtype=np.float32) for i in range(3)])
    return weich(voll, teiler * 0.75)


def koernung(form, staerke, saat=7):
    """Feines Bildrauschen wie im Foto (leicht geglättet, je Farbkanal etwas verschieden)."""
    rng = np.random.default_rng(saat)
    hell = gaussian_filter(rng.normal(0, 1, form[:2]).astype(np.float32), 0.55)
    hell /= hell.std()
    farbe = np.dstack([gaussian_filter(rng.normal(0, 1, form[:2]).astype(np.float32), 0.8) for _ in range(3)])
    farbe /= farbe.std()
    return (hell[..., None] * 0.85 + farbe * 0.35) * staerke


def rauschmass(bild, maske):
    """Standardabweichung des feinen Rauschens im echten Hintergrund (Hochpass)."""
    grau = bild.mean(axis=2)
    rest = grau - gaussian_filter(grau, 1.5)
    return float(rest[maske].std())


def speichern(bild, ziel):
    if ziel.endswith('.jpg'):
        bild.save(ziel, quality=92, optimize=True, progressive=True, subsampling=0)
    else:
        bild.save(ziel)
    print(ziel, bild.size)
