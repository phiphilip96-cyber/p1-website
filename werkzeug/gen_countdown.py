"""Erzeugt project/Countdown.dc.html (Countdown bis 01.01.2027 + Newsletter-Anmeldung).
Kopf (Schriften, gemeinsames CSS) kommt aus Team.dc.html, damit die Seite wie der Rest aussieht."""
import sys

SRC = '/home/claude/p1site/project'
T = open(f'{SRC}/Team.dc.html').read().split('\n')
h_ende = next(i for i, l in enumerate(T) if l.startswith('</helmet>'))
kopf = '\n'.join(T[:h_ende + 1]).replace('<title>P1 – Team</title>', '<title>P1 – Countdown 2027</title>')

EXTRA_CSS = '''.cdn{font-variant-numeric:tabular-nums}
.ls{display:none}
.redact{display:block;height:14px;border-radius:3px;background:#0A0A0A;margin:10px 0}
#liste{scroll-margin-top:96px}
.fld{width:100%;box-sizing:border-box;padding:14px;border-radius:10px;border:1px solid #333;background:#121212;color:#FFFFFF;font:inherit;font-weight:400}
.fld:focus{outline:2px solid #EF7C23;outline-offset:1px;border-color:#EF7C23}
@media (max-width:760px){.g27{display:none}}
@media (max-width:560px){.lw{display:none}.ls{display:inline}.stamp{position:static!important;display:inline-block;margin:0 0 18px;transform:rotate(-3deg)!important}}
'''
assert 'html,body{overflow-x:clip}' in kopf
kopf = kopf.replace('html,body{overflow-x:clip}', EXTRA_CSS + 'html,body{overflow-x:clip}', 1)

LOGO = '/_blob/f6ea7a31ac7c3a121a4d1fd6a31f130a'
PHILIP = '/_blob/a8a1c39639911d730f582022e5d63ae4'
SILHOUETTE = '/_blob/0a77ab1f9ba364f9e5782b1e82bf2c30'
SVG = ('<svg aria-hidden="true" width="52" height="52" viewBox="0 0 64 64" fill="none" stroke="#EF7C23" '
       'stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round">')
ICON = {
    'plan': SVG + '<rect x="8" y="12" width="48" height="44" rx="4"></rect><path d="M8 24h48M20 6v10M44 6v10M18 34h8M30 34h8M42 34h4M18 44h8M30 44h8"></path></svg>',
    'team': SVG + '<circle cx="22" cy="20" r="8"></circle><circle cx="44" cy="22" r="6"></circle><path d="M8 54c0-9 6-16 14-16s14 7 14 16M36 40c2-2 5-3 8-3 7 0 12 6 12 14"></path></svg>',
    'start': SVG + '<rect x="8" y="24" width="48" height="32" rx="3"></rect><path d="M4 16h56v8H4zM32 16v40M32 16c-4-8-16-10-16-2 0 3 4 2 16 2M32 16c4-8 16-10 16-2 0 3-4 2-16 2"></path></svg>',
    'shirt': SVG + '<path d="M22 8l-14 8 5 12 6-3v31h26V25l6 3 5-12-14-8c-1 5-5 8-10 8s-9-3-10-8z"></path></svg>',
    'glove': SVG + '<path d="M18 30V18c0-6 5-10 11-10h8c7 0 13 6 13 13v13c0 6-4 10-10 10H26c-5 0-8-3-8-8z"></path><path d="M18 30c-5 0-8 3-8 7s3 7 8 7"></path><path d="M24 46v10h20V46"></path><path d="M24 26h18"></path></svg>',
    'shin': SVG + '<path d="M22 6h20c2 0 3 2 3 4l-3 44c0 3-3 4-6 4h-8c-3 0-6-1-6-4l-3-44c0-2 1-4 3-4z"></path><path d="M25 18h14M25 30h14M26 42h12"></path></svg>',
}


def karte(icon, titel, text, basis='240px'):
    return (f'<div class="rv card" style="flex:1 1 {basis};border:1px solid #262626;border-radius:12px;background:#1F1F1F;'
            f'padding:28px;display:flex;flex-direction:column;gap:14px">\n{ICON[icon]}\n'
            f'<h3 style="margin:0;font-family:Oswald,sans-serif;font-weight:600;font-size:26px;line-height:1.1;text-transform:uppercase">{titel}</h3>\n'
            f'<p style="margin:0;color:#BDBDBD;font-size:15px">{text}</p>\n</div>')


def einheit(key, lang, kurz):
    return ('<div style="flex:1 1 0;min-width:0;border:1px solid #2A2A2A;border-radius:14px;background:rgba(24,24,24,.9);'
            'padding:clamp(12px,2vw,22px) 6px;text-align:center">'
            f'<div class="cdn" style="font-family:Oswald,sans-serif;font-weight:700;font-size:clamp(40px,7vw,84px);line-height:1">{{{{{key}}}}}</div>'
            '<div style="margin-top:8px;color:#A3A3A3;font-size:12px;letter-spacing:.2em;text-transform:uppercase">'
            f'<span class="lw">{lang}</span><span class="ls">{kurz}</span></div></div>')


EINWILLIGUNG = ('Ja, ich möchte den Newsletter des P1 Performance Center per E-Mail erhalten – mit Infos zu Kursplan, '
                'Trainern und Angeboten. Abmelden kann ich mich jederzeit über den Link in jeder E-Mail.')

BODY = f'''<div id="top" style="min-height:100vh;background:#141414;color:#FFFFFF;font-family:'Source Sans 3',system-ui,sans-serif;font-size:17px;line-height:1.6">
<header style="position:sticky;top:0;z-index:20;background:rgba(13,13,13,.92);backdrop-filter:blur(10px);border-bottom:1px solid #222">
<div style="max-width:1280px;margin:0 auto;padding:16px 24px;display:flex;align-items:center;justify-content:space-between;gap:16px">
<a href="Main.dc.html" aria-label="Zur Startseite" style="display:flex;align-items:center">
<img src="{LOGO}" alt="P1 Performance Center Eutingen" style="height:40px;width:auto;display:block">
</a>
<a class="btn" href="#liste" style="background:#EF7C23;color:#0D0D0D;font-weight:700;font-size:17px;padding:14px 22px;border-radius:12px">Auf die Liste</a>
</div>
</header>

<section style="position:relative;overflow:hidden;border-bottom:1px solid #222;background:radial-gradient(ellipse 70% 70% at 25% 0%,rgba(239,124,35,.22),rgba(20,20,20,0) 70%)">
<div aria-hidden="true" class="g27" style="position:absolute;left:50%;top:46%;transform:translate(-50%,-50%);font-family:Oswald,sans-serif;font-weight:700;font-size:clamp(170px,36vw,560px);line-height:.8;letter-spacing:.02em;color:transparent;-webkit-text-stroke:1.5px rgba(255,255,255,.055);white-space:nowrap;pointer-events:none">2027</div>
<div style="position:relative;max-width:1280px;margin:0 auto;padding:96px 24px;display:flex;flex-wrap:wrap;gap:56px;align-items:center">
<div style="flex:1 1 560px;min-width:0">
<p class="hz" style="margin:0;color:#EF7C23;font-weight:700;font-size:14px;letter-spacing:.3em;text-transform:uppercase">Ab 01.01.2027</p>
<h1 class="hz" style="margin:14px 0 0;font-family:Oswald,sans-serif;font-weight:700;font-size:clamp(50px,7.4vw,104px);line-height:.95;text-transform:uppercase;letter-spacing:-.01em">Neues Jahr.<br><span style="color:#EF7C23">Dein Start.</span></h1>
<p class="hz" style="margin:22px 0 0;max-width:560px;color:#D4D4D4;font-size:19px">Am 1. Januar 2027 kommen der neue Kursplan, neue Trainer und unser Startangebot mit komplettem Startpaket. Trag dich ein und erfahre alles zuerst.</p>
<sc-if value="{{{{running}}}}" hint-placeholder-val="{{{{true}}}}">
<div role="timer" aria-label="Countdown bis zum 1. Januar 2027" style="margin:40px 0 0;max-width:640px;display:flex;gap:clamp(8px,1.4vw,14px)">
{einheit('d', 'Tage', 'Tage')}
{einheit('h', 'Stunden', 'Std.')}
{einheit('m', 'Minuten', 'Min.')}
{einheit('s', 'Sekunden', 'Sek.')}
</div>
</sc-if>
<sc-if value="{{{{live}}}}" hint-placeholder-val="{{{{false}}}}">
<div style="margin:40px 0 0;max-width:640px;border:1px solid #EF7C23;border-radius:14px;padding:28px;background:rgba(239,124,35,.08)">
<div style="font-family:Oswald,sans-serif;font-weight:700;font-size:44px;line-height:1;text-transform:uppercase">Es ist so weit.</div>
<p style="margin:10px 0 18px;color:#D4D4D4">Der neue Kursplan, die neuen Trainer und das Startangebot sind da.</p>
<a class="btn" href="Main.dc.html" style="display:inline-block;background:#EF7C23;color:#0D0D0D;font-weight:700;padding:14px 24px;border-radius:12px">Zur Website</a>
</div>
</sc-if>
</div>
<form id="liste" action="#" method="post" style="flex:1 1 380px;max-width:520px;box-sizing:border-box;border:1px solid #2E2E2E;border-radius:16px;background:#1C1C1C;padding:32px;display:flex;flex-direction:column;gap:16px;box-shadow:0 24px 60px rgba(0,0,0,.45)">
<div>
<p style="margin:0;color:#EF7C23;font-weight:700;font-size:13px;letter-spacing:.24em;text-transform:uppercase">Die Liste</p>
<h2 style="margin:6px 0 8px;font-family:Oswald,sans-serif;font-weight:600;font-size:34px;line-height:1.05">Erfahre es zuerst</h2>
<p style="margin:0;color:#BDBDBD;font-size:15px">Kursplan, Trainer, Startangebot und die 30 MMA-Pakete – per E-Mail direkt zu dir.</p>
</div>
<label style="display:flex;flex-direction:column;gap:6px;font-size:14px;font-weight:600;color:#D4D4D4">Vorname
<input class="fld" type="text" name="vorname" required minlength="2" maxlength="60" autocomplete="given-name">
</label>
<label style="display:flex;flex-direction:column;gap:6px;font-size:14px;font-weight:600;color:#D4D4D4">E-Mail
<input class="fld" type="email" name="email" required maxlength="120" autocomplete="email">
</label>
<label style="display:flex;gap:12px;align-items:flex-start;font-size:14px;color:#BDBDBD">
<input type="checkbox" name="einwilligung" value="1" required style="flex:0 0 22px;width:22px;height:22px;margin:2px 0 0;accent-color:#EF7C23">
<span>{EINWILLIGUNG} Hinweise in der <a href="Datenschutz.dc.html" style="color:#EF7C23">Datenschutzerklärung</a>.</span>
</label>
<button class="btn" type="submit" style="border:0;cursor:pointer;background:#EF7C23;color:#0D0D0D;font:inherit;font-weight:700;font-size:18px;padding:16px;border-radius:12px">Auf die Liste setzen</button>
<p style="margin:0;color:#8A8A8A;font-size:13px">Du bekommst gleich eine E-Mail von uns. Erst wenn du den Link darin bestätigst, bist du auf der Liste.</p>
</form>
</div>
</section>

<section style="border-bottom:1px solid #222">
<div style="max-width:1280px;margin:0 auto;padding:96px 24px">
<p style="margin:0;text-align:center;color:#A3A3A3;font-size:14px;letter-spacing:.28em;text-transform:uppercase">Ab 1. Januar</p>
<h2 class="rv" style="margin:10px 0 48px;text-align:center;font-family:Oswald,sans-serif;font-weight:600;font-size:clamp(34px,4.5vw,56px);line-height:1.05">Das kommt auf dich zu</h2>
<div style="display:flex;flex-wrap:wrap;gap:20px">
{karte('plan', 'Neuer Kursplan', 'Der Kursplan 2027 für Kinder, Jugendliche, Frauen und Erwachsene.')}
{karte('team', 'Neue Trainer', 'Neue Gesichter im Coaching-Team – darunter ein neuer Headcoach.')}
{karte('start', 'Startangebot', 'Dein Einstieg ab dem 1. Januar – mit komplettem Startpaket.')}
</div>
</div>
</section>

<section style="background:#101010;border-bottom:1px solid #222">
<div style="max-width:1280px;margin:0 auto;padding:96px 24px;display:flex;flex-wrap:wrap;gap:56px;align-items:center">
<div class="rv" style="flex:1 1 520px;min-width:0;display:flex;gap:clamp(10px,1.6vw,18px)">
<figure style="flex:1 1 0;min-width:0;margin:0;position:relative;border-radius:14px;overflow:hidden;border:1px solid #262626;background:#1A1A1A">
<img src="{PHILIP}" alt="Headcoach Philip Nguyen im P1-Headcoach-Shirt" style="display:block;width:100%;height:clamp(280px,36vw,480px);object-fit:cover;object-position:50% 15%">
<figcaption style="position:absolute;left:0;right:0;bottom:0;padding:48px 18px 16px;background:linear-gradient(0deg,rgba(10,10,10,.94),rgba(10,10,10,0))">
<span style="display:block;color:#EF7C23;font-weight:700;font-size:12px;letter-spacing:.2em;text-transform:uppercase">Headcoach</span>
<span style="display:block;font-family:Oswald,sans-serif;font-weight:600;font-size:clamp(20px,2.2vw,28px);line-height:1.1">Philip Nguyen</span>
</figcaption>
</figure>
<figure style="flex:1 1 0;min-width:0;margin:0;position:relative;border-radius:14px;overflow:hidden;border:1px solid #EF7C23;background:radial-gradient(ellipse 85% 70% at 50% 42%,rgba(239,124,35,.62),rgba(239,124,35,.12) 62%,#141414 100%)">
<div aria-hidden="true" style="position:absolute;left:50%;top:8%;transform:translateX(-50%);font-family:Oswald,sans-serif;font-weight:700;font-size:clamp(110px,15vw,220px);line-height:1;color:transparent;-webkit-text-stroke:2px rgba(13,13,13,.28)">?</div>
<img src="{SILHOUETTE}" alt="Silhouette des neuen Headcoachs" style="position:relative;display:block;width:100%;height:clamp(280px,36vw,480px);object-fit:contain;object-position:50% 100%;filter:drop-shadow(0 0 26px rgba(239,124,35,.55))">
<figcaption style="position:absolute;left:0;right:0;bottom:0;padding:48px 18px 16px;background:linear-gradient(0deg,rgba(10,10,10,.94),rgba(10,10,10,0))">
<span style="display:block;color:#EF7C23;font-weight:700;font-size:12px;letter-spacing:.2em;text-transform:uppercase">Neuer Headcoach</span>
<span style="display:block;font-family:Oswald,sans-serif;font-weight:600;font-size:clamp(20px,2.2vw,28px);line-height:1.1;letter-spacing:.18em">? ? ?</span>
</figcaption>
</figure>
</div>
<div class="rv" style="flex:1 1 400px;min-width:0">
<p style="margin:0;color:#EF7C23;font-weight:700;font-size:14px;letter-spacing:.24em;text-transform:uppercase">Neu ab 1. Januar</p>
<h2 style="margin:10px 0 20px;font-family:Oswald,sans-serif;font-weight:600;font-size:clamp(34px,4.5vw,56px);line-height:1.05">Ein neuer Headcoach an Philips Seite</h2>
<ul style="margin:0 0 22px;padding:0;list-style:none;display:flex;flex-direction:column;gap:12px;font-size:19px;color:#FFFFFF">
<li style="display:flex;gap:12px;align-items:baseline"><span aria-hidden="true" style="color:#EF7C23;font-weight:700">—</span><span>Purple Belt im BJJ</span></li>
<li style="display:flex;gap:12px;align-items:baseline"><span aria-hidden="true" style="color:#EF7C23;font-weight:700">—</span><span>Headcoach MMA und BJJ</span></li>
<li style="display:flex;gap:12px;align-items:baseline"><span aria-hidden="true" style="color:#EF7C23;font-weight:700">—</span><span>Aus dem Mach 1 in Karlsruhe</span></li>
</ul>
<p style="margin:0 0 26px;color:#BDBDBD;max-width:460px">Wer es ist, verraten wir am 1. Januar – zuerst denen, die auf der Liste stehen.</p>
<a class="btn" href="#liste" style="display:inline-block;background:#EF7C23;color:#0D0D0D;font-weight:700;font-size:17px;padding:14px 24px;border-radius:12px">Auf die Liste</a>
</div>
</div>
</section>

<section style="background:#121212;border-bottom:1px solid #222">
<div style="max-width:1280px;margin:0 auto;padding:96px 24px;display:flex;flex-wrap:wrap;gap:48px;align-items:center">
<div class="rv" style="flex:1 1 340px;min-width:0">
<p style="margin:0;color:#EF7C23;font-weight:700;font-size:14px;letter-spacing:.24em;text-transform:uppercase">Im Startangebot</p>
<h2 style="margin:10px 0 16px;font-family:Oswald,sans-serif;font-weight:600;font-size:clamp(34px,4.5vw,56px);line-height:1.05">Das komplette Startpaket</h2>
<p style="margin:0;color:#BDBDBD;max-width:440px">Zum Startangebot gehört alles, was du fürs Training brauchst: T-Shirt, Boxhandschuhe und Schienbeinschoner.</p>
</div>
<div style="flex:1 1 560px;min-width:0;display:flex;flex-wrap:wrap;gap:16px">
{karte('shirt', 'T-Shirt', 'Dein Shirt fürs Training.', '160px')}
{karte('glove', 'Boxhand&shy;schuhe', 'Für Pratzen, Sandsack und Partnerübungen.', '160px')}
{karte('shin', 'Schienbein&shy;schoner', 'Schutz bei Kicks und Partnerübungen.', '160px')}
</div>
</div>
</section>

<section style="border-bottom:1px solid #222">
<div style="max-width:980px;margin:0 auto;padding:96px 24px">
<div class="rv" style="position:relative;border:1px dashed #4A4A4A;border-radius:16px;background:repeating-linear-gradient(135deg,#1B1B1B 0 18px,#171717 18px 36px);padding:clamp(28px,5vw,56px);overflow:hidden">
<div class="stamp" aria-hidden="true" style="position:absolute;top:30px;right:28px;transform:rotate(-8deg);border:3px solid #EF7C23;color:#EF7C23;font-family:Oswald,sans-serif;font-weight:700;font-size:26px;line-height:1;letter-spacing:.14em;padding:8px 16px;border-radius:6px">TOP SECRET</div>
<p style="margin:0;color:#A3A3A3;font-size:13px;letter-spacing:.3em;text-transform:uppercase">Streng limitiert</p>
<h2 style="margin:12px 0 10px;font-family:Oswald,sans-serif;font-weight:700;font-size:clamp(40px,6.4vw,80px);line-height:1;text-transform:uppercase"><span style="color:#EF7C23">30</span> exklusive<br>MMA-Pakete</h2>
<p style="margin:0 0 22px;color:#D4D4D4;max-width:520px">Was drin ist, bleibt bis zum 1. Januar geheim. Wer auf der Liste steht, erfährt es zuerst.</p>
<div aria-hidden="true" style="max-width:520px"><span class="redact" style="width:92%"></span><span class="redact" style="width:78%"></span><span class="redact" style="width:61%"></span></div>
<a class="btn" href="#liste" style="display:inline-block;margin-top:26px;background:#EF7C23;color:#0D0D0D;font-weight:700;font-size:17px;padding:14px 24px;border-radius:12px">Auf die Liste</a>
</div>
</div>
</section>

<footer style="background:#0A0A0A">
<div style="max-width:1280px;margin:0 auto;padding:56px 24px 32px;display:flex;flex-wrap:wrap;gap:40px;justify-content:space-between;align-items:flex-start">
<div style="flex:1 1 280px">
<img src="{LOGO}" alt="P1 Performance Center Eutingen" style="height:56px;width:auto;display:block">
<p style="margin:16px 0 0;color:#A3A3A3;max-width:300px">Coaching mit System. Kampfsport und Fitness in Pforzheim-Eutingen.</p>
</div>
<div style="flex:1 1 220px">
<h3 style="margin:0 0 12px;font-size:13px;letter-spacing:.2em;color:#EF7C23">KONTAKT</h3>
<p style="margin:0;display:flex;flex-direction:column;gap:4px;color:#D4D4D4">
<span>Georg-Stieß-Straße 2, 75181 Pforzheim-Eutingen</span>
<a href="tel:+4917686477728" style="color:#D4D4D4">0176 86477728</a>
<a href="mailto:info@p1-pforzheim.de" style="color:#D4D4D4">info@p1-pforzheim.de</a>
</p>
</div>
<div style="flex:1 1 160px">
<h3 style="margin:0 0 12px;font-size:13px;letter-spacing:.2em;color:#EF7C23">RECHTLICHES</h3>
<p style="margin:0;display:flex;flex-direction:column;gap:4px">
<a href="Impressum.dc.html" style="color:#D4D4D4">Impressum</a>
<a href="Datenschutz.dc.html" style="color:#D4D4D4">Datenschutz</a>
</p>
</div>
</div>
<div style="max-width:1280px;margin:0 auto;padding:24px;border-top:1px solid #1E1E1E;color:#8A8A8A;font-size:13px">© 2026 P1 Performance Center GmbH</div>
</footer>
</div>'''

HOEHE = int(sys.argv[1]) if len(sys.argv) > 1 else 2900
SCRIPT = f'''<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1440,"height":{HOEHE}}}}}'>
class Component extends DCLogic {{
  constructor(p) {{ super(p); this.state = {{ now: Date.now() }}; }}
  componentDidMount() {{ var self = this; this.takt = setInterval(function () {{ self.setState({{ now: Date.now() }}); }}, 1000); }}
  componentWillUnmount() {{ clearInterval(this.takt); }}
  renderVals() {{
    var ziel = Date.parse('2027-01-01T00:00:00+01:00');
    var rest = Math.max(0, ziel - this.state.now);
    var s = Math.floor(rest / 1000);
    function zz(n) {{ return n < 10 ? '0' + n : '' + n; }}
    return {{
      running: rest > 0, live: rest <= 0,
      d: zz(Math.floor(s / 86400)), h: zz(Math.floor(s % 86400 / 3600)),
      m: zz(Math.floor(s % 3600 / 60)), s: zz(s % 60)
    }};
  }}
}}
</script>
</body>
</html>
'''
open(f'{SRC}/Countdown.dc.html', 'w').write(kopf + '\n' + BODY + '\n</x-dc>\n' + SCRIPT)
print('Countdown.dc.html geschrieben, Höhe', HOEHE)
