"""Teamseite des Baus in vielen Fenstergrößen: kein Überlauf, keine fehlenden Bilder, keine Fehlermeldungen –
und wo das Gesicht von Elvan und Cagla in der Karte sitzt (0,5 = genau in der Mitte)."""
import sys, threading, functools, http.server, socketserver
from playwright.sync_api import sync_playwright
ROOT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/site/p1-website'
KOPF = {'elvan': (382, 445, 820, 930), 'cagla': (414, 430, 840, 976)}     # Kopfmitte x, Nase x, Bildbreite, Bildhöhe
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
socketserver.TCPServer.allow_reuse_address = True
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8790), functools.partial(H, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
fehler = 0
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for w, h, dpr in ((320, 568, 2), (360, 780, 3), (390, 844, 3), (412, 915, 2.625), (430, 932, 3), (768, 1024, 2), (1024, 768, 1), (1440, 900, 1), (1920, 1080, 1)):
        ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dpr); p = ctx.new_page()
        meld = []
        p.on('console', lambda m: meld.append(m.text[:100]) if m.type == 'error' else None)
        p.on('response', lambda r: meld.append(f'{r.status} {r.url[-70:]}') if r.status >= 400 else None)
        p.goto('http://127.0.0.1:8790/team/', wait_until='load'); p.wait_for_timeout(300)
        hh = p.evaluate('document.documentElement.scrollHeight'); y = 0
        while y < hh: y += h // 2; p.evaluate(f'scrollTo(0,{y})'); p.wait_for_timeout(100)
        p.wait_for_timeout(500)
        info = p.evaluate("""() => { const d = document.documentElement; const aus = {ueber: d.scrollWidth - d.clientWidth, kaputt: [...document.images].filter(x => !(x.complete && x.naturalWidth > 0)).length, bilder: document.images.length, k: {}};
            for (const n of ['elvan', 'cagla']) { const i = document.querySelector('img[src*="team-' + n + '"]'); const r = i.getBoundingClientRect(); const cs = getComputedStyle(i);
              aus.k[n] = {src: i.currentSrc.split('/').pop(), nat: i.naturalWidth, bw: r.width, bh: r.height, pos: cs.objectPosition}; } return aus; }""")
        zeile = f'{w}x{h}@{dpr}: Überlauf {info["ueber"]}, Bilder {info["bilder"]} (fehlend {info["kaputt"]}), Meldungen {meld or "keine"}'
        for n, (kx, nx, nw, nh) in KOPF.items():
            k = info['k'][n]; m = max(k['bw'] / nw, k['bh'] / nh); vw = k['bw'] / m; x0 = (nw - vw) * 0.5
            zeile += f'\n     {n}: {k["src"]} in {round(k["bw"])}x{round(k["bh"])} ({round(k["nat"] / (k["bw"] * dpr), 2)}-fach), Kopfmitte bei {round((kx - x0) / vw, 2)}, Nase bei {round((nx - x0) / vw, 2)}'
        print(zeile)
        if info['ueber'] > 0 or info['kaputt'] or meld: fehler += 1
        ctx.close()
    b.close()
srv.shutdown()
print('ERGEBNIS:', 'alles in Ordnung' if not fehler else f'{fehler} Fenstergrößen mit Auffälligkeiten')
