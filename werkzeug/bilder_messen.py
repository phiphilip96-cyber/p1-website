#!/usr/bin/env python3
"""Misst, wie groß jedes Bild der gebauten Seiten bei welcher Bildschirmbreite dargestellt wird.

Ergebnis ist `bilder_layout.json`: je Seite und Bild (in der Reihenfolge der <img>-Tags) die Kastengröße bei
vielen Bildschirmbreiten. Daraus rechnet `tempo.py` die Angaben `sizes`/`srcset` und entscheidet, welche Bilder
sofort und welche erst beim Scrollen geladen werden.

Gemessen wird der Layout-Kasten (offsetWidth/offsetHeight), nicht der sichtbare Kasten: Die Scroll-Animationen
verkleinern Bilder am Anfang (scale), das Bild muss aber für die Endgröße reichen.

Aufruf: bilder_messen.py <Ausgabeordner der Website> <Ziel-JSON>
Braucht Playwright mit Chromium. Die Seiten werden dafür kurz über einen eigenen kleinen Server ausgeliefert.
"""
import functools
import http.server
import json
import os
import sys
import threading

# Bildschirmbreiten: eng abgetastet, weil das Layout an vielen Stellen umbricht (flex-wrap), dazu die festen
# Umbruchstellen der Seite (640/641, 760/761).
BREITEN = [320, 340, 360, 375, 390, 412, 430, 460, 480, 520, 560, 600, 640, 641, 680, 720, 760, 761, 800, 834, 870,
           900, 960, 1024, 1060, 1100, 1140, 1180, 1220, 1280, 1320, 1366, 1440, 1536, 1600, 1680, 1800, 1920, 2200,
           2560]


def hoehen(breite):
    """Zwei Bildschirmhöhen je Breite (flach und hoch): Manche Kästen hängen an der Höhe (vh), z. B. das große Bild
    oben auf der Startseite. Genommen wird je Breite der größere Bedarf. Die hohen Werte sind übliche Geräte, nicht
    das Äußerste: Auf einem besonders hohen Handy ist das Bild dann um wenige Prozent kleiner als ideal – das sieht
    niemand, und alle anderen laden dafür keine unnötig große Fassung."""
    if breite <= 480:
        return (640, 800)
    if breite <= 1100:
        return (400, 1100)
    return (700, 1100)


# Die Uhr des Mess-Browsers steht fest auf einem Zeitpunkt vor der Umschaltung am 01.01.2027: Danach leitet die
# Countdown-Seite von selbst zur Startseite weiter, und gemessen würde die falsche Seite. Nebenbei ist damit auch der
# Wochentag fest (der Kursplan öffnet den heutigen Tag) – die Messung hängt nicht mehr vom Datum ab.
MESSZEIT = '2026-12-31T12:00:00+01:00'

JS = r"""
() => [...document.images].map(i => {
  const r = i.getBoundingClientRect(), cs = getComputedStyle(i);
  let versteckt = false, a = i;
  while (a && a !== document.documentElement) { const s = getComputedStyle(a); if (s.display === 'none' || s.visibility === 'hidden') { versteckt = true; break; } a = a.parentElement; }
  return {src: i.getAttribute('src'), nat: [i.naturalWidth, i.naturalHeight], b: i.offsetWidth, h: i.offsetHeight,
          oben: Math.round(r.top + scrollY), unten: Math.round(r.bottom + scrollY), fit: cs.objectFit, versteckt};
})
"""


class _Leise(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def seiten_von(out):
    """Alle HTML-Seiten des Ausgabeordners als Adressen ('/', '/team/', '/404.html')."""
    seiten = []
    for wurzel, _, dateien in os.walk(out):
        for d in dateien:
            if not d.endswith('.html'):
                continue
            rel = os.path.relpath(os.path.join(wurzel, d), out).replace(os.sep, '/')
            seiten.append('/' + (rel[:-len('index.html')] if rel.endswith('index.html') else rel))
    return sorted(seiten)


def messen(out):
    from playwright.sync_api import sync_playwright
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(_Leise, directory=out))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    basis = f'http://127.0.0.1:{server.server_address[1]}'
    erg = {}
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1)
            ctx.clock.set_fixed_time(MESSZEIT)
            seite = ctx.new_page()
            for pfad in seiten_von(out):
                bilder = None
                # Einmal laden (mit Bildern: manche Kästen richten sich nach dem Seitenverhältnis des Bildes),
                # danach nur noch die Fenstergröße ändern – das Layout hängt an nichts anderem.
                seite.set_viewport_size({'width': 390, 'height': 844})
                seite.goto(basis + pfad, wait_until='load')
                for b in BREITEN:
                    for h in hoehen(b):
                        seite.set_viewport_size({'width': b, 'height': h})
                        werte = seite.evaluate(JS)
                        if bilder is None:
                            bilder = [{'src': w['src'], 'nat': w['nat'], 'fit': w['fit'], 'proben': []} for w in werte]
                        assert len(werte) == len(bilder), (pfad, b, h)
                        for ziel, w in zip(bilder, werte):
                            assert ziel['src'] == w['src'], (pfad, ziel['src'], w['src'])
                            if w['nat'][0] and not ziel['nat'][0]:
                                ziel['nat'] = w['nat']
                            ziel['proben'].append([b, h, w['b'], w['h'], w['oben'], w['unten'], 1 if w['versteckt'] else 0])
                erg[pfad] = bilder or []
            browser.close()
    finally:
        server.shutdown()
    return erg


if __name__ == '__main__':
    out, ziel = sys.argv[1], sys.argv[2]
    daten = messen(out)
    with open(ziel, 'w', encoding='utf-8') as f:
        json.dump(daten, f, ensure_ascii=False, separators=(',', ':'))
    print(f'gemessen: {len(daten)} Seiten, {sum(len(v) for v in daten.values())} Bilder, {len(BREITEN)} Breiten')
