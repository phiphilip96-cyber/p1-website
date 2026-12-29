"""Bildschirmfotos alt (8781) gegen neu (8780), Stück für Stück durch die ganze Seite gescrollt."""
import io, sys, os
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
ALT, NEU = 'http://127.0.0.1:8781', 'http://127.0.0.1:8780'
SEITEN = sys.argv[1].split(',') if len(sys.argv) > 1 else ['/', '/countdown/', '/kurse/', '/team/', '/kontakt/', '/kursplan/', '/danke/']
GERAETE = [('handy', 390, 844, 2), ('desktop', 1440, 900, 1)]
ZIEL = '/home/claude/tempo/vergleich'; os.makedirs(ZIEL, exist_ok=True)
WARTEN = """async () => { const t0 = performance.now(); await document.fonts.ready;
  while (performance.now() - t0 < 4000) { const offen = [...document.images].filter(i => { const r = i.getBoundingClientRect(); return r.bottom > -200 && r.top < innerHeight + 200 && r.width > 0 && !(i.complete && i.naturalWidth > 0); });
    if (!offen.length) break; await new Promise(r => setTimeout(r, 60)); }
  for (const i of document.images) { const r = i.getBoundingClientRect(); if (r.bottom > 0 && r.top < innerHeight && i.decode) { try { await i.decode(); } catch (e) {} } }
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); }"""
MASKE = "() => { document.querySelectorAll('[data-u]').forEach(e => e.style.visibility = 'hidden'); }"
gesamt = []
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for (name, w, h, dpr) in GERAETE:
        ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dpr, reduced_motion='no-preference')
        pa, pn = ctx.new_page(), ctx.new_page()
        for s in SEITEN:
            for p, basis in ((pa, ALT), (pn, NEU)):
                p.goto(basis + s, wait_until='load'); p.wait_for_timeout(1500)
                p.keyboard.press('Escape'); p.wait_for_timeout(200); p.evaluate(MASKE)
            hoehe = min(pa.evaluate('document.documentElement.scrollHeight'), pn.evaluate('document.documentElement.scrollHeight'))
            y, k, schlimm = 0, 0, []
            while True:
                bilder = []
                for p in (pa, pn):
                    p.evaluate(f'window.scrollTo(0, {y})'); p.evaluate(WARTEN)
                    bilder.append(np.asarray(Image.open(io.BytesIO(p.screenshot())).convert('RGB'), dtype=np.int16))
                d = np.abs(bilder[0] - bilder[1]).max(axis=2)
                mittel, anteil = float(d.mean()), float((d > 48).mean())
                gesamt.append((name, s, y, mittel, anteil))
                if anteil > 0.004 or mittel > 3.0:
                    schlimm.append((y, round(mittel, 2), round(anteil * 100, 2)))
                    neben = np.concatenate([bilder[0], bilder[1], np.stack([np.clip(d * 4, 0, 255)] * 3, axis=2)], axis=1).astype(np.uint8)
                    Image.fromarray(neben).save(f'{ZIEL}/{name}{s.replace("/", "_")}{y}.png')
                k += 1
                if y + h >= hoehe: break
                y = min(y + int(h * 0.7), hoehe - h)
            werte = [g for g in gesamt if g[0] == name and g[1] == s]
            print(f'{name:8s} {s:14s} {k:3d} Ausschnitte  Ø-Abweichung {np.mean([g[3] for g in werte]):.2f}  größte Ø {max(g[3] for g in werte):.2f}  größter Anteil stark abweichender Punkte {max(g[4] for g in werte) * 100:.2f} %' + (f'  AUFFÄLLIG bei y={schlimm[:8]}' if schlimm else ''))
        ctx.close()
    b.close()
