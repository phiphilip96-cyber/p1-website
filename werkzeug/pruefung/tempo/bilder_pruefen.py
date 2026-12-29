"""Neu gebaute Seiten: Lädt jedes Bild, in welcher Fassung, wie scharf (Bildpunkte je dargestelltem Punkt)? Scrollt die Seite ganz durch."""
import sys, json
from playwright.sync_api import sync_playwright
NEU = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8780'
SEITEN = ['/', '/countdown/', '/team/', '/kurse/', '/kontakt/', '/danke/']
GERAETE = [('iPhone 390x760 @3', 390, 760, 3), ('Android 412x820 @2.625', 412, 820, 2.625), ('Handy 360x740 @2', 360, 740, 2), ('Handy quer 844x390 @3', 844, 390, 3), ('Tablet 768x1024 @2', 768, 1024, 2), ('Laptop 1440x900 @1', 1440, 900, 1), ('Laptop 1440x900 @2', 1440, 900, 2), ('Groß 2560x1300 @1', 2560, 1300, 1)]
JS_VOR = "() => [...document.images].map(i => ({src: i.getAttribute('src'), lazy: i.loading, complete: i.complete, cur: i.currentSrc.replace(location.origin, ''), nw: i.naturalWidth}))"
JS_NACH = r"""
() => [...document.images].map(i => { const cs = getComputedStyle(i); const ar = i.naturalWidth / (i.naturalHeight || 1);
  const b = i.offsetWidth, h = i.offsetHeight; let n = b;
  if (cs.objectFit === 'cover') n = Math.max(b, h * ar); else if (cs.objectFit === 'contain' || cs.objectFit === 'scale-down') n = Math.min(b, h * ar);
  return {src: i.getAttribute('src'), cur: i.currentSrc.replace(location.origin, ''), ok: i.complete && i.naturalWidth > 0, nw: i.naturalWidth, bedarf: n, lazy: i.loading, prio: i.getAttribute('fetchpriority')}; })
"""
fehler = 0
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for (name, w, h, dpr) in GERAETE:
        kaputt = []
        for s in SEITEN:
            # je Seite ein frischer Browser-Zustand: Chrome nimmt sonst eine schon geladene größere Fassung wieder
            ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dpr)
            pg = ctx.new_page()
            anfragen = []
            pg.on('requestfinished', lambda r: anfragen.append(r.url) if '/assets/img/' in r.url else None)
            pg.on('requestfailed', lambda r: kaputt.append(r.url))
            pg.on('response', lambda r: kaputt.append(f'{r.status} {r.url}') if r.status >= 400 else None)
            pg.goto(NEU + s, wait_until='load'); pg.wait_for_timeout(1200)
            vor = pg.evaluate(JS_VOR)
            sofort = [a.split('/assets/img/')[1] for a in anfragen]
            # ganz durchscrollen, damit alle nachgeladenen Bilder kommen
            hoehe = pg.evaluate('document.documentElement.scrollHeight')
            y = 0
            while y < hoehe:
                y += int(h * 0.8); pg.evaluate(f'window.scrollTo(0, {y})'); pg.wait_for_timeout(60)
            pg.wait_for_timeout(700)
            nach = pg.evaluate(JS_NACH)
            schlecht = [x for x in nach if not x['ok']]
            # Schärfe: echte Breite der geladenen Fassung (aus dem Dateinamen) / Bedarf in CSS-Pixeln = Bildpunkte je Punkt
            import re as _re
            def echt(x):
                m = _re.search(r'-(\d+)\.(?:avif|webp)$', x['cur']); return int(m.group(1)) if m else None
            zeilen = [(echt(x) / x['bedarf'], x) for x in nach if x['ok'] and x['bedarf'] > 0 and echt(x)]
            ziel = min(dpr, 2.0)
            knapp = [(round(q, 2), x['src'].split('/')[-1], x['cur'].split('/')[-1], round(x['bedarf'])) for q, x in zeilen if q < ziel * 0.9 and x['src'].endswith('.jpg')]
            knapp_logo = [(round(q, 2), x['src'].split('/')[-1], x['cur'].split('/')[-1], round(x['bedarf'])) for q, x in zeilen if q < min(dpr, 3) * 0.9 and x['src'].endswith('.png')]
            ueppig = [(round(q, 2), x['src'].split('/')[-1], x['cur'].split('/')[-1], round(x['bedarf'])) for q, x in zeilen if q > max(dpr, 2.0) * 1.45 and x['src'].endswith('.jpg')]
            original = [x['cur'] for x in nach if x['cur'].endswith(('.jpg', '.png'))]
            gewicht = 0
            import os as _os
            kb = sum(_os.path.getsize('/home/claude/site/p1-website/assets/img/' + a) for a in sofort if _os.path.exists('/home/claude/site/p1-website/assets/img/' + a)) / 1024
            print(f'{name:22s} {s:20s} Bilder {len(nach):2d}  sofort geladen: {len(sofort):2d} = {kb:.0f} KB ({", ".join(a.split("/")[-1] for a in sofort)[:230]})')
            if schlecht: fehler += 1; print('   NICHT GELADEN:', [(x['src'], x['cur']) for x in schlecht])
            if knapp: fehler += 1; print('   FOTO ZU KLEIN:', knapp)
            if knapp_logo: fehler += 1; print('   LOGO ZU KLEIN:', knapp_logo)
            if ueppig: print('   größer als nötig:', ueppig)
            if original: fehler += 1; print('   ORIGINAL statt Fassung:', original)
            fotos = [q for q, x in zeilen if x['src'].endswith('.jpg')]
            if fotos: print(f'   Fotos: Bildpunkte je Punkt min {min(fotos):.2f}  Mittel {sum(fotos)/len(fotos):.2f}  max {max(fotos):.2f};  Hauptbild: {[x["src"].split("/")[-1] for x in nach if x["prio"]]};  nicht lazy: {sum(1 for x in nach if x["lazy"] != "lazy")}')
            ctx.close()
        if kaputt: fehler += 1; print('   FEHLGESCHLAGENE ANFRAGEN:', kaputt[:10])
    b.close()
print('Auffälligkeiten:', fehler)
