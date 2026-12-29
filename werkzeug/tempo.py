#!/usr/bin/env python3
"""Ladezeit: Nachbearbeitung der gebauten Seiten. Läuft in bauen.sh nach build.py, über ALLE HTML-Seiten des
Ausgabeordners (auch die von Hand gepflegten: Danke-, Fehler- und 404-Seite).

Was hier passiert:

1. Schriften – zwei variable Dateien statt sechs einzelner; die @font-face-Regeln stehen im Kopf der Seite (keine
   eigene CSS-Datei, die das Anzeigen aufhält) und beide Dateien werden vorgeladen. Die großen Zierwörter (.gw, .g27)
   erscheinen erst, wenn die Schrift da ist: Sie sind so groß, dass der Wechsel von der Ersatzschrift sonst als
   Sprung sichtbar wird.
2. Bilder – jedes Bild bekommt kleinere Fassungen in AVIF und WebP (`<picture>` mit `srcset`/`sizes`), feste Maße
   und wird erst beim Scrollen geladen. Die Bilder im ersten Bildschirm laden sofort, das größte davon bevorzugt.
   Die Originaldatei bleibt als Rückfall für alte Browser stehen (und für die Vorschau in sozialen Netzwerken).

Die Darstellungsgrößen misst `bilder_messen.py` (Chromium). Ohne Playwright wird die letzte Messung aus
`bilder_layout.json` genommen.

Das Skript darf beliebig oft über dieselben Seiten laufen: Es nimmt seine eigenen Zusätze zuerst wieder heraus.
Was es an <img> setzt (srcset, sizes, width, height, loading, decoding, fetchpriority), gehört ihm – im Entwurf
stehen diese Angaben nicht.

Aufruf: tempo.py [Ausgabeordner]
"""
import hashlib
import io
import json
import math
import os
import re
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

HIER = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else '/home/claude/site/p1-website'
SCHRIFTEN = os.path.join(HIER, 'schriften')
LAYOUT = os.path.join(HIER, 'bilder_layout.json')
CACHE = os.environ.get('P1_BILDCACHE', os.path.join(HIER, 'bildcache'))

# ── Bilder: Einstellungen ───────────────────────────────────────────────────────────────────────────────────────
# Wer hier etwas ändert, ändert EINST mit: Der Wert steckt im Ordnernamen der Fassungen (neue Adresse = neuer
# Zwischenspeicher im Browser, die Dateien dürfen deshalb „für immer" gespeichert werden).
EINST = 'v2|avif62|webp80|png-webp92'
AVIF_Q, WEBP_Q, WEBP_Q_GRAFIK = 62, 80, 92
LEITER = [64, 96, 128, 192, 256, 320, 400, 500, 620, 750, 900, 1120, 1300, 1450, 1600, 2000, 2400]
# Handys mit dreifacher Pixeldichte bekommen Fotos in doppelter Dichte: mit bloßem Auge nicht zu unterscheiden, aber
# deutlich kleiner. Logos und Grafiken bleiben in voller Dichte. Der Browser nimmt immer die nächstgrößere Fassung
# (er rundet nie ab) – deshalb die eher feine LEITER.
DICHTE_AB, DICHTE_FAKTOR = 2.5, 2 / 3
BILD_ATTR = ('srcset', 'sizes', 'width', 'height', 'loading', 'decoding', 'fetchpriority')

# ── Schriften ───────────────────────────────────────────────────────────────────────────────────────────────────
# Gewichtsbereich wie die bisherigen Einzeldateien (Oswald 500–700, Source Sans 3 400–700): Text ohne eigene
# Angabe sieht damit aus wie vorher. Die Oswald-Datei enthält nur diesen Bereich (schriften/oswald_bereich.py).
SCHRIFT = [('Oswald', 'oswald-latin-wght500-700.woff2', '500 700'),
           ("'Source Sans 3'", 'source-sans-3-latin-wght-normal.woff2', '400 700')]
ZIERWOERTER = '.gw,.g27'


def kurz(daten, n=8):
    return hashlib.sha1(daten).hexdigest()[:n]


# ═══ Schriften ══════════════════════════════════════════════════════════════════════════════════════════════════
def schriften_ablegen():
    """Kopiert die variablen Schriften (mit Prüfsumme im Namen) und gibt [(Familie, Adresse, Gewicht)] zurück."""
    os.makedirs(f'{OUT}/assets/fonts', exist_ok=True)
    erg = []
    for familie, datei, gewicht in SCHRIFT:
        daten = open(os.path.join(SCHRIFTEN, datei), 'rb').read()
        name = datei.replace('.woff2', f'.{kurz(daten)}.woff2')
        with open(f'{OUT}/assets/fonts/{name}', 'wb') as f:
            f.write(daten)
        erg.append((familie, f'/assets/fonts/{name}', gewicht))
    return erg


def kopf_umstellen(html, schrift):
    """Alten Schrift-Kopf (build.py) oder schon umgestellten Kopf durch den neuen ersetzen."""
    kopf_ende = html.index('</head>')
    kopf, rest = html[:kopf_ende], html[kopf_ende:]
    kopf = re.sub(r'<link rel="preload" href="/assets/fonts/[^"]+" as="font" type="font/woff2" crossorigin>\n?', '', kopf)
    kopf = kopf.replace('<link rel="stylesheet" href="/assets/fonts.css">\n', '')
    kopf = re.sub(r'/\*tempo\*/.*?/\*tempo-ende\*/\n?', '', kopf, flags=re.S)
    kopf = re.sub(r'<script>/\*tempo\*/.*?</script>\n?', '', kopf, flags=re.S)
    assert '/assets/fonts' not in kopf and kopf.count('<style>') == 1 and kopf.count('</style>') == 1, 'Kopf der Seite hat eine unerwartete Form'
    vorladen = ''.join(f'<link rel="preload" href="{adresse}" as="font" type="font/woff2" crossorigin>\n' for _, adresse, _ in schrift)
    regeln = ''.join(f"@font-face{{font-family:{familie};font-style:normal;font-weight:{gewicht};font-display:swap;src:url({adresse}) format('woff2')}}\n"
                     for familie, adresse, gewicht in schrift)
    # picture{display:contents}: Die Hülle um jedes Bild erzeugt keinen eigenen Kasten – das Layout bleibt, wie es war.
    # source{display:none}: Sonst zählen die (leeren) <source>-Elemente in Flex- und Grid-Reihen als eigene Einträge
    # und schieben die Abstände auseinander. Für die Auswahl der Bilddatei spielt die Darstellung keine Rolle.
    css = ('/*tempo*/' + regeln + 'picture{display:contents}picture>source{display:none}\n'
           + '.sj:not(.sf) ' + ',.sj:not(.sf) '.join(ZIERWOERTER.split(',')) + '{visibility:hidden}\n/*tempo-ende*/\n')
    # Zierwörter erst zeigen, wenn Oswald geladen ist (spätestens nach 3 Sekunden). Ohne JavaScript bleiben sie sichtbar.
    skript = ('<script>/*tempo*/(function(d){var e=d.documentElement;e.classList.add("sj");function an(){e.classList.add("sf")}'
              'if(d.fonts&&d.fonts.load){d.fonts.load("700 1em Oswald").then(an,an)}else{an()}setTimeout(an,3000)})(document)</script>\n')
    kopf = kopf.replace('<style>', vorladen + '<style>' + css, 1).replace('</style>', '</style>\n' + skript.rstrip('\n'), 1)
    return kopf + rest


# ═══ Bilder: Größen ═════════════════════════════════════════════════════════════════════════════════════════════
def bedarf(probe, verhaeltnis, fit):
    """Wie breit (in CSS-Pixeln) das Bild für diesen Kasten sein muss."""
    b, h = probe[2], probe[3]
    if b <= 0 or h <= 0:
        return 0.0
    if fit == 'cover':
        return max(b, h * verhaeltnis)
    if fit in ('contain', 'scale-down'):
        return min(b, h * verhaeltnis)
    return float(b)


def bedarf_je_breite(proben, verhaeltnis, fit):
    je = {}
    for p in proben:
        je[p[0]] = max(je.get(p[0], 0.0), bedarf(p, verhaeltnis, fit))
    return sorted(je.items())


def segmente(punkte, tol_px=6.0, tol_rel=0.04):
    """Stückweise Geraden durch [(Bildschirmbreite, Bedarf)], nie unter dem Bedarf.
    Ergebnis: [(bis Bildschirmbreite | None, Steigung, Abschnitt)]."""
    seg, i, n = [], 0, len(punkte)
    while i < n:
        j, beste = i, (0.0, punkte[i][1])
        while j + 1 < n:
            xs = np.array([p[0] for p in punkte[i:j + 2]], dtype=float)
            ys = np.array([p[1] for p in punkte[i:j + 2]], dtype=float)
            a, c = np.polyfit(xs, ys, 1)
            c += float(np.max(ys - (a * xs + c)))               # nach oben schieben: nie zu klein
            if float(np.max((a * xs + c) - ys)) <= max(tol_px, tol_rel * float(np.max(ys))):
                beste, j = (float(a), float(c)), j + 1
            else:
                break
        seg.append((punkte[j][0] if j + 1 < n else None, beste[0], beste[1]))
        i = j + 1
    return seg


def laenge(a, c, faktor=1.0):
    a, c = a * faktor, c * faktor
    vw = math.ceil(a * 10000 - 1e-9) / 100                      # auf 0,01vw aufgerundet
    if abs(vw) < 0.05:
        return f'{max(1, math.ceil(c - 1e-9))}px'
    if abs(c) < 1.5 and c <= 0:
        return f'{vw:g}vw'
    return f'calc({vw:g}vw {"+" if c >= 0 else "-"} {abs(math.ceil(c - 1e-9))}px)'


def wert(a, c, breite, faktor=1.0):
    return (a * breite + c) * faktor


def sizes_von(seg, foto):
    teile = []
    if foto:
        for bis, a, c in seg:
            bed = f'(-webkit-min-device-pixel-ratio:{DICHTE_AB:g})' + (f' and (max-width:{bis}px)' if bis else '')
            teile.append(f'{bed} {laenge(a, c, DICHTE_FAKTOR)}')
    for bis, a, c in seg:
        teile.append((f'(max-width:{bis}px) ' if bis else '') + laenge(a, c))
    return ', '.join(teile)


def segmente_knapp(punkte):
    """Höchstens sechs Abschnitte: sonst wird die Angabe unnötig lang (Toleranz schrittweise lockern)."""
    tol_px, tol_rel = 6.0, 0.04
    while True:
        seg = segmente(punkte, tol_px, tol_rel)
        if len(seg) <= 6:
            return seg
        tol_px, tol_rel = tol_px * 1.5, tol_rel * 1.5


def breiten_fuer(punkte, natur_b, foto):
    """Welche Fassungen (Breiten in Pixeln) dieses Bild an dieser Stelle braucht."""
    aktiv = [(b, n) for b, n in punkte if n > 0]
    if not aktiv:
        return []
    def dichte(b):
        if not foto:
            return 3.0
        return 2.0
    groesste = max(n * dichte(b) for b, n in aktiv)
    kleinste = min(n * (1.5 if b <= 760 else 1.0) for b, n in aktiv)
    erg = []
    for stufe in LEITER:
        if stufe < kleinste * 0.85:
            continue
        if stufe >= natur_b * 0.93:                              # fast so groß wie das Original: das Original nehmen
            break
        erg.append(stufe)
        if stufe >= groesste:
            break
    if not erg:
        erg.append(natur_b)
    elif erg[-1] < groesste:
        if natur_b <= erg[-1] * 1.08:                            # kaum größer als die letzte Stufe: ersetzen
            erg[-1] = natur_b
        else:
            erg.append(natur_b)
    return erg


# ═══ Bilder: Fassungen erzeugen ═════════════════════════════════════════════════════════════════════════════════
def _kodieren(auftrag):
    quelle, breite, endung, ziel = auftrag
    bild = Image.open(quelle)
    grafik = quelle.lower().endswith('.png')
    bild = bild.convert('RGBA' if grafik else 'RGB')
    if breite < bild.size[0]:
        bild = bild.resize((breite, max(1, round(bild.size[1] * breite / bild.size[0]))), Image.LANCZOS)
    puffer = io.BytesIO()
    if endung == 'avif':
        bild.save(puffer, 'AVIF', quality=AVIF_Q, speed=4)
    elif grafik:
        # Logos: verlustfrei, wenn das nicht viel größer ist – sonst mit hoher Qualität und unveränderter Transparenz
        verlustfrei = io.BytesIO(); bild.save(verlustfrei, 'WEBP', lossless=True, quality=100, method=6)
        bild.save(puffer, 'WEBP', quality=WEBP_Q_GRAFIK, method=6, alpha_quality=100)
        if verlustfrei.tell() <= puffer.tell() * 1.15:
            puffer = verlustfrei
    else:
        bild.save(puffer, 'WEBP', quality=WEBP_Q, method=6)
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    with open(ziel + '.teil', 'wb') as f:
        f.write(puffer.getvalue())
    os.replace(ziel + '.teil', ziel)
    return ziel


def fassungen_erzeugen(plan):
    """plan: {Quelldatei: (Ordner-Prüfsumme, {Breiten})}. Schreibt nach OUT/assets/img/v/…; schon erzeugte Dateien
    kommen aus dem Zwischenspeicher (CACHE)."""
    auftraege, kopien = [], []
    for quelle, (ordner, breiten) in sorted(plan.items()):
        stamm = os.path.splitext(os.path.basename(quelle))[0]
        formate = ('webp',) if quelle.lower().endswith('.png') else ('avif', 'webp')
        for b in sorted(breiten):
            for endung in formate:
                rel = f'{ordner}/{stamm}-{b}.{endung}'
                im_cache = os.path.join(CACHE, rel)
                if not os.path.exists(im_cache):
                    auftraege.append((quelle, b, endung, im_cache))
                kopien.append((im_cache, f'{OUT}/assets/img/v/{rel}'))
    if auftraege:
        print(f'  {len(auftraege)} Bildfassungen werden neu erzeugt …', flush=True)
        with ProcessPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
            list(pool.map(_kodieren, auftraege, chunksize=2))
    shutil.rmtree(f'{OUT}/assets/img/v', ignore_errors=True)
    for von, nach in kopien:
        os.makedirs(os.path.dirname(nach), exist_ok=True)
        shutil.copyfile(von, nach)
    return len(kopien), len(auftraege)


# ═══ Bilder: HTML ═══════════════════════════════════════════════════════════════════════════════════════════════
IMG = re.compile(r'<img\b[^>]*>')


def roh(html):
    """Eigene Zusätze wieder herausnehmen: <picture>-Hülle und die gesetzten Angaben am <img>."""
    html = re.sub(r'<picture>(?:<source\b[^>]*>)*(<img\b[^>]*>)</picture>', r'\1', html)

    def ohne(m):
        t = m.group(0)
        if 'src="/assets/img/' not in t:
            return t
        for a in BILD_ATTR:
            t = re.sub(r'\s%s="[^"]*"' % a, '', t)
        return t
    return IMG.sub(ohne, html)


def seitenpfad(datei):
    rel = os.path.relpath(datei, OUT).replace(os.sep, '/')
    return '/' + (rel[:-len('index.html')] if rel.endswith('index.html') else rel)


def html_dateien():
    erg = []
    for wurzel, _, dateien in os.walk(OUT):
        erg += [os.path.join(wurzel, d) for d in dateien if d.endswith('.html')]
    return sorted(erg)


def bilder_planen(layout):
    """Aus der Messung: je Seite und Bild die Angaben fürs HTML, dazu der Plan, welche Fassungen gebraucht werden."""
    plan, angaben, groessen = {}, {}, {}
    for pfad, bilder in layout.items():
        je_seite = []
        for bild in bilder:
            src = bild['src']
            quelle = OUT + src
            if not src.startswith('/assets/img/') or not os.path.exists(quelle):
                je_seite.append(None)
                continue
            if quelle not in groessen:
                with Image.open(quelle) as im:
                    groessen[quelle] = im.size
            nb, nh = groessen[quelle]
            foto = not src.lower().endswith('.png')
            punkte = bedarf_je_breite(bild['proben'], nb / nh, bild['fit'])
            breiten = breiten_fuer(punkte, nb, foto)
            oben = any(not p[6] and p[2] > 0 and p[3] > 0 and p[4] < p[1] and p[5] > 0 for p in bild['proben'])
            # Fläche im ersten Bildschirm (Handy 390 × 800 und Desktop 1440 × 700): für die Wahl des Hauptbilds
            flaeche = 0.0
            for p in bild['proben']:
                if (p[0], p[1]) in ((390, 800), (1440, 700)) and not p[6]:
                    sichtbar_h = max(0, min(p[5], p[1]) - max(p[4], 0))
                    flaeche = max(flaeche, p[2] * sichtbar_h / (p[0] * p[1]))
            je_seite.append({'src': src, 'quelle': quelle, 'natur': (nb, nh), 'foto': foto, 'punkte': punkte,
                             'breiten': breiten, 'oben': oben, 'flaeche': flaeche})
            if breiten:
                ordner = kurz(open(quelle, 'rb').read() + EINST.encode())
                plan.setdefault(quelle, (ordner, set()))[1].update(breiten)
        # Hauptbild der Seite: das größte Bild im ersten Bildschirm, wenn es wirklich groß ist
        kandidaten = [x for x in je_seite if x and x['oben'] and x['flaeche'] >= 0.12]
        if kandidaten:
            max(kandidaten, key=lambda x: x['flaeche'])['haupt'] = True
        angaben[pfad] = je_seite
    return plan, angaben


def bild_tag(tag, a, plan):
    """<img …> -> <picture>…<img …></picture> mit allen Angaben."""
    nb, nh = a['natur']
    # width/height am <img> halten den Platz frei, bevor das Bild geladen ist. Als Größe gelten sie nur, wo das CSS
    # nichts sagt – deshalb bekommt ein Bild, dem im style Breite ODER Höhe fehlt, dafür ausdrücklich „auto"
    # (der Wert, der ohnehin galt): Sonst würde z. B. height="525" das Logo strecken.
    # Bilder ganz ohne feste Breite und Höhe (nur max-width/max-height, z. B. die Partner-Logos) bleiben, wie sie
    # sind: Ihre Größe ergibt sich erst aus der geladenen Datei, also laden sie wie bisher sofort.
    stil = re.search(r'\sstyle="([^"]*)"', tag)
    assert stil, f'Bild ohne style: {tag[:120]}'
    werte = {}
    for was in ('width', 'height'):
        m = re.search(r'(?:^|;)\s*%s\s*:\s*([^;]+)' % was, stil.group(1))
        werte[was] = m.group(1).strip() if m else None
    if all(w in (None, 'auto') for w in werte.values()):
        zusatz = ''
    else:
        fehlt = ''.join(f';{was}:auto' for was, w in werte.items() if w is None)
        if fehlt:
            tag = tag.replace(stil.group(0), f' style="{stil.group(1).rstrip(";")}{fehlt}"', 1)
        zusatz = f' width="{nb}" height="{nh}"'
        if a['oben']:
            if a.get('haupt'):
                zusatz += ' fetchpriority="high"'
        else:
            zusatz += ' loading="lazy" decoding="async"'
    img = tag[:-1].rstrip('/').rstrip() + zusatz + '>'
    if not a['breiten']:
        return img
    ordner, alle = plan[a['quelle']]
    stamm = os.path.splitext(os.path.basename(a['quelle']))[0]
    seg = segmente_knapp([(b, n) for b, n in a['punkte']])
    # Probe: Die Angabe darf an keiner gemessenen Breite unter dem Bedarf liegen.
    for b, n in a['punkte']:
        for bis, s, c in seg:
            if bis is None or b <= bis:
                assert wert(s, c, b) >= n - 0.5, (a['src'], b, n, wert(s, c, b))
                break
    sizes = sizes_von(seg, a['foto'])
    # Alle Fassungen der Datei bis zur größten, die diese Stelle braucht
    breiten = [b for b in sorted(alle) if b <= max(a['breiten'])]
    quellen = ''
    for endung, typ in ((('avif', 'image/avif'), ('webp', 'image/webp')) if a['foto'] else (('webp', 'image/webp'),)):
        srcset = ', '.join(f'/assets/img/v/{ordner}/{stamm}-{b}.{endung} {b}w' for b in breiten)
        quellen += f'<source type="{typ}" srcset="{srcset}" sizes="{sizes}">'
    return f'<picture>{quellen}{img}</picture>'


def main():
    dateien = html_dateien()
    schrift = schriften_ablegen()
    texte = {}
    for d in dateien:
        html = open(d, encoding='utf-8').read()
        html = kopf_umstellen(roh(html), schrift)
        for t in IMG.findall(html):
            assert not any(re.search(r'\s%s="' % x, t) for x in BILD_ATTR), (d, t[:120])
        texte[d] = html
        with open(d, 'w', encoding='utf-8') as f:
            f.write(html)
    # Alte Schriftdateien werden nicht mehr gebraucht
    behalten = {os.path.basename(adresse) for _, adresse, _ in schrift}
    for name in os.listdir(f'{OUT}/assets/fonts'):
        if name not in behalten:
            os.remove(f'{OUT}/assets/fonts/{name}')
    if os.path.exists(f'{OUT}/assets/fonts.css'):
        os.remove(f'{OUT}/assets/fonts.css')

    # Messen (Seiten haben jetzt die endgültigen Schriften, die Bilder sind noch unverändert)
    try:
        import bilder_messen
        layout = bilder_messen.messen(OUT)
        with open(LAYOUT, 'w', encoding='utf-8') as f:
            json.dump(layout, f, ensure_ascii=False, separators=(',', ':'))
        print(f'  gemessen: {sum(len(v) for v in layout.values())} Bilder auf {len(layout)} Seiten')
    except ImportError as e:
        print(f'  ACHTUNG: keine neue Messung ({e}) – es gilt die letzte aus bilder_layout.json')
        layout = json.load(open(LAYOUT, encoding='utf-8'))

    plan, angaben = bilder_planen(layout)
    anzahl, neu = fassungen_erzeugen(plan)
    for d in dateien:
        pfad, html = seitenpfad(d), texte[d]
        tags = IMG.findall(html)
        je = angaben.get(pfad)
        assert je is not None and len(je) == len(tags), f'{pfad}: Messung passt nicht zur Seite ({len(tags)} Bilder im HTML)'
        zaehler = iter(range(len(tags)))

        def ersetzen(m):
            i = next(zaehler)
            a = je[i]
            if a is None:
                return m.group(0)
            assert f'src="{a["src"]}"' in m.group(0), (pfad, i, a['src'])
            return bild_tag(m.group(0), a, plan)
        html = IMG.sub(ersetzen, html)
        with open(d, 'w', encoding='utf-8') as f:
            f.write(html)
    gewicht = sum(os.path.getsize(os.path.join(w, x)) for w, _, xs in os.walk(f'{OUT}/assets/img/v') for x in xs)
    print(f'  Bilder: {anzahl} Fassungen ({neu} neu erzeugt), zusammen {gewicht / 1024 / 1024:.1f} MB; {len(dateien)} Seiten umgestellt')


if __name__ == '__main__':
    sys.path.insert(0, HIER)
    main()
