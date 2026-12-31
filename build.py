import json,re,html,time,urllib.request,os
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import datetime

G="https://www.theglobeandmail.com/arc/outboundfeeds/rss/category/"
# (interest, source, feed address, max age in hours, keyword or "")
FEEDS=[
("World news","Globe and Mail",G+"world/",48,""),
("World news","CBC","https://www.cbc.ca/webfeed/rss/rss-world",48,""),
("Canada business","Globe and Mail",G+"business/",48,""),
("Defence","Defense News","https://www.defensenews.com/arc/outboundfeeds/rss/",48,""),
("Defence","The War Zone","https://www.twz.com/feed",48,""),
("Hunting and archery","Outdoor Life","https://www.outdoorlife.com/feed/",17520,""),
("UFOs","The Debrief","https://thedebrief.org/feed/",17520,"UAP|UFO"),
("Questrade security","BleepingComputer","https://www.bleepingcomputer.com/feed/",17520,"Questrade"),
]

def parse(xml,topic,src,hours,key):
    out=[]
    for it in ET.fromstring(xml).iter():
        if it.tag.split('}')[-1] not in('item','entry'):continue
        f={};img=''
        for c in it:
            n=c.tag.split('}')[-1]
            if n=='link':f.setdefault('link',c.get('href') or (c.text or '').strip())
            elif n in('content','thumbnail','enclosure') and c.get('url'):img=img or c.get('url')
            else:f[n]=(c.text or '').strip()
        d=f.get('pubDate') or f.get('published') or f.get('updated')
        try:
            try:ts=parsedate_to_datetime(d).timestamp()
            except Exception:ts=datetime.fromisoformat(d.replace('Z','+00:00')).timestamp()
        except Exception:continue
        title,link=html.unescape(f.get('title','')),f.get('link','')
        if not title or not link.startswith('https://') or time.time()-ts>hours*3600:continue
        if key and not re.search(key,title+f.get('description',''),re.I):continue
        out.append(dict(t=topic,s=src,title=title,u=link,img=img if img.startswith('https://') else '',ts=ts))
    return sorted(out,key=lambda p:-p['ts'])[:15]

posts,failed,seen=[],[],set()
for topic,src,url,hours,key in FEEDS:
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'personal-feed-reader/0.1'})
        for p in parse(urllib.request.urlopen(req,timeout=30).read(),topic,src,hours,key):
            if p['u'] not in seen:seen.add(p['u']);posts.append(p)
    except Exception as e:
        print(src,url,e);failed.append(src+' ('+topic+')')

PAGE='''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="apple-mobile-web-app-capable" content="yes"><title>My Feed</title>
<style>:root{color-scheme:dark}body{margin:0 auto;max-width:620px;padding:12px 14px;background:#10161c;color:#e4eaef;font:16px/1.4 system-ui}
a{display:flex;gap:12px;padding:11px 0;border-bottom:1px solid #2b3844;color:inherit;text-decoration:none}
a div{flex:1}small{color:#9aabb9}img{width:72px;height:72px;object-fit:cover;border-radius:8px}
button,select{font:inherit;background:#19222b;color:#e4eaef;border:1px solid #2b3844;border-radius:16px;padding:4px 12px;margin:3px}</style>
<button id="s"></button><details><summary>Adjust mix</summary><div id="m"></div></details><div id="f"></div>
<p><small id="n"></small></p><script>
const P=__POSTS__,F=__FAILED__;let c={};try{c=JSON.parse(localStorage.getItem('cfg'))||{}}catch(e){}
const el=(t,x)=>{const e=document.createElement(t);if(x)e.textContent=x;return e};
const $=i=>document.getElementById(i),lv=t=>c[t]??2,save=()=>{try{localStorage.setItem('cfg',JSON.stringify(c))}catch(e){}draw()};
const T=[...new Set(P.map(p=>p.t))];
T.forEach(t=>{const l=el('label',t+' '),s=el('select');['Off','Less','Normal','More'].forEach((n,i)=>s.add(new Option(n,i)));s.value=lv(t);s.onchange=()=>{c[t]=+s.value;save()};l.append(s,el('br'));$('m').append(l)});
$('s').onclick=()=>{c.newest=!c.newest;save()};
function draw(){$('s').textContent=c.newest?'Sort: Newest':'Sort: Mix';$('f').textContent='';
let list=[];T.forEach((t,i)=>{const w=[0,.4,1,2][lv(t)];if(w)P.filter(p=>p.t===t).sort((a,b)=>b.ts-a.ts).forEach((p,n)=>list.push({...p,r:(n+1)/w+i/100}))});
list.sort((a,b)=>c.newest?b.ts-a.ts:a.r-b.r);
list.forEach(p=>{const a=el('a'),d=el('div');a.href=p.u;const h=Math.max(1,Math.round((Date.now()/1000-p.ts)/3600));
d.append(el('small',p.s+' · '+(h<48?h+'h':Math.round(h/24)+'d')),el('br'),document.createTextNode(p.title));a.append(d);
if(p.img){const i=el('img');i.src=p.img;i.loading='lazy';i.alt='';a.append(i)}$('f').append(a)})}
$('n').textContent='Updated __NOW__ UTC.'+(F.length?' Could not load: '+F.join(', '):'');draw();
</script></html>'''
j=lambda x:json.dumps(x).replace('<','\\u003c')
os.makedirs('site',exist_ok=True)
open('site/index.html','w').write(PAGE.replace('__NOW__',time.strftime('%b %d %H:%M',time.gmtime())).replace('__FAILED__',j(failed)).replace('__POSTS__',j(posts)))
print(len(posts),'posts')
