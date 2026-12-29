"""Erzeugt project/Popup.dc.html: das Pop-up „Startangebot 2027" der Startseite als eigenes Artboard.

Das Feld (<section class="pp">), der Knopf zum Wiederöffnen (.pp-pille) und der CSS-Block zwischen /*pp*/ und
/*pp-ende*/ sind die EINE Quelle: build.py übernimmt genau diese drei Stücke in die Startseite der echten Website.
Der Rest der Datei (angedeutete Startseite dahinter, Zustand offen/zu) ist nur für die Ansicht im Entwurf.
"""
import re

SRC = '/home/claude/p1site/project'
main = open(f'{SRC}/Main.dc.html').read()
kontakt = open(f'{SRC}/Kontakt.dc.html').read()

# Kopfzeile und Bühnenbild der Startseite als Hintergrund – wörtlich aus Main, damit es gleich aussieht
kopf = re.search(r'<header .*?</header>', main, re.S).group(0)
buehne = re.search(r'<section id="top".*?</section>', main, re.S).group(0)
buehne = buehne.replace('class="px" ', '').replace('class="hz" ', '')   # keine Scroll-/Einblend-Animation im Hintergrund
# dieselbe Kursliste wie im Kontaktformular – mit der Wahl für Unentschlossene an erster Stelle, damit ein
# unberührtes Auswahlfeld im CRM nicht als Kurswunsch „Kickboxen“ ankommt
kurse = re.search(r'<select name="kurs"[^>]*>(.*?)</select>', kontakt, re.S).group(1)
assert kurse.startswith('<option>Noch unsicher – bitte beraten</option>') and kurse.count('<option>') >= 11

HAKEN = ('<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"></path></svg>')

CSS = r'''/*pp*/
html{scrollbar-gutter:stable}
html:has(dialog.pp-dlg[open]){overflow:hidden}
.pp-ov{position:absolute;inset:0;z-index:60;display:flex;align-items:center;justify-content:center;padding:24px;box-sizing:border-box;background:rgba(0,0,0,.72);backdrop-filter:blur(3px)}
dialog.pp-dlg{position:fixed;inset:0;width:100%;height:100%;max-width:none;max-height:none;margin:0;padding:0;border:0;background:transparent;color:#FFFFFF;overflow:hidden}
dialog.pp-dlg[open]{display:flex;align-items:center;justify-content:center;padding:24px;box-sizing:border-box}
dialog.pp-dlg::backdrop{background:rgba(0,0,0,.72);backdrop-filter:blur(3px)}
.pp{position:relative;box-sizing:border-box;width:min(940px,100%);max-height:100%;overflow:auto;overscroll-behavior:contain;display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);background:#161616;border:1px solid #2E2E2E;border-radius:14px;box-shadow:0 40px 120px rgba(0,0,0,.65);color:#FFFFFF;font-family:'Source Sans 3',system-ui,sans-serif;font-size:17px;line-height:1.5;text-align:left;animation:ppIn .4s cubic-bezier(.2,.7,.2,1) both}
@keyframes ppIn{from{opacity:0;transform:translateY(28px) scale(.98)}to{opacity:1;transform:none}}
.pp-a{display:flex;flex-direction:column;padding:44px 40px;background:radial-gradient(ellipse at 0% 0%,rgba(239,124,35,.24) 0%,rgba(22,22,22,0) 64%)}
.pp-f{padding:44px 40px;background:#1C1C1C;border-left:1px solid #2A2A2A}
.pp:focus{outline:0}
.pp-x{position:absolute;top:10px;right:10px;z-index:2;width:44px;height:44px;display:flex;align-items:center;justify-content:center;padding:0;border:0;border-radius:999px;background:rgba(255,255,255,.08);color:#FFFFFF;cursor:pointer}
.pp-x:hover{background:rgba(255,255,255,.18)}
.pp-eb{margin:0;color:#EF7C23;font-weight:700;font-size:13px;letter-spacing:.2em;text-transform:uppercase}
.pp-h{margin:10px 0 14px;font-family:Oswald,sans-serif;font-weight:600;font-size:clamp(32px,4.2vw,46px);line-height:1.04;text-transform:uppercase}
.pp-t{margin:0;color:#D4D4D4}
.pp-l{list-style:none;margin:16px 0 24px;padding:0;display:grid;gap:10px;font-weight:600;font-size:19px}
.pp-l li{display:flex;align-items:center;gap:12px}
.pp-l svg{flex:0 0 22px;color:#EF7C23}
.pp-mma{display:flex;align-items:center;gap:16px;margin-top:auto;padding:16px 18px;border:1px dashed #EF7C23;border-radius:10px;background:rgba(239,124,35,.07)}
.pp-30{flex:0 0 auto;font-family:Oswald,sans-serif;font-weight:700;font-size:54px;line-height:1;color:#EF7C23}
.pp-mma strong{display:block;font-family:Oswald,sans-serif;font-weight:600;font-size:20px;line-height:1.15;letter-spacing:.02em;text-transform:uppercase}
.pp-k{display:block;margin-top:3px;color:#BDBDBD;font-size:15px;line-height:1.35}
.pp-cta{display:block;width:100%;box-sizing:border-box;cursor:pointer;border:0;background:#EF7C23;color:#0D0D0D;font:700 18px 'Source Sans 3',sans-serif;padding:16px 22px;border-radius:12px;text-align:center}
.pp-cta:hover{background:#FF9A4D}
.pp-cta[disabled]{opacity:.6;cursor:default;transform:none}
.pp-mob{display:none}
.pp-zur{margin:0 0 12px;padding:6px 0;border:0;background:none;color:#BDBDBD;font:600 15px 'Source Sans 3',sans-serif;cursor:pointer}
.pp-zur:hover{color:#FFFFFF}
.pp-h3{margin:0 44px 8px 0;font-family:Oswald,sans-serif;font-weight:600;font-size:28px;line-height:1.1;text-transform:uppercase;outline:0}
.pp-t2{margin:0 0 20px;color:#BDBDBD;font-size:16px}
.pp-form{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px}
.pp-form label{display:block;font-size:14px;font-weight:600;color:#D4D4D4}
.pp-form .pp-w,.pp-form .pp-cta{grid-column:1/-1}
.pp-form input[type=text],.pp-form input[type=tel],.pp-form input[type=email],.pp-form select{width:100%;box-sizing:border-box;margin-top:6px;padding:13px 14px;background:#0D0D0D;border:1px solid #333;border-radius:6px;color:#FFFFFF;font:400 16px 'Source Sans 3',sans-serif}
.pp-form input:focus,.pp-form select:focus{outline:2px solid #EF7C23;outline-offset:1px;border-color:#EF7C23}
.pp-form label.pp-ds{grid-column:1/-1;display:flex;gap:12px;align-items:flex-start;font-weight:400;color:#BDBDBD}
.pp-ds input{flex:0 0 22px;width:22px;height:22px;margin:1px 0 0;accent-color:#EF7C23}
.pp-x:focus-visible,.pp-cta:focus-visible,.pp-zur:focus-visible,.pp-pille:focus-visible{outline:2px solid #FFFFFF;outline-offset:2px}
.pp-pille{position:fixed;right:20px;bottom:20px;z-index:40;display:inline-flex;align-items:center;gap:10px;cursor:pointer;border:0;background:#EF7C23;color:#0D0D0D;font:700 16px 'Source Sans 3',sans-serif;padding:13px 20px;border-radius:999px;box-shadow:0 12px 32px rgba(0,0,0,.5)}
.pp-pille:hover{background:#FF9A4D}
.pp-pille[hidden]{display:none}
@media (max-width:859px){
.pp-ov,dialog.pp-dlg[open]{align-items:flex-end;padding:0}
.pp{width:100%;max-height:94%;grid-template-columns:minmax(0,1fr);border-radius:18px 18px 0 0;border-width:1px 0 0}
.pp[data-schritt="2"]{height:100%;max-height:100%;border-radius:0}
.pp-a,.pp-f{padding:30px 20px calc(24px + env(safe-area-inset-bottom))}
.pp-f{border-left:0}
.pp[data-schritt="1"] .pp-f,.pp[data-schritt="2"] .pp-a{display:none}
.pp-mob{display:block}
.pp-a .pp-cta{margin-top:22px}
.pp-h{margin-right:44px}
.pp-pille{right:14px;bottom:calc(14px + env(safe-area-inset-bottom))}
}
@media (min-width:860px) and (max-height:780px){
dialog.pp-dlg[open],.pp-ov{padding:12px}
.pp-a,.pp-f{padding:28px 32px}
.pp-h{font-size:36px;margin:8px 0 10px}
.pp-l{margin:12px 0 18px;gap:6px;font-size:18px}
.pp-mma{padding:12px 16px}
.pp-30{font-size:44px}
.pp-h3{font-size:24px}
.pp-t2{margin-bottom:14px;font-size:15px}
.pp-form{gap:10px}
.pp-form input[type=text],.pp-form input[type=tel],.pp-form input[type=email],.pp-form select{padding:10px 12px;margin-top:4px}
.pp-cta{padding:14px 20px}
}
@media (max-width:380px){
.pp-h{font-size:30px}
.pp-l{font-size:18px;gap:8px;margin-bottom:18px}
.pp-mma{gap:12px;padding:14px}
.pp-30{font-size:46px}
.pp-mma strong{font-size:18px}
.pp-cta{font-size:17px;padding:15px 12px}
.pp-a .pp-cta{margin-top:18px}
}
/*pp-ende*/'''

FELD = f'''<section class="pp" data-schritt="{{{{schritt}}}}" role="dialog" aria-modal="true" aria-labelledby="pp-titel">
<button class="pp-x" type="button" data-pp="zu" aria-label="Schließen" onClick="{{{{schliessen}}}}"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"></path></svg></button>
<div class="pp-a">
<p class="pp-eb">Startangebot 2027</p>
<h2 class="pp-h" id="pp-titel">Starte mit dem <span style="color:#EF7C23">kompletten Startpaket</span></h2>
<p class="pp-t">Zum Startangebot gehört alles, was du fürs Training brauchst:</p>
<ul class="pp-l">
<li>{HAKEN}T-Shirt</li>
<li>{HAKEN}Boxhandschuhe</li>
<li>{HAKEN}Schienbeinschoner</li>
</ul>
<div class="pp-mma"><span class="pp-30">30</span><div><strong>Exklusive MMA-Pakete</strong><span class="pp-k">Limitiert – alle Details bekommst du beim Probetraining.</span></div></div>
<button class="btn pp-cta pp-mob" type="button" data-pp="weiter" onClick="{{{{weiter}}}}">Kostenloses Probetraining sichern</button>
</div>
<div class="pp-f">
<button class="pp-zur pp-mob" type="button" data-pp="zurueck" onClick="{{{{zurueck}}}}">‹ Zum Angebot</button>
<h3 class="pp-h3" tabindex="-1">Kostenloses Probetraining sichern</h3>
<p class="pp-t2">Trag dich ein – wir melden uns so schnell wie möglich bei dir und machen deinen Termin fest.</p>
<form class="pp-form" aria-label="Probetraining anfragen">
<label>Vorname<input type="text" name="vorname" autocomplete="given-name"></label>
<label>Nachname<input type="text" name="nachname" autocomplete="family-name"></label>
<label class="pp-w">Telefon<input type="tel" name="tel" autocomplete="tel"></label>
<label class="pp-w">E-Mail<input type="email" name="email" autocomplete="email"></label>
<label class="pp-w">Welcher Kurs interessiert dich?<select name="kurs">{kurse}</select></label>
<label class="pp-ds"><input type="checkbox" name="datenschutz" required><span>Ich habe die <a href="Datenschutz.dc.html" target="_blank" rel="noopener" style="color:#EF7C23">Datenschutzerklärung</a> gelesen und stimme der Verarbeitung meiner Daten zu.</span></label>
<button class="btn pp-cta" type="button">Probetraining sichern</button>
</form>
</div>
</section>'''

PILLE = ('<button class="pp-pille" type="button" data-pp="pille" onClick="{{auf}}">'
         '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2l2.6 6.6L21 9.3l-5 4.3 1.6 6.9L12 16.9 6.4 20.5 8 13.6 3 9.3l6.4-.7z"></path></svg>'
         'Startangebot 2027</button>')

html = f'''<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<title>P1 – Pop-up Startangebot</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Oswald:wght@500;600;700&family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
<style>
body{{margin:0;background:#141414}}
a{{color:#EF7C23;text-decoration:none}}a:hover{{color:#FF9A4D}}
.btn{{transition:background .2s,transform .2s}}.btn:hover{{transform:translateY(-2px)}}
{CSS}
</style>
</helmet>
<div style="position:relative;height:100vh;min-height:560px;overflow:hidden;background:#141414;color:#FFFFFF;font-family:'Source Sans 3',system-ui,sans-serif;font-size:17px;line-height:1.6">
{kopf}
{buehne}
<sc-if value="{{{{offen}}}}" hint-placeholder-val="{{{{true}}}}">
<div class="pp-ov">
{FELD}
</div>
</sc-if>
<sc-if value="{{{{zu}}}}" hint-placeholder-val="{{{{false}}}}">
{PILLE}
</sc-if>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1440,"height":900}}}}'>
class Component extends DCLogic {{
  constructor(p) {{ super(p); this.state = {{ offen: true, schritt: 1 }}; }}
  renderVals() {{
    var self = this;
    return {{
      offen: this.state.offen, zu: !this.state.offen, schritt: this.state.schritt,
      weiter: function () {{ self.setState({{ schritt: 2 }}); }},
      zurueck: function () {{ self.setState({{ schritt: 1 }}); }},
      schliessen: function () {{ self.setState({{ offen: false }}); }},
      auf: function () {{ self.setState({{ offen: true, schritt: 1 }}); }}
    }};
  }}
}}
</script>
</body>
</html>
'''
open(f'{SRC}/Popup.dc.html', 'w').write(html)
print('Popup.dc.html', len(html))
