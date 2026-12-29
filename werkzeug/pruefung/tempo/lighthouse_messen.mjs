// Lighthouse-Messung (Leistung) gegen den lokalen Nachbau. Aufruf: node messen.mjs <Kennung> <Basis-URL> [Läufe]
import lighthouse from 'lighthouse';
import * as chromeLauncher from 'chrome-launcher';
import desktopConfig from 'lighthouse/core/config/desktop-config.js';
import fs from 'fs';
const [kennung, basis, laeufeS] = process.argv.slice(2);
const laeufe = parseInt(laeufeS || '3', 10);
const seiten = (process.env.SEITEN || '/,/countdown/,/kurse/,/team/,/kontakt/,/kursplan/').split(',');
const median = a => { const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
const erg = {};
const chrome = await chromeLauncher.launch({chromePath: '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome', chromeFlags: ['--headless=new', '--no-sandbox', '--disable-gpu', '--no-proxy-server']});
try {
  for (const form of ['mobil', 'desktop']) {
    for (const s of seiten) {
      const werte = [];
      let letzter = null;
      for (let i = 0; i < laeufe; i++) {
        const r = await lighthouse(basis + s, {port: chrome.port, onlyCategories: ['performance'], output: 'json', logLevel: 'error'}, form === 'desktop' ? desktopConfig : undefined);
        const a = r.lhr.audits;
        werte.push({punkte: Math.round(r.lhr.categories.performance.score * 100), fcp: a['first-contentful-paint'].numericValue, lcp: a['largest-contentful-paint'].numericValue,
          tbt: a['total-blocking-time'].numericValue, cls: a['cumulative-layout-shift'].numericValue, si: a['speed-index'].numericValue,
          bytes: a['total-byte-weight'].numericValue, anfragen: a['network-requests'].details.items.length});
        letzter = r.lhr;
      }
      const m = {}; for (const k of Object.keys(werte[0])) m[k] = median(werte.map(w => w[k]));
      const a = letzter.audits;
      m.lcpElement = (a['largest-contentful-paint-element']?.details?.items?.[0]?.items?.[0]?.node?.snippet || '').slice(0, 140);
      m.hinweise = Object.values(a).filter(x => x.score !== null && x.score < 0.9 && x.details && (x.details.overallSavingsMs > 50 || x.details.overallSavingsBytes > 20000))
        .map(x => `${x.id}: ${x.displayValue || ''}`.trim()).slice(0, 12);
      m.schichten = (a['layout-shifts']?.details?.items || []).slice(0, 4).map(x => `${(x.node?.snippet || '').slice(0, 90)} (${x.score?.toFixed?.(3)})`);
      erg[`${form} ${s}`] = m;
      console.log(`${form.padEnd(7)} ${s.padEnd(12)} Punkte ${String(m.punkte).padStart(3)}  FCP ${(m.fcp/1000).toFixed(2)}s  LCP ${(m.lcp/1000).toFixed(2)}s  TBT ${Math.round(m.tbt)}ms  CLS ${m.cls.toFixed(3)}  SI ${(m.si/1000).toFixed(2)}s  ${(m.bytes/1024).toFixed(0)} KB  ${m.anfragen} Anfragen`);
    }
  }
} finally { await chrome.kill(); }
fs.writeFileSync(`/home/claude/tempo/lh/${kennung}.json`, JSON.stringify(erg, null, 1));
