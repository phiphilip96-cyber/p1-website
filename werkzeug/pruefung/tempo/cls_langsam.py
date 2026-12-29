"""Verschiebungen (CLS) und Zeitpunkt des größten Elements (LCP) bei gedrosseltem Netz, alt gegen neu, kalter Cache."""
import sys
from playwright.sync_api import sync_playwright
INIT = """window.__cls = 0; window.__q = []; window.__lcp = 0; window.__lcpEl = '';
new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) { window.__cls += e.value;
  for (const s of (e.sources || [])) { const n = s.node; window.__q.push((n && n.nodeType === 1 ? (n.tagName + '.' + (n.className || '')).slice(0, 30) : (n && n.parentElement ? 'Text in ' + n.parentElement.tagName + '.' + (n.parentElement.className || '') : '?')) + ' ' + e.value.toFixed(4)); } } }).observe({type: 'layout-shift', buffered: true});
new PerformanceObserver(l => { for (const e of l.getEntries()) { window.__lcp = e.startTime; window.__lcpEl = (e.element ? e.element.tagName + '.' + (e.element.className || '') : '?') + (e.url ? ' ' + e.url.split('/').pop() : ''); } }).observe({type: 'largest-contentful-paint', buffered: true});"""
NETZE = {'langsames 4G': dict(latency=150, downloadThroughput=1.6e6 / 8, uploadThroughput=750e3 / 8), '3G': dict(latency=300, downloadThroughput=700e3 / 8, uploadThroughput=300e3 / 8)}
SEITEN = sys.argv[1].split(',') if len(sys.argv) > 1 else ['/', '/countdown/', '/kurse/', '/team/', '/kontakt/']
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for netz, werte in NETZE.items():
        for (geraet, w, h, dpr) in (('Handy', 390, 760, 3), ('Laptop', 1440, 900, 1)):
            for s in SEITEN:
                zeile = []
                for name, basis in (('alt', 'http://127.0.0.1:8781'), ('neu', 'http://127.0.0.1:8780')):
                    ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dpr)
                    p = ctx.new_page(); p.add_init_script(INIT)
                    cdp = ctx.new_cdp_session(p)
                    cdp.send('Network.enable'); cdp.send('Network.emulateNetworkConditions', dict(offline=False, **werte))
                    bytes_ = [0]
                    cdp.on('Network.loadingFinished', lambda e: bytes_.__setitem__(0, bytes_[0] + e.get('encodedDataLength', 0)))
                    try:
                        p.goto(basis + s, wait_until='load', timeout=180000)
                    except Exception as e:
                        zeile.append(f'{name}: Zeitüberschreitung'); ctx.close(); continue
                    p.wait_for_timeout(2500)
                    cls, lcp, el, lade = p.evaluate('[window.__cls, window.__lcp, window.__lcpEl, performance.getEntriesByType("navigation")[0].loadEventEnd]')
                    quellen = p.evaluate('window.__q.slice(0, 3)')
                    zeile.append(f'{name}: LCP {lcp/1000:5.2f}s ({el[:34]:34s}) geladen nach {lade/1000:5.1f}s, {bytes_[0]/1024:6.0f} KB, CLS {cls:.4f}' + (f' {quellen}' if cls > 0.02 else ''))
                    ctx.close()
                print(f'{netz:13s} {geraet:6s} {s:12s} ' + '\n' + ' ' * 34 + ''.join(z + '\n' + ' ' * 34 for z in zeile).rstrip())
    b.close()
