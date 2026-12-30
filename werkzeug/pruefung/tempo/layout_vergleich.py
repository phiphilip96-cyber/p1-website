"""Vergleicht alt (Port 8781) und neu (Port 8780): Lage und Größe ALLER Elemente, dazu wichtige Stilwerte der Bilder.
Fenster mit Pixeldichte 1 und mit hoher Dichte (Handys 3 und 2,625, Retina 2): Ab Dichte 2,5 gilt in `sizes` eine eigene
Stufe – die darf an der Darstellungsgröße nichts ändern."""
import sys
from playwright.sync_api import sync_playwright
ALT, NEU = 'http://127.0.0.1:8781', 'http://127.0.0.1:8780'
SEITEN = ['/', '/countdown/', '/team/', '/kursplan/', '/kurse/', '/kontakt/', '/impressum/', '/datenschutz/', '/danke/', '/fehler/', '/newsletter/danke/', '/newsletter/fehler/', '/404.html']
FENSTER = [(360, 740, 1), (390, 844, 1), (600, 900, 1), (768, 1024, 1), (1024, 768, 1), (1440, 900, 1), (1920, 1080, 1),
           (360, 740, 3), (390, 844, 3), (430, 932, 3), (412, 915, 2.625), (390, 844, 2), (768, 1024, 2), (1440, 900, 2)]
JS = r"""
async () => {
  await document.fonts.ready;
  await new Promise(r => setTimeout(r, 1300));
  const alle = [...document.body.querySelectorAll('*')].filter(e => !/^(PICTURE|SOURCE|SCRIPT|STYLE|OPTION)$/.test(e.tagName) && !e.hasAttribute('data-u'));
  const sy = scrollY;
  return alle.map(e => { const r = e.getBoundingClientRect(); const o = {t: e.tagName, k: (e.className || '').toString().slice(0, 20), txt: (e.childElementCount === 0 ? (e.textContent || '').trim().slice(0, 50) : ''), fs: getComputedStyle(e).fontFamily.slice(0, 20) + ' ' + getComputedStyle(e).fontWeight + ' ' + getComputedStyle(e).fontSize, x: r.left, y: r.top + sy, w: r.width, h: r.height, ow: e.offsetWidth, oh: e.offsetHeight};
    if (e.tagName === 'IMG') { const c = getComputedStyle(e); o.s = [c.display, c.position, c.objectFit, c.objectPosition, c.animationName, c.animationRangeStart, c.animationRangeEnd, c.flex, c.borderRadius, c.filter, c.visibility].join('|'); o.src = e.getAttribute('src'); }
    return o; });
}
"""
fehler = 0; geprueft = 0; maxabw = 0.0
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for (w, h, dpr) in FENSTER:
        ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dpr)
        pa, pn = ctx.new_page(), ctx.new_page()
        for s in SEITEN:
            pa.goto(ALT + s, wait_until='load'); pn.goto(NEU + s, wait_until='load')
            a, n = pa.evaluate(JS), pn.evaluate(JS)
            if len(a) != len(n):
                print(f'FEHLER {s} {w}@{dpr}: Elementzahl {len(a)} != {len(n)}'); fehler += 1; continue
            for x, y in zip(a, n):
                geprueft += 1
                if x['t'] != y['t']:
                    print(f'FEHLER {s} {w}@{dpr}: Reihenfolge {x["t"]} != {y["t"]}'); fehler += 1; break
                d = max(abs((x[k] or 0) - (y[k] or 0)) for k in ('x', 'y', 'w', 'h', 'ow', 'oh'))
                maxabw = max(maxabw, d)
                if d > 1.0:
                    fehler += 1
                    if fehler <= 25: print(f'ABWEICHUNG {s} {w}x{h}@{dpr}: <{x["t"]} class={x["k"]!r}> alt ({x["x"]:.1f},{x["y"]:.1f} {x["w"]:.1f}x{x["h"]:.1f}) neu ({y["x"]:.1f},{y["y"]:.1f} {y["w"]:.1f}x{y["h"]:.1f})' + (f' {x.get("src")}' if x['t'] == 'IMG' else '') + f' | {x["fs"]} | {x["txt"]!r}')
                if x['t'] == 'IMG' and x['s'] != y['s']:
                    fehler += 1; print(f'STIL {s} {w}@{dpr}: {x["src"]}\n   alt {x["s"]}\n   neu {y["s"]}')
        ctx.close()
    b.close()
print(f'{geprueft} Elemente verglichen, größte Abweichung {maxabw:.2f} px, {fehler} Auffälligkeiten')
sys.exit(1 if fehler else 0)
