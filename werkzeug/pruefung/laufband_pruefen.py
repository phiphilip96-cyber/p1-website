"""Prüft das orangene Laufband der Startseite (Klasse .mq) am gebauten Stand:

1. Es läuft von selbst (ohne Scrollen), in allen Fenstergrößen mit derselben Dauer.
2. Die Endlosbewegung hat keine sichtbare Naht: Beide Hälften sind gleich breit und breiter als das Fenster;
   kurz vor und kurz nach dem Neubeginn sieht das Band gleich aus.
3. Mit der Geräte-Einstellung „Bewegung reduzieren" steht es still und beginnt beim ersten Wort.
4. Die Seite läuft nirgends seitlich über, und es gibt keine Fehlermeldungen.
5. Optional gegen einen zweiten Ordner (z. B. den veröffentlichten Stand): Lage und Größe aller anderen Elemente
   der Startseite sind gleich geblieben.

Aufruf: laufband_pruefen.py [Ordner des Baus] [Vergleichsordner]
Braucht Playwright mit Chromium. Die Uhr des Browsers steht fest (siehe bilder_messen.py).
"""
import functools
import http.server
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

NEU = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/site/p1-website'
ALT = sys.argv[2] if len(sys.argv) > 2 else None
UHR = '2026-12-31T12:00:00+01:00'
FENSTER = [('Handy klein', 320, 568, 2), ('Handy', 390, 844, 3), ('Handy groß', 430, 932, 3), ('Tablet', 768, 1024, 2),
           ('Laptop', 1366, 768, 1), ('Desktop', 1440, 900, 1), ('Breitbild', 2560, 1300, 1), ('Sehr breit', 3840, 1600, 1)]

BAND = """() => [...document.querySelectorAll('.mq')].map(m => { const cs = getComputedStyle(m), a = m.getAnimations()[0];
  return {links: m.getBoundingClientRect().left, breite: m.getBoundingClientRect().width, teile: [...m.children].map(k => k.getBoundingClientRect().width),
          name: cs.animationName, dauer: a ? a.effect.getTiming().duration : 0, endlos: a ? a.effect.getTiming().iterations === Infinity : false,
          zeitachse: cs.animationTimeline || 'auto', laeuft: a ? a.playState : 'keine', oben: m.getBoundingClientRect().top + scrollY}; })"""
# Lage und Größe aller Elemente außer dem Inneren der Laufbänder (dort stehen jetzt zwei <span> statt Text)
LAYOUT = """() => [...document.body.querySelectorAll('*')].filter(e => !e.closest('.mq') && !['SCRIPT', 'STYLE', 'SOURCE'].includes(e.tagName))
  .map(e => [e.tagName, e.offsetLeft, e.offsetTop, e.offsetWidth, e.offsetHeight])"""


class Leise(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def server(ordner):
    socketserver.TCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Leise, directory=ordner))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f'http://127.0.0.1:{s.server_address[1]}'


def laden(browser, basis, b, h, dpr, reduziert=False):
    ctx = browser.new_context(viewport={'width': b, 'height': h}, device_scale_factor=dpr, reduced_motion='reduce' if reduziert else 'no-preference')
    ctx.clock.set_fixed_time(UHR)
    seite = ctx.new_page()
    meldungen = []
    seite.on('console', lambda m: meldungen.append(m.text[:100]) if m.type == 'error' else None)
    seite.on('pageerror', lambda e: meldungen.append(str(e)[:100]))
    seite.on('response', lambda r: meldungen.append(f'{r.status} {r.url[-60:]}') if r.status >= 400 else None)
    seite.goto(basis + '/', wait_until='load')
    try:                                                                             # das Pop-up öffnet sich nach 0,9 s: abwarten, dann schließen
        seite.wait_for_function("(() => { const d = document.getElementById('startangebot'); return !d || d.open; })()", timeout=5000)
    except Exception:
        pass
    seite.evaluate("(() => { const d = document.getElementById('startangebot'); if (d && d.open) d.close(); })()")
    seite.wait_for_timeout(150)
    seite.evaluate('document.fonts.ready')
    return ctx, seite, meldungen


def main():
    fehler = []
    s_neu, neu = server(NEU)
    s_alt, alt = server(ALT) if ALT else (None, None)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for name, b, h, dpr in FENSTER:
            ctx, seite, meld = laden(browser, neu, b, h, dpr)
            ueber = seite.evaluate('document.documentElement.scrollWidth - innerWidth')
            baender = seite.evaluate(BAND)
            zeile = f'{name} {b}x{h}@{dpr}: {len(baender)} Bänder'
            if len(baender) != 2:
                fehler.append(f'{name}: {len(baender)} Bänder statt 2')
            for i, band in enumerate(baender):
                seite.evaluate(f'scrollTo(0, {band["oben"] - h / 2})')
                seite.wait_for_timeout(200)
                x1 = seite.evaluate(f"document.querySelectorAll('.mq')[{i}].getBoundingClientRect().left")
                seite.wait_for_timeout(1000)
                x2 = seite.evaluate(f"document.querySelectorAll('.mq')[{i}].getBoundingClientRect().left")
                tempo = x1 - x2
                haelften = band['teile']
                ok = (band['endlos'] and band['zeitachse'] in ('auto', 'none') and band['laeuft'] == 'running' and tempo > 5
                      and len(haelften) == 2 and abs(haelften[0] - haelften[1]) < 0.01 and haelften[0] >= b
                      and abs(band['breite'] - sum(haelften)) < 0.5)
                zeile += f' | Band {i + 1}: {tempo:.0f} px/s, Dauer {band["dauer"] / 1000:.0f} s, Hälfte {haelften[0]:.0f} px' if len(haelften) == 2 else f' | Band {i + 1}: {band}'
                if not ok:
                    fehler.append(f'{name}, Band {i + 1}: {band}, Tempo {tempo:.1f}')
            # Naht: kurz vor und kurz nach dem Neubeginn steht das Band an derselben Stelle (auf einen halben Pixel genau)
            naht = seite.evaluate("""() => { const m = document.querySelector('.mq'), a = m.getAnimations()[0]; if (!a) return null; const d = a.effect.getTiming().duration; a.pause();
                const bei = t => { a.currentTime = t; return m.getBoundingClientRect().left; };
                const erg = [bei(0), bei(d - 1), bei(d + 1), bei(d)]; a.currentTime = 0; a.play(); return {stellen: erg, haelfte: m.children[0].getBoundingClientRect().width}; }""")
            if naht:
                anfang, davor, danach, genau = naht['stellen']
                sprung = (anfang - davor) - naht['haelfte']                           # kurz vor dem Ende: genau eine Hälfte weiter als am Anfang
                if abs(sprung) > 0.5 or abs(genau - anfang) > 0.01 or abs(danach - anfang) > 0.5:
                    fehler.append(f'{name}: Naht sichtbar ({naht})')
                zeile += f' | Naht {abs(sprung):.2f} px'
            if ueber > 0:
                fehler.append(f'{name}: Seite läuft {ueber} px seitlich über')
            if meld:
                fehler.append(f'{name}: Meldungen {meld}')
            print(zeile + f' | Überlauf {max(ueber, 0)} | Meldungen {meld or "keine"}')
            seite.evaluate('scrollTo(0, 0)')                                         # gleiche Scroll-Lage wie beim Vergleichsstand (der Kopf der Seite haftet oben)
            seite.wait_for_timeout(150)
            layout_neu = seite.evaluate(LAYOUT)
            ctx.close()
            if alt:
                ctx, seite, _ = laden(browser, alt, b, h, dpr)
                layout_alt = seite.evaluate(LAYOUT)
                ctx.close()
                anders = [(x, y) for x, y in zip(layout_alt, layout_neu) if x != y]
                print(f'     Vergleich: {len(layout_alt)} Elemente vorher, {len(layout_neu)} jetzt, abweichend {len(anders)}')
                if len(layout_alt) != len(layout_neu) or anders:
                    fehler.append(f'{name}: Layout weicht ab ({len(layout_alt)}/{len(layout_neu)} Elemente, {len(anders)} anders, erstes: {anders[:1]})')
        # Bewegung reduzieren: steht still und beginnt beim ersten Wort
        for name, b, h, dpr in (FENSTER[1], FENSTER[5]):
            ctx, seite, meld = laden(browser, neu, b, h, dpr, reduziert=True)
            baender = seite.evaluate(BAND)
            seite.wait_for_timeout(600)
            spaeter = seite.evaluate(BAND)
            still = all(abs(x['links'] - y['links']) < 0.01 and abs(x['links']) < 0.5 for x, y in zip(baender, spaeter))
            print(f'Bewegung reduzieren, {name}: ' + ('steht still, beginnt beim ersten Wort' if still else f'BEWEGT SICH {baender} {spaeter}'))
            if not still:
                fehler.append(f'{name}: bewegt sich trotz „Bewegung reduzieren"')
            ctx.close()
        browser.close()
    s_neu.shutdown()
    if s_alt:
        s_alt.shutdown()
    print('ERGEBNIS:', 'alles in Ordnung' if not fehler else f'{len(fehler)} Auffälligkeiten')
    for f in fehler:
        print('  -', f)
    return 1 if fehler else 0


if __name__ == '__main__':
    sys.exit(main())
