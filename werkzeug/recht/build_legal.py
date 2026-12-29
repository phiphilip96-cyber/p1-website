import re,sys
O='#EF7C23'
T=open('Team.dc.html').read().split('\n')
_h=next(i for i,l in enumerate(T) if l.startswith('</header>'));_t=next(i for i,l in enumerate(T) if l.startswith('<section aria-label="Instagram und Partner"'))
head='\n'.join(T[:_h+1]).replace('<a href="Team.dc.html" style="color:#EF7C23">Team</a>','<a href="Team.dc.html" style="color:#FFFFFF">Team</a>')
tail='\n'.join(T[_t:])
def conv(path):
    out=[];inlist=False;title=''
    for line in open(path).read().strip().split('\n'):
        if line.startswith('- '):
            if not inlist: out.append('<ul style="margin:0 0 16px;padding-left:22px;color:#BDBDBD;display:flex;flex-direction:column;gap:8px">'); inlist=True
            out.append(f'<li>{line[2:]}</li>'); continue
        if inlist: out.append('</ul>'); inlist=False
        if line.startswith('### '): out.append(f'<h3 style="margin:32px 0 10px;font-family:Oswald,sans-serif;font-weight:600;font-size:22px;letter-spacing:-.01em;color:#FFFFFF">{line[4:]}</h3>')
        elif line.startswith('## '): out.append(f'<h2 style="margin:48px 0 12px;padding-top:24px;border-top:1px solid #262626;font-family:Oswald,sans-serif;font-weight:600;font-size:30px;letter-spacing:-.02em;color:#FFFFFF">{line[3:]}</h2>')
        elif line.startswith('# '): title=line[2:]
        else: out.append(f'<p style="margin:0 0 16px;color:#BDBDBD">{line}</p>')
    if inlist: out.append('</ul>')
    return title,'\n'.join(out).replace('<a href=','<a style="color:#EF7C23" href=')
for name,src,h in [('Impressum','/home/claude/legal/impressum.txt',2600),('Datenschutz','/home/claude/legal/datenschutz.txt',7950)]:
    title,body=conv(src)
    sec=f'''<section style="border-bottom:1px solid #222;background:radial-gradient(ellipse at 50% 0%,rgba(239,124,35,.12) 0%,rgba(20,20,20,0) 60%)">
<div style="max-width:880px;margin:0 auto;padding:110px 24px 48px">
<p style="margin:0;color:{O};font-weight:700;font-size:13px;letter-spacing:.2em;text-transform:uppercase">Rechtliches</p>
<h1 style="margin:10px 0 0;font-family:Oswald,sans-serif;font-weight:600;font-size:clamp(44px,6vw,80px);line-height:1.05;letter-spacing:-.02em">{title}</h1>
</div>
</section>
<section><div style="max-width:880px;margin:0 auto;padding:40px 24px 120px;font-size:17px;line-height:1.7;overflow-wrap:anywhere">
{body}
</div></section>'''
    page=(head.replace('<title>P1 – Team</title>',f'<title>P1 – {title}</title>')+'\n'+sec+'\n'+tail)
    page,n=re.subn(r'("\$preview":\{"width":1440,"height":)\d+',lambda m:m.group(1)+str(h),page)
    assert n==1, n
    open(f'{name}.dc.html','w').write(page)
print('ok')
