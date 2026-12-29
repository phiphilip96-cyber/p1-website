import re, os, json, shutil, glob
SRC='/home/claude/p1site/project'; OUT='/home/claude/site/p1-website'
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT+'/assets/img'); os.makedirs(OUT+'/assets/fonts')
# assets map
amap={}
for line in open('/home/claude/site/assets.txt'):
    i,sha=line.split()
    for l in open('/home/claude/site/local_sha.txt'):
        h,p=l.split(None,1)
        if h==sha: amap[i]='/home/claude/'+p.strip(); break
NAMES={'f6ea7a31ac7c3a121a4d1fd6a31f130a':'p1-logo-weiss.png','bb6bb64821414fa683a26af6ec876a69':'ceeroc-logo.png','ce590771443940cbf0a1667301371fdc':'wettkampfteam.jpg'}
blob2url={}
for i,p in amap.items():
    n=NAMES.get(i, os.path.basename(p))
    shutil.copy(p, f'{OUT}/assets/img/{n}'); blob2url[i]=f'/assets/img/{n}'
# fonts
fd=glob.glob('/tmp/fonts/fontsource-oswald-*/files')[0]; sd=glob.glob('/tmp/fonts/fontsource-source-sans-3-*/files')[0]
ff=[]
for w in (500,600,700):
    shutil.copy(f'{fd}/oswald-latin-{w}-normal.woff2',f'{OUT}/assets/fonts/'); ff.append(f"@font-face{{font-family:Oswald;font-style:normal;font-weight:{w};font-display:swap;src:url(/assets/fonts/oswald-latin-{w}-normal.woff2) format('woff2')}}")
for w in (400,600,700):
    shutil.copy(f'{sd}/source-sans-3-latin-{w}-normal.woff2',f'{OUT}/assets/fonts/'); ff.append(f"@font-face{{font-family:'Source Sans 3';font-style:normal;font-weight:{w};font-display:swap;src:url(/assets/fonts/source-sans-3-latin-{w}-normal.woff2) format('woff2')}}")
open(f'{OUT}/assets/fonts.css','w').write('\n'.join(ff)+'\n')
PAGES=[('Main','', 'Kampfsport in Pforzheim – Kickboxen, Muay Thai, MMA & Fitness | P1 Performance Center','Kampfsport und Fitness in Pforzheim-Eutingen: Kickboxen, Muay Thai, MMA, BJJ, Frauenkurse und Kindertraining ab 3 Jahren. Offizielle WKU-Verbandsschule. Jetzt kostenloses Probetraining anfragen.'),
 ('Kurse','kurse','Kurse – Kickboxen, Muay Thai, MMA, BJJ, Frauen & Kids | P1 Performance Center','Alle Kurse im P1 Performance Center Pforzheim: gemischte Kurse, Frauenkurse sowie Kinder- und Jugendtraining mit Zeiten.'),
 ('Kursplan','kursplan','Kursplan 2027 | P1 Performance Center Pforzheim','Der Kursplan 2027 des P1 Performance Center in Pforzheim-Eutingen – alle Zeiten auf einen Blick. Tagesaktuell in der P1-App.'),
 ('Team','team','Team | P1 Performance Center Pforzheim','Die Coaches des P1 Performance Center in Pforzheim-Eutingen.'),
 ('Kontakt','kontakt','Kontakt & Probetraining | P1 Performance Center Pforzheim','Kostenloses Probetraining im P1 Performance Center anfragen – Georg-Stieß-Straße 2, 75181 Pforzheim-Eutingen.'),
 ('Countdown','countdown','Ab 01.01.2027: Neuer Kursplan, neue Trainer, Startangebot | P1 Performance Center','Am 1. Januar 2027 kommen der neue Kursplan, neue Trainer und das Startangebot mit komplettem Startpaket. Jetzt auf die Liste setzen und alles zuerst erfahren.'),
 ('Impressum','impressum','Impressum | P1 Performance Center','Impressum der P1 Performance Center GmbH.'),
 ('Datenschutz','datenschutz','Datenschutzerklärung | P1 Performance Center','Datenschutzerklärung der P1 Performance Center GmbH.')]
slug={p[0]:p[1] for p in PAGES}
def fixlinks(s):
    def r(m):
        name,anchor=m.group(1),m.group(2) or ''
        if name not in slug: return m.group(0)
        u='/' if slug[name]=='' else f'/{slug[name]}/'
        return f'href="{u}{anchor}"'
    return re.sub(r'href="([A-Za-z]+)\.dc\.html(#[^"]*)?"',r,s)
MAPJS='''<script>
document.querySelectorAll('[data-map]').forEach(function(b){b.addEventListener('click',function(){var box=b.parentElement;box.innerHTML='<iframe title="Karte: P1 Performance Center, Georg-Stieß-Straße 2, Pforzheim-Eutingen" src="https://maps.google.com/maps?q=Georg-Stie%C3%9F-Stra%C3%9Fe%202%2C%2075181%20Pforzheim&z=15&output=embed" style="border:0;width:100%;height:100%;min-height:320px;border-radius:6px" loading="lazy" referrerpolicy="no-referrer-when-downgrade" allowfullscreen></iframe>';box.style.padding='0';});});
</script>'''
UTMJS='''<script>
(function(){var K=['utm_source','utm_medium','utm_campaign','utm_content','fbclid','gclid'];var q=new URLSearchParams(location.search),h={};
try{h=JSON.parse(sessionStorage.getItem('p1_herkunft')||'{}')}catch(e){}
K.forEach(function(k){if(q.get(k)&&!h[k])h[k]=q.get(k)});try{sessionStorage.setItem('p1_herkunft',JSON.stringify(h))}catch(e){}
document.querySelectorAll('form[action="/kontakt.php"],form[data-nl]').forEach(function(f){K.forEach(function(k){if(f.elements[k])f.elements[k].value=h[k]||''});if(f.elements.seite)f.elements.seite.value=location.href.split('#')[0].slice(0,290)});})();
</script>'''
def kursplan(body, script):
    plan=json.loads(re.search(r'var plan = (\{.*?\});',script,re.S).group(1))
    btns=re.search(r'<sc-for list="\{\{days\}\}".*?</sc-for>',body,re.S).group(0)
    act=re.search(r'<sc-if value="\{\{d.active\}\}"[^>]*>(<button.*?</button>)</sc-if>',btns,re.S).group(1)
    act_style=re.search(r'style="([^"]*)"',act).group(1)
    idle=re.search(r'<sc-if value="\{\{d.idle\}\}"[^>]*>(<button.*?</button>)</sc-if>',btns,re.S).group(1)
    idle_style=re.search(r'style="([^"]*)"',idle).group(1)
    days=['Mo','Di','Mi','Do','Fr','Sa','So']
    bh=''.join(f'<button type="button" data-day="{d}" aria-pressed="{"true" if d=="Mo" else "false"}" style="{act_style if d=="Mo" else idle_style}">{d}</button>' for d in days)
    body=body.replace(btns,bh)
    rows=re.search(r'<sc-for list="\{\{slots\}\}"[^>]*>(.*?)</sc-for>',body,re.S)
    tpl=rows.group(1).strip()
    panels=''
    for d in days:
        items=''.join(tpl.replace('{{s.time}}',x['time']).replace('{{s.name}}',x['name']).replace('{{s.group}}',x['group']) for x in plan[d])
        panels+=f'<div data-panel="{d}"{"" if d=="Mo" else " hidden"}>{items}</div>'
    body=body.replace(rows.group(0),panels)
    js=f'''<script>
(function(){{var A={json.dumps(act_style)},I={json.dumps(idle_style)};var bs=document.querySelectorAll('[data-day]');
bs.forEach(function(b){{b.addEventListener('click',function(){{var d=b.getAttribute('data-day');bs.forEach(function(x){{var on=x===b;x.setAttribute('aria-pressed',on);x.setAttribute('style',on?A:I);}});document.querySelectorAll('[data-panel]').forEach(function(p){{p.hidden=p.getAttribute('data-panel')!==d;}});}});}});
var t=['So','Mo','Di','Mi','Do','Fr','Sa'][new Date().getDay()];var c=document.querySelector('[data-day="'+t+'"]');if(c)c.click();}})();
</script>'''
    return body, js
NL_URL='https://crm.p1-pforzheim.de/api/public/p1/newsletter/formular'
def countdown(body):
    """sc-if/Platzhalter der Design-Seite -> statisches HTML + kleines Skript; Formular -> Anmeldung im CRM."""
    body,n1=re.subn(r'<sc-if value="\{\{running\}\}"[^>]*>(.*?)</sc-if>',r'<div data-cd="laeuft">\1</div>',body,flags=re.S)
    body,n2=re.subn(r'<sc-if value="\{\{live\}\}"[^>]*>(.*?)</sc-if>',r'<div data-cd="da" hidden>\1</div>',body,flags=re.S)
    assert n1==1 and n2==1
    for k in 'dhms':
        assert body.count('{{'+k+'}}')==1, k
        body=body.replace('{{'+k+'}}',f'<span data-u="{k}">00</span>')
    alt='<form id="liste" action="#" method="post"'
    assert body.count(alt)==1
    body=body.replace(alt,f'<form id="liste" data-nl action="{NL_URL}" method="post" accept-charset="utf-8"')
    versteckt=('<input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px;width:1px;height:1px">'
               '<input type="hidden" name="zurueck" value="https://p1-pforzheim.de">'
               '<input type="hidden" name="quelle" value="countdown-2027">'
               +''.join(f'<input type="hidden" name="{k}">' for k in ('utm_source','utm_medium','utm_campaign','utm_content','fbclid','gclid','seite')))
    alt='<label style="display:flex;flex-direction:column;gap:6px;font-size:14px;font-weight:600;color:#D4D4D4">Vorname'
    assert body.count(alt)==1
    body=body.replace(alt,versteckt+'\n'+alt)
    js='''<script>
(function(){var Z=Date.parse('2027-01-01T00:00:00+01:00');function zz(n){return n<10?'0'+n:''+n}
var a=document.querySelector('[data-cd="laeuft"]'),b=document.querySelector('[data-cd="da"]'),u={};
['d','h','m','s'].forEach(function(k){u[k]=document.querySelector('[data-u="'+k+'"]')});
// Ist der Countdown abgelaufen, fragt die Seite den Server, ob die Website schon offen ist (er schaltet zur selben Zeit um).
// Solange er noch auf den Countdown zurückleitet, wird nachgefragt; sobald die Startseite kommt, geht es dorthin.
var n=0;function spaeter(){n++;setTimeout(weiter,n<15?2000:n<75?5000:60000)}
function weiter(){if(!window.fetch)return;fetch('/',{method:'HEAD',redirect:'manual',cache:'no-store'}).then(function(r){if(r.ok){location.replace('/'+location.search)}else{spaeter()}},spaeter)}
function takt(){var r=Z-Date.now();if(r<=0){a.hidden=true;b.hidden=false;clearInterval(iv);weiter();return}
var s=Math.floor(r/1000);u.d.textContent=zz(Math.floor(s/86400));u.h.textContent=zz(Math.floor(s%86400/3600));u.m.textContent=zz(Math.floor(s%3600/60));u.s.textContent=zz(s%60)}
var iv=setInterval(takt,1000);takt();
var f=document.querySelector('form[data-nl]');if(f){var k=f.querySelector('button[type=submit]'),t=k.textContent;
if(/^https:\\/\\/([a-z0-9-]+\\.)*p1-pforzheim\\.de$/.test(location.origin))f.elements.zurueck.value=location.origin;
f.addEventListener('submit',function(){k.disabled=true;k.textContent='Wird gesendet …'});
window.addEventListener('pageshow',function(){k.disabled=false;k.textContent=t});}
})();
</script>'''
    return body, js
def hinweisseite(vorlage, sl, title, eyebrow, h1, text, knoepfe, skript=''):
    """Kleine Seite (Danke/Fehler) im Rahmen der Countdown-Seite: Kopf und Fuß bleiben, die Mitte wird ersetzt."""
    a=vorlage.index('</header>')+len('</header>'); b=vorlage.index('<footer')
    mitte=f'''
<section style="border-bottom:1px solid #222;background:radial-gradient(ellipse at 50% 0%,rgba(239,124,35,.16) 0%,rgba(20,20,20,0) 60%)">
<div style="max-width:880px;margin:0 auto;padding:120px 24px;text-align:center">
<p style="margin:0;color:#EF7C23;font-weight:700;font-size:13px;letter-spacing:.2em;text-transform:uppercase">{eyebrow}</p>
<h1 style="margin:10px 0 18px;font-family:Oswald,sans-serif;font-weight:600;font-size:clamp(40px,6vw,76px);line-height:1.05;letter-spacing:-.01em">{h1}</h1>
{text}
<div style="display:flex;flex-wrap:wrap;gap:12px;justify-content:center;margin-top:32px">{knoepfe}</div>
</div>
</section>
'''
    html=vorlage[:a]+mitte+vorlage[b:]
    html=re.sub(r'<script>.*?</script>','',html,flags=re.S)          # Countdown-/UTM-Skripte gehören nicht hierher
    html=html.replace('</body>',skript+'\n</body>') if skript else html
    html=re.sub(r'<title>.*?</title>',f'<title>{title}</title>',html,count=1)
    html=html.replace('https://p1-pforzheim.de/countdown/',f'https://p1-pforzheim.de/{sl}/')
    html=re.sub(r'<meta property="og:title" content="[^"]*">',f'<meta property="og:title" content="{title}">',html)
    html=html.replace('<a class="btn" href="#liste" style="background:#EF7C23;color:#0D0D0D;font-weight:700;font-size:17px;padding:14px 22px;border-radius:12px">Auf die Liste</a>','<a class="btn" href="/countdown/" style="background:#EF7C23;color:#0D0D0D;font-weight:700;font-size:17px;padding:14px 22px;border-radius:12px">Zum Countdown</a>')
    os.makedirs(f'{OUT}/{sl}',exist_ok=True); open(f'{OUT}/{sl}/index.html','w').write(html)
    print(sl, len(html))
def popup():
    """Pop-up „Startangebot 2027" der Startseite. Feld, Wiederöffnen-Knopf und CSS kommen aus Popup.dc.html (eine Quelle);
    hier kommen nur Formularziel, versteckte Felder und das Skript dazu. Gemerkt wird im Browser nichts."""
    s=open(f'{SRC}/Popup.dc.html').read()
    css=re.search(r'/\*pp\*/(.*?)/\*pp-ende\*/',s,re.S).group(1).strip()
    feld=re.search(r'<section class="pp".*?</section>',s,re.S).group(0)
    pille=re.search(r'<button class="pp-pille".*?</button>',s,re.S).group(0)
    feld,pille=[re.sub(r' onClick="\{\{\w+\}\}"','',x) for x in (feld,pille)]
    for alt,neu in (('data-schritt="{{schritt}}"','data-schritt="1"'),
                    (' role="dialog" aria-modal="true" aria-labelledby="pp-titel"',' tabindex="-1" autofocus'),
                    ('<form class="pp-form" aria-label="Probetraining anfragen"','<form class="pp-form" aria-label="Probetraining anfragen" method="post" action="/kontakt.php" accept-charset="utf-8"'),
                    ('<button class="btn pp-cta" type="button">','<button class="btn pp-cta" type="submit">'),
                    ('name="vorname" autocomplete="given-name"','name="vorname" autocomplete="given-name" required minlength="2" maxlength="60"'),
                    ('name="nachname" autocomplete="family-name"','name="nachname" autocomplete="family-name" required maxlength="60"'),
                    ('name="tel" autocomplete="tel"','name="tel" autocomplete="tel" required maxlength="40"'),
                    ('name="email" autocomplete="email"','name="email" autocomplete="email" required maxlength="120"')):
        assert feld.count(alt)==1, alt
        feld=feld.replace(alt,neu)
    versteckt=('<input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px;width:1px;height:1px">'
               '<input type="hidden" name="aktion" value="startangebot-2027">'
               +''.join(f'<input type="hidden" name="{k}">' for k in ('utm_source','utm_medium','utm_campaign','utm_content','fbclid','gclid','seite')))
    alt='<label>Vorname'
    assert feld.count(alt)==1
    feld=feld.replace(alt,versteckt+'\n'+alt)
    alt='<button class="pp-pille"'
    assert pille.count(alt)==1
    pille=pille.replace(alt,alt+' hidden')
    assert '{{' not in feld+pille and '<sc-' not in feld+pille and '/_blob/' not in feld+pille
    html=f'\n<dialog id="startangebot" class="pp-dlg" aria-labelledby="pp-titel">\n{fixlinks(feld)}\n</dialog>\n{pille}\n'
    js='''<script>
(function(){var d=document.getElementById('startangebot');if(!d||!d.showModal)return;
var p=d.querySelector('.pp'),pille=document.querySelector('.pp-pille'),f=d.querySelector('form'),k=f.querySelector('button[type=submit]'),kt=k.textContent,unten=null;
function schritt(n){p.setAttribute('data-schritt',n);p.scrollTop=0;if(n===2){var h=d.querySelector('.pp-h3');if(h)h.focus({preventScroll:true})}}
function auf(){if(d.open)return;schritt(1);d.showModal();pille.hidden=true}
d.addEventListener('close',function(){pille.hidden=false});
d.addEventListener('pointerdown',function(e){unten=e.target});
d.addEventListener('click',function(e){if(e.target===d){if(unten===d)d.close();return}
var a=e.target.closest('[data-pp]');if(!a)return;var w=a.getAttribute('data-pp');
if(w==='zu')d.close();else if(w==='weiter')schritt(2);else if(w==='zurueck')schritt(1)});
pille.addEventListener('click',auf);
f.addEventListener('submit',function(){k.disabled=true;k.textContent='Wird gesendet …'});
window.addEventListener('pageshow',function(){k.disabled=false;k.textContent=kt});
// Von selbst öffnet sich das Pop-up nur beim Einstieg auf die Startseite (auch direkt nach dem Countdown) –
// nicht beim Zurückgehen, Neuladen oder nach einem Klick von einer eigenen Unterseite. Dort bleibt der Knopf unten rechts.
var nav=(window.performance&&performance.getEntriesByType&&performance.getEntriesByType('navigation')[0])||{},eigen=false;
try{var r=document.referrer?new URL(document.referrer):null;eigen=!!r&&r.host===location.host&&!/^\\/(countdown|newsletter)(\\/|$)/.test(r.pathname)}catch(e){}
if((!nav.type||nav.type==='navigate')&&!eigen&&!location.hash){setTimeout(auf,900)}else{pille.hidden=false}
})();
</script>'''
    return css, html, js
for name,sl,title,desc in PAGES:
    s=open(f'{SRC}/{name}.dc.html').read()
    helmet=re.search(r'<helmet>(.*?)</helmet>',s,re.S).group(1)
    css=re.search(r'<style>(.*?)</style>',helmet,re.S).group(1)
    body=re.search(r'</helmet>(.*?)</x-dc>',s,re.S).group(1)
    script=re.search(r'data-dc-script[^>]*>(.*?)</script>',s,re.S).group(1)
    extra=''
    if name=='Countdown':
        body,extra=countdown(body)
    elif '<sc-' in body:
        body,extra=kursplan(body,script)
    assert '{{' not in body and '<sc-' not in body, name
    for i,u in blob2url.items(): body=body.replace(f'/_blob/{i}',u)
    assert '/_blob/' not in body, (name, re.findall(r'/_blob/\w+',body)[:3])
    body=fixlinks(body)
    # map button
    if 'Karte laden</button>' in body:
        body=body.replace('<button class="btn" type="button" style="cursor:pointer;background:transparent;border:1px solid #EF7C23','<button class="btn" type="button" data-map style="cursor:pointer;background:transparent;border:1px solid #EF7C23')
        extra+=MAPJS
    # form
    if '<form class="rv" aria-label="Kontaktformular"' in body:
        body=body.replace('<form class="rv" aria-label="Kontaktformular"','<form class="rv" aria-label="Kontaktformular" method="post" action="/kontakt.php"')
        body=body.replace('<button class="btn" type="button" style="cursor:pointer;border:0;background:#EF7C23','<button class="btn" type="submit" style="cursor:pointer;border:0;background:#EF7C23')
        for fld in ['name="vorname" autocomplete="given-name"','name="nachname" autocomplete="family-name"','name="tel" autocomplete="tel"','name="email" autocomplete="email"']:
            body=body.replace(fld, fld+' required')
        body=body.replace('<input type="checkbox" name="datenschutz"','<input type="hidden" name="utm_source"><input type="hidden" name="utm_medium"><input type="hidden" name="utm_campaign"><input type="hidden" name="utm_content"><input type="hidden" name="fbclid"><input type="hidden" name="gclid"><input type="hidden" name="seite">\n<input type="checkbox" name="datenschutz"',1)
        body=body.replace('<label style="flex:1 1 220px;display:block;font-size:14px;font-weight:600;color:#D4D4D4">Vorname','<input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px;width:1px;height:1px">\n<label style="flex:1 1 220px;display:block;font-size:14px;font-weight:600;color:#D4D4D4">Name',1)
    if name=='Main':
        pcss,phtml,pjs=popup()
        css+='\n'+pcss; body+=phtml; extra+=pjs
    extra+=UTMJS
    canon='https://p1-pforzheim.de/'+(sl+'/' if sl else '')
    html=f'''<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="website">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="https://p1-pforzheim.de/assets/img/studio-ring.jpg">
<meta name="theme-color" content="#141414">
<link rel="icon" type="image/png" href="/assets/img/favicon.png">
<link rel="preload" href="/assets/fonts/oswald-latin-600-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/fonts.css">
<style>{css}
@media (prefers-reduced-motion: reduce){{*,*::before,*::after{{animation:none!important;transition:none!important}}}}
</style>
</head>
<body>{body}{extra}
</body>
</html>
'''
    if sl in ('impressum','datenschutz','countdown'): html=html.replace('<meta name="viewport"','<meta name="robots" content="noindex,follow">\n<meta name="viewport"')
    d=OUT if not sl else f'{OUT}/{sl}'; os.makedirs(d,exist_ok=True)
    open(f'{d}/index.html','w').write(html)
    print(name, len(html))
    if name=='Countdown':
        B='background:#EF7C23;color:#0D0D0D;font-weight:700;font-size:17px;padding:16px 24px;border-radius:12px'
        R='border:1px solid #FFFFFF;color:#FFFFFF;font-weight:700;font-size:17px;padding:15px 24px;border-radius:12px'
        hinweisseite(html,'newsletter/danke','Fast geschafft | P1 Performance Center','Nur noch ein Klick','Fast geschafft!',
            '<p style="margin:0 auto 14px;max-width:560px;color:#D4D4D4;font-size:19px">Wir haben dir gerade eine E-Mail geschickt. Bitte klick auf den Link darin – erst dann stehst du auf der Liste.</p>'
            '<p style="margin:0 auto;max-width:560px;color:#A3A3A3;font-size:16px">Nichts angekommen? Schau bitte auch im Spam-Ordner nach. Die E-Mail kommt vom P1 Performance Center.</p>',
            f'<a class="btn" href="/countdown/" style="{B}">Zurück zum Countdown</a>')
        hinweisseite(html,'newsletter/fehler','Anmeldung nicht möglich | P1 Performance Center','Das hat nicht geklappt','Bitte versuch es noch einmal',
            '<p id="grund" style="margin:0 auto;max-width:560px;color:#D4D4D4;font-size:19px">Deine Anmeldung konnte gerade nicht gespeichert werden. Bitte versuch es in ein paar Minuten noch einmal.</p>',
            f'<a class="btn" href="/countdown/#liste" style="{B}">Zurück zur Anmeldung</a><a class="btn" href="mailto:info@p1-pforzheim.de" style="{R}">E-Mail schreiben</a>',
            """<script>
(function(){var T={email:'Diese E-Mail-Adresse sieht nicht richtig aus. Bitte prüfe sie und versuch es noch einmal.',
einwilligung:'Bitte setz den Haken bei der Einwilligung – ohne sie dürfen wir dir keine E-Mails schicken.',
name:'Bitte gib deinen Vornamen an.',
limit:'Gerade kommen sehr viele Anmeldungen. Bitte versuch es in ein paar Minuten noch einmal.'};
var g=new URLSearchParams(location.search).get('grund');if(T[g])document.getElementById('grund').textContent=T[g];})();
</script>""")

# Foto-Platzhalter der Coaches auf der Live-Seite durch Monogramm ersetzen
import re as _re, os as _os
_f=_os.path.join(OUT if 'OUT' in globals() else 'p1-website','team','index.html')
if _os.path.exists(_f):
    _s=open(_f).read()
    _s=_re.sub(r'<div data-picture-slot[^>]*>(\s*)Foto ([^<]+)</div>',lambda m:f'<div aria-hidden="true" style="width:100%;height:220px;background:radial-gradient(ellipse at 50% 0%,rgba(239,124,35,.18),#1A1A1A 70%);display:flex;align-items:center;justify-content:center;font-family:Oswald,sans-serif;font-weight:700;font-size:96px;letter-spacing:.02em;color:transparent;-webkit-text-stroke:1.5px #EF7C23">{'?' if m.group(2).strip().lower()=='folgt' else m.group(2)[0].upper()}</div>',_s)
    open(_f,'w').write(_s)
