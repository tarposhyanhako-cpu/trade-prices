"""The finished picture of one event: artwork and title in one wide image, 2000 x 512, for the top of the event page, and the same as a
card, 1200 x 630, for phones, the small place further down, link previews and posts.
Usage: event_picture.py labour -> assets/art/evp-labour-3000/1600.webp, evp-labour-card-1200.webp, assets/share/event-labour.jpg, out/evp-labour(-card).png.
Every event gets its own drawing function. Icons: Lucide (ISC licence). Needs Playwright; CHROME: path of a browser, if it has none."""
import base64,csv,io,math,os,sys
import numpy as np
from PIL import Image
from scipy.spatial import Delaunay
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__)); O=HERE+'/out/'; A=HERE+'/../assets/'
W,H=2000,512; V_=(0x8A,0x2B,0xE2); V,VL,ICE,IND='#8A2BE2','#C79BF5','#F4F6FC','#4A3BE0'
ICON={
 'cpu':'<path d="M12 20v2M12 2v2M17 20v2M17 2v2M2 12h2M2 17h2M2 7h2M20 12h2M20 17h2M20 7h2M7 20v2M7 2v2"/><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="8" y="8" width="8" height="8" rx="1"/>',
 'factory':'<path d="M12 16h.01M16 16h.01M8 16h.01M3 19a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V8.5a.5.5 0 0 0-.769-.422l-4.462 2.844A.5.5 0 0 1 15 10.5v-2a.5.5 0 0 0-.769-.422L9.77 10.922A.5.5 0 0 1 9 10.5V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2z"/>',
 'building':'<path d="M10 12h4M10 8h4M14 21v-3a2 2 0 0 0-4 0v3M6 10H4a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-2M6 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16"/>',
 'wheat':'<path d="M2 22 16 8M3.47 12.53 5 11l1.53 1.53a3.5 3.5 0 0 1 0 4.94L5 19l-1.53-1.53a3.5 3.5 0 0 1 0-4.94M7.47 8.53 9 7l1.53 1.53a3.5 3.5 0 0 1 0 4.94L9 15l-1.53-1.53a3.5 3.5 0 0 1 0-4.94M11.47 4.53 13 3l1.53 1.53a3.5 3.5 0 0 1 0 4.94L13 11l-1.53-1.53a3.5 3.5 0 0 1 0-4.94M20 2h2v2a4 4 0 0 1-4 4h-2V6a4 4 0 0 1 4-4M11.47 17.47 13 19l-1.53 1.53a3.5 3.5 0 0 1-4.94 0L5 19l1.53-1.53a3.5 3.5 0 0 1 4.94 0M15.47 13.47 17 15l-1.53 1.53a3.5 3.5 0 0 1-4.94 0L9 15l1.53-1.53a3.5 3.5 0 0 1 4.94 0M19.47 9.47 21 11l-1.53 1.53a3.5 3.5 0 0 1-4.94 0L13 11l1.53-1.53a3.5 3.5 0 0 1 4.94 0"/>',
 'truck':'<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2M15 18H9M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>'}
def icon(n,x,y,s,w=1.5,col=ICE): return f'<g transform="translate({x-s/2:.1f} {y-s/2:.1f}) scale({s/24:.4f})" fill="none" stroke="{col}" stroke-width="{w*24/s:.3f}" stroke-linecap="round" stroke-linejoin="round">{ICON[n]}</g>'
def line(pts,col,w,op=1,close=False,dash=''): return f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x,y in pts)}{"Z" if close else ""}" fill="none" stroke="{col}" stroke-width="{w}" stroke-opacity="{op}" stroke-linejoin="round"{dash and f" stroke-dasharray={chr(34)}{dash}{chr(34)}"}/>'
def uri(im,f='PNG'): b=io.BytesIO(); im.save(b,f); return f'data:image/{f.lower()};base64,'+base64.b64encode(b.getvalue()).decode()
def font(n): return 'data:font/woff2;base64,'+base64.b64encode(open(A+'fonts/'+n,'rb').read()).decode()
def pol(cx,cy,r,a): t=math.radians(a-90); return cx+r*math.cos(t),cy+r*math.sin(t)          # a: degrees clockwise from twelve
def sector(cx,cy,r,a0,a1): (x0,y0),(x1,y1)=pol(cx,cy,r,a0),pol(cx,cy,r,a1); return f'M{cx} {cy}L{x0:.1f} {y0:.1f}A{r} {r} 0 {int(a1-a0>180)} 1 {x1:.1f} {y1:.1f}Z'
def corners(W=W,H=H,seed=4,s=17,gap=5):
    """Small triangles, loose in the corners."""
    r=np.random.default_rng(seed); o=[]; st=s+gap; h=st*.9
    for j in range(int(H/h)+1):
        for i in range(int(W/st*2)+1):
            x,y=i*st/2,j*h; up=(i+j)%2==0; dx,dy=min(x,W-x),min(y,H-y); p=max(0,1-math.hypot(dx/(210 if x<W/2 else 330),dy/190))**1.1
            if x<W/2: p=max(0,1-math.hypot(dx/(120 if W>1300 else 62),dy/(230 if W>1300 else 170)))**1.1
            if r.random()>p*1.05: continue
            T=[(x,y+s*.87),(x+s,y+s*.87),(x+s/2,y)] if up else [(x,y),(x+s,y),(x+s/2,y+s*.87)]; c=[V,IND,VL][r.choice(3,p=[.45,.4,.15])]
            o.append(f'<path d="M{"L".join(f"{a:.1f} {b:.1f}" for a,b in T)}Z" fill="{c}" stroke="{c}" stroke-width="2" stroke-linejoin="round" opacity="{.25+.5*r.random():.2f}"/>')
    return ''.join(o)
def gear(cx,cy,r,n,t): 
    P=[]
    for i in range(n):
        for da,k in ((-.30,0),(-.19,1),(.19,1),(.30,0)): P.append(pol(cx,cy,r+(t if k else 0),(i+da)*360/n))
    return P
def series(v):
    d={int(r['year']):float(r['value']) for r in csv.DictReader(open(HERE+'/../../data/productivity/productivity.csv')) if r['iso3']=='ARM' and r['variable']==v and r['value'] not in('','NA')}
    return [d[y] for y in sorted(d) if y>=2008]

def labour():
    """A clock at four (April, the fourth month): output per HOUR. Its three parts: Armenia (the faceted Ararat of the home page),
    the drivers (a turbine), the economy as a network. Across it runs Armenia's own output per hour worked, 2008-2024."""
    cx,cy,R=468,256,196; rng=np.random.default_rng(8); d=[];o=[]
    d.append(f'<clipPath id="a"><path d="{sector(cx,cy,R,240,360)}"/></clipPath><clipPath id="b"><path d="{sector(cx,cy,R,0,120)}"/></clipPath><clipPath id="c"><path d="{sector(cx,cy,R,120,240)}"/></clipPath>')
    # rays behind the clock, as the minutes of several turns
    for a in np.arange(0,360,3):
        for q in range(7):
            r0=R+44+q*13; 
            if rng.random()<.92-q*.11: (x0,y0),(x1,y1)=pol(cx,cy,r0,a),pol(cx,cy,r0+5,a); o.append(f'<path d="M{x0:.1f} {y0:.1f}L{x1:.1f} {y1:.1f}" stroke="{VL if q<2 else V}" stroke-width="1.5" opacity="{.75-q*.09:.2f}"/>')
    # two gears in outline, half hidden
    for g in ((cx+186,cy+128,58,14,11),(cx-196,cy-118,40,11,9)):
        o.append(f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x,y in gear(*g))}Z" fill="#190C40" stroke="{VL}" stroke-width="1.8" stroke-linejoin="round"/><circle cx="{g[0]}" cy="{g[1]}" r="{g[2]*.62:.0f}" fill="none" stroke="{VL}" stroke-width="1.4"/>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{R+14}" fill="#140A35"/>')
    # 1 Armenia
    m=np.asarray(Image.open(A+'art/ararat-3200.webp').convert('RGB').crop((2200,200,3200,1180))).astype(float); rock=np.maximum.accumulate(m.max(-1)>48,axis=0)
    l=np.clip(((m@[.25,.6,.15])/255-.07)*1.2,0,1)**.8; st=[(0,(0x20,0x10,0x58)),(.25,(0x45,0x22,0xA8)),(.5,V_),(.75,(0xC7,0x9B,0xF5)),(1,(0xF4,0xF6,0xFC))]
    m=Image.fromarray(np.concatenate([np.stack([np.interp(l,[q[0] for q in st],[q[1][c] for q in st]) for c in range(3)],-1),rock[...,None]*255.],-1).astype('uint8'),'RGBA').resize((750,735),Image.LANCZOS)
    d.append(f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2B1590"/><stop offset=".6" stop-color="#6A3BE8"/><stop offset="1" stop-color="{VL}"/></linearGradient>')
    o.append(f'<g clip-path="url(#a)"><rect x="{cx-R}" y="{cy-R}" width="{R}" height="250" fill="url(#sky)"/>'+''.join(f'<circle cx="{cx-62}" cy="{cy-96}" r="{r_}" fill="none" stroke="{ICE}" stroke-width="1.2" opacity="{.75-r_/230:.2f}"/>' for r_ in range(34,150,16))+f'<image href="{uri(m)}" x="{cx-211}" y="{cy-128}" width="250" height="245"/></g>')
    # 2 the drivers: curved blades, each folded from deep violet to ice
    o.append(f'<g clip-path="url(#b)"><rect x="{cx}" y="{cy-R}" width="{R}" height="{2*R}" fill="#2A1480"/>')
    n=5; tw=46
    for i in range(-3,n+1):
        a=i*24; e=lambda s,t: pol(cx,cy,R*1.02*t,s+tw*t)
        P=[e(a,t) for t in np.linspace(0,1,20)]+[pol(cx,cy,R*1.02,a+tw+q) for q in np.linspace(0,24,8)]+[e(a+24,t) for t in np.linspace(1,0,20)]
        (x0,y0),(x1,y1)=pol(cx,cy,R*.72,a+tw*.72),pol(cx,cy,R*.72,a+24+tw*.72)
        d.append(f'<linearGradient id="g{i+3}" gradientUnits="userSpaceOnUse" x1="{x0:.0f}" y1="{y0:.0f}" x2="{x1:.0f}" y2="{y1:.0f}"><stop offset="0" stop-color="#22107A"/><stop offset=".45" stop-color="{V}"/><stop offset=".85" stop-color="{VL}"/><stop offset="1" stop-color="#E9DDFC"/></linearGradient>')
        o.append(f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x,y in P)}Z" fill="url(#g{i+3})"/>')
    al=Image.fromarray((np.clip(rng.normal(0,1,(560,560)),0,2.2)*22).astype('uint8')); gr=Image.new('RGBA',(560,560),(18,8,60,0)); gr.putalpha(al); o.append(f'<image href="{uri(gr)}" x="{cx}" y="{cy-R}" width="280" height="280"/></g>')
    # 3 the network
    o.append(f'<g clip-path="url(#c)"><rect x="{cx-R}" y="{cy}" width="{2*R}" height="{R}" fill="#170B45"/>')
    a=rng.uniform(112,248,150); r=R*np.sqrt(rng.uniform(.0,1,150)); P=np.array([pol(cx,cy,q,b) for q,b in zip(r,a)]+[pol(cx,cy,R,b) for b in range(112,250,6)]+[(cx,cy)])
    E=set(); [E.update({tuple(sorted((f[i],f[(i+1)%3]))) for i in range(3)}) for f in Delaunay(P).simplices]
    for i,j in E: o.append(f'<path d="M{P[i][0]:.1f} {P[i][1]:.1f}L{P[j][0]:.1f} {P[j][1]:.1f}" stroke="{VL if rng.random()<.4 else "#7A6BFF"}" stroke-width=".9" opacity="{rng.uniform(.35,.95):.2f}"/>')
    for x,y in P[:60]: o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.9" fill="{ICE}"/>')
    o.append('</g>')
    # dots of data that leave the clock at the lower left
    for i in range(17):
        for j in range(12):
            x,y=cx-214+i*11,cy+84+j*11; q=math.hypot(x-cx,y-cy); s=5.2*(1-i/19)*(1-abs(j-5)/11)
            if s>1 and q>R*.60: o.append(f'<rect x="{x-s/2:.1f}" y="{y-s/2:.1f}" width="{s:.1f}" height="{s:.1f}" fill="{"#B45CFF" if (i+j)%3 else ICE}"/>')
    # the rim: sixty minutes
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{R+14}" fill="none" stroke="{ICE}" stroke-width="2"/>')
    for k in range(60):
        b=k%5==0; (x0,y0),(x1,y1)=pol(cx,cy,R+14,k*6),pol(cx,cy,R+(34 if b else 24),k*6); o.append(f'<path d="M{x0:.1f} {y0:.1f}L{x1:.1f} {y1:.1f}" stroke="{ICE if b else VL}" stroke-width="{4 if b else 1.6}"/>')
    # triangles that break out of the shape
    for x,y,s,c,u in ((cx-52,cy-R-8,40,V,1),(cx-22,cy-R-8,40,VL,0),(cx+R-34,cy+34,46,V,0),(cx+R-11,cy+34,46,ICE,1),(cx+R+18,cy+34,26,V,0),(cx-R-14,cy+30,34,V,1),(cx-R+3,cy+30,34,ICE,0)):
        T=[(x,y+s*.87),(x+s,y+s*.87),(x+s/2,y)] if u else [(x,y),(x+s,y),(x+s/2,y+s*.87)]; o.append(f'<path d="M{"L".join(f"{p:.1f} {q:.1f}" for p,q in T)}Z" fill="{c}"/>')
    # output per hour worked, and behind it capital per hour and the efficiency of both (TFP), each from its lowest to its highest value
    def curve(v,x0,x1,y0,y1): s=np.array(series(v)); s=(s-s.min())/(s.max()-s.min()); return [(x0+(x1-x0)*i/(len(s)-1),y0+(y1-y0)*q) for i,q in enumerate(s)]
    o.append(line(curve('hours_per_worker',cx-330,cx+300,cy+96,cy+22),VL,1.8,.9)); o.append(line(curve('tfp_index_2010_100',cx-330,cx+300,cy+70,cy-52),'#9C8CFF',1.8,1))
    t=curve('gdp_per_hour_ppp',cx-330,cx+300,cy+84,cy-112); o.append(line(t,'#1A0B45',9,.55)+line(t,'#fff',4))
    for i in range(0,17,2): x,y=t[i]; o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{9 if i==16 else 6.5}" fill="#fff" stroke="#1A0B45" stroke-width="2"/>')
    # the hands
    for a,L,w in ((0,R*.84,15),(120,R*.62,20)):
        P=[(cx,cy),pol(cx,cy,L*.72,a+w*.42),pol(cx,cy,L,a),pol(cx,cy,L*.72,a-w*.42)]; o.append(f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x,y in P)}Z" fill="#fff" stroke="#1A0B45" stroke-width="4" stroke-linejoin="round"/>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="14" fill="{V}" stroke="#fff" stroke-width="4"/>')
    for n,x,y,s in (('factory',158,118,56),('wheat',176,420,52),('cpu',cx+282,86,58),('truck',cx+306,300,54),('building',cx+92,cy+0,0)):
        if s: o.append(icon(n,x,y,s,2,'#DCCBFA'))
    text=('<p class="k"><b>Productica</b> Seminar</p><h1><b>LABOUR <br class=w>PRODUCTIVITY</b><br>in <b>ARMENIA</b></h1><p class="s">Recent Trends and <br class=w>Shifting <b>Drivers of Growth</b></p><p class="d">5 April 2027, online</p>')
    return ''.join(d),''.join(o),text,(cx,cy)
ART={'labour':labour}
CSS="""*{margin:0;box-sizing:border-box}body{overflow:hidden;position:relative;font-family:I;color:#fff;background:#110A22}svg{position:absolute;inset:0}b{font-weight:760}
.t{position:absolute;left:846px;top:0;height:100%;display:flex;flex-direction:column;justify-content:center;white-space:nowrap}
.k{font-size:36px;font-weight:330;letter-spacing:.035em}h1{font-size:77px;line-height:1.1;font-weight:300;letter-spacing:-.018em;margin:20px 0 14px}.s{font-size:41px;font-weight:330;letter-spacing:-.01em}.d{font-size:32px;font-weight:400;margin-top:24px}
.w,.card .n{display:none}.card .w{display:inline}
.card .t{left:622px}.card .k{font-size:32px}.card h1{font-size:64px;margin:22px 0 18px}.card .s{font-size:35px;line-height:1.25}.card .d{font-size:29px;margin-top:26px}"""
def page(n,card=False):
    d,o,t,(cx,cy)=ART[n](); w,h=(1200,630) if card else (W,H); k=.86 if card else 1; X,Y=(300,315) if card else (cx,cy)
    return f'''<!doctype html><meta charset="utf-8"><style>@font-face{{font-family:I;src:url({font('inter-latin-wght-normal.woff2')});font-weight:100 900}}{CSS}body{{width:{w}px;height:{h}px}}</style>
<body class="{'card' if card else ''}"><svg viewBox="0 0 {w} {h}" width="{w}" height="{h}"><defs><radialGradient id="bg" gradientUnits="userSpaceOnUse" cx="{X}" cy="{Y}" r="{950 if card else 1150}"><stop offset="0" stop-color="#3B1A8C"/><stop offset=".3" stop-color="#241058"/><stop offset=".62" stop-color="#170B36"/><stop offset="1" stop-color="#110A22"/></radialGradient>{d}</defs><rect width="{w}" height="{h}" fill="url(#bg)"/>{corners(w,h)}<g transform="translate({X-cx*k} {Y-cy*k}) scale({k})">{o}</g></svg><div class="t">{t}</div>'''
if __name__=='__main__':
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('CHROME'),args=['--no-sandbox'])
        def shot(n,card):
            g=b.new_page(viewport={'width':1200 if card else W,'height':630 if card else H},device_scale_factor=2); g.set_content(page(n,card)); g.evaluate('document.fonts.ready'); g.wait_for_timeout(400)
            im=Image.open(io.BytesIO(g.screenshot())).convert('RGB'); im.save(f'{O}evp-{n}{"-card" if card else ""}.png'); g.close(); return im
        for n in sys.argv[1:] or ART:
            im=shot(n,False); F=[f'art/evp-{n}-3000.webp',f'art/evp-{n}-1600.webp',f'art/evp-{n}-card-1200.webp',f'share/event-{n}.jpg']
            for w,f in zip((3000,1600),F): im.resize((w,round(w*H/W)),Image.LANCZOS).save(A+f,'WEBP',quality=90,method=6)
            c=shot(n,True).resize((1200,630),Image.LANCZOS); c.save(A+F[2],'WEBP',quality=92,method=6); c.save(A+F[3],quality=88,optimize=True,progressive=True)
            print([(f,os.path.getsize(A+f)//1024) for f in F])
        b.close()
