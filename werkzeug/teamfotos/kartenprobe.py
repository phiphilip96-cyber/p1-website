"""Zeigt ein Teamfoto so, wie es die Karte beschneidet (object-fit: cover, Höhe 340) – in mehreren Kartenbreiten."""
import sys
from PIL import Image, ImageDraw

def karte(im, bw, bh, px, py, f=2):
    sw, sh = im.size
    m = max(bw / sw, bh / sh)
    vw, vh = bw / m, bh / m                       # sichtbarer Teil in Bildpixeln
    x0, y0 = (sw - vw) * px / 100.0, (sh - vh) * py / 100.0
    return im.resize((bw * f, bh * f), Image.LANCZOS, box=(x0, y0, x0 + vw, y0 + vh))

def blatt(bilder, breiten=(280, 303, 350, 420), f=2):
    zeilen = []
    for im, px, py in bilder:
        ks = [karte(im, bw, 340, px, py, f) for bw in breiten]
        z = Image.new('RGB', (sum(k.width for k in ks) + 12 * (len(ks) + 1), 340 * f + 24), (17, 17, 17)); x = 12
        for k in ks:
            z.paste(k, (x, 12)); d = ImageDraw.Draw(z)
            d.line([(x + k.width // 2, 12), (x + k.width // 2, 26)], fill=(255, 60, 60), width=2)      # Mitte der Karte
            x += k.width + 12
        zeilen.append(z)
    b = Image.new('RGB', (max(z.width for z in zeilen), sum(z.height for z in zeilen)), (17, 17, 17)); y = 0
    for z in zeilen: b.paste(z, (0, y)); y += z.height
    return b

if __name__ == '__main__':
    ziel = sys.argv[1]; bilder = []
    for a in sys.argv[2:]:
        pfad, px, py = a.split(':'); bilder.append((Image.open(pfad).convert('RGB'), float(px), float(py)))
    b = blatt(bilder); b.save(ziel, quality=88); print(ziel, b.size)
