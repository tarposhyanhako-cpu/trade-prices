"""The finished picture of one event: artwork and title in one wide image, 2000 x 512, for the top of the event page, and the same as a
card, 1200 x 630, for phones, link previews and posts.
Usage: event_picture.py labour -> assets/art/evp-labour-3000/1600.webp, evp-labour-card-1200.webp, assets/share/event-labour.jpg, out/evp-labour(-card).png.
Every event gets its own drawing function. Icons: Lucide (ISC licence). Needs Playwright; CHROME: path of a browser, if it has none."""
import base64,csv,io,json,math,os,sys
import numpy as np
from PIL import Image
from scipy.spatial import Delaunay
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__)); O=HERE+'/out/'; A=HERE+'/../assets/'
W,H=2000,512; V_=(0x8A,0x2B,0xE2); V,VL,ICE,IND='#8A2BE2','#C79BF5','#F4F6FC','#4A3BE0'
ICON={
 'landmark':'<path d="M10 18v-7M11.119 2.205a2 2 0 0 1 1.762 0l7.84 3.846A.5.5 0 0 1 20.5 7h-17a.5.5 0 0 1-.22-.949zM14 18v-7M18 18v-7M3 22h18M6 18v-7"/>',
 'ship':'<path d="M12 2v2M12 9.189V13M19 12V6a2 2 0 0 0-2-2H7a2 2 0 0 0-2 2v6M19.38 19A11.6 11.6 0 0 0 21 13l-8.188-3.639a2 2 0 0 0-1.624 0L3 13.001a11.6 11.6 0 0 0 2.81 7.76M2 20c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1s1.2 1 2.5 1c2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/>',
 'cap':'<path d="M21.42 10.922a1 1 0 0 0-.019-1.838L12.83 5.18a2 2 0 0 0-1.66 0L2.6 9.08a1 1 0 0 0 0 1.832l8.57 3.908a2 2 0 0 0 1.66 0zM22 10v6M6 12.5V16a6 3 0 0 0 12 0v-3.5"/>',
 'gem':'<path d="M10.5 3 8 9l4 13 4-13-2.5-6M17 3a2 2 0 0 1 1.6.8l3 4a2 2 0 0 1 .013 2.382l-7.99 10.986a2 2 0 0 1-3.247 0l-7.99-10.986A2 2 0 0 1 2.4 7.8l2.998-3.997A2 2 0 0 1 7 3zM2 9h20"/>',
 'shirt':'<path d="M20.38 3.46 16 2a4 4 0 0 1-8 0L3.62 3.46a2 2 0 0 0-1.34 2.23l.58 3.47a1 1 0 0 0 .99.84H6v10c0 1.1.9 2 2 2h8a2 2 0 0 0 2-2V10h2.15a1 1 0 0 0 .99-.84l.58-3.47a2 2 0 0 0-1.34-2.23"/>',
 'grape':'<path d="M22 5V2l-5.89 5.89"/><circle cx="16.6" cy="15.89" r="3"/><circle cx="8.11" cy="7.4" r="3"/><circle cx="12.35" cy="11.65" r="3"/><circle cx="13.91" cy="5.85" r="3"/><circle cx="18.15" cy="10.09" r="3"/><circle cx="6.56" cy="13.2" r="3"/><circle cx="10.8" cy="17.44" r="3"/><circle cx="5" cy="19" r="3"/>',
 'pill':'<path d="m10.5 20.5 10-10a4.95 4.95 0 1 0-7-7l-10 10a4.95 4.95 0 1 0 7 7M8.5 8.5l7 7"/>',
 'microscope':'<path d="M6 18h8M3 22h18M14 22a7 7 0 1 0 0-14h-1M9 14h2M9 12a2 2 0 0 1-2-2V6h6v4a2 2 0 0 1-2 2ZM12 6V3a1 1 0 0 0-1-1H9a1 1 0 0 0-1 1v3"/>',
 'plane':'<path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2"/>',
 'cpu':'<path d="M12 20v2M12 2v2M17 20v2M17 2v2M2 12h2M2 17h2M2 7h2M20 12h2M20 17h2M20 7h2M7 20v2M7 2v2"/><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="8" y="8" width="8" height="8" rx="1"/>',
 'factory':'<path d="M12 16h.01M16 16h.01M8 16h.01M3 19a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V8.5a.5.5 0 0 0-.769-.422l-4.462 2.844A.5.5 0 0 1 15 10.5v-2a.5.5 0 0 0-.769-.422L9.77 10.922A.5.5 0 0 1 9 10.5V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2z"/>',
 'building':'<path d="M10 12h4M10 8h4M14 21v-3a2 2 0 0 0-4 0v3M6 10H4a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-2M6 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16"/>',
 'wheat':'<path d="M2 22 16 8M3.47 12.53 5 11l1.53 1.53a3.5 3.5 0 0 1 0 4.94L5 19l-1.53-1.53a3.5 3.5 0 0 1 0-4.94M7.47 8.53 9 7l1.53 1.53a3.5 3.5 0 0 1 0 4.94L9 15l-1.53-1.53a3.5 3.5 0 0 1 0-4.94M11.47 4.53 13 3l1.53 1.53a3.5 3.5 0 0 1 0 4.94L13 11l-1.53-1.53a3.5 3.5 0 0 1 0-4.94M20 2h2v2a4 4 0 0 1-4 4h-2V6a4 4 0 0 1 4-4M11.47 17.47 13 19l-1.53 1.53a3.5 3.5 0 0 1-4.94 0L5 19l1.53-1.53a3.5 3.5 0 0 1 4.94 0M15.47 13.47 17 15l-1.53 1.53a3.5 3.5 0 0 1-4.94 0L9 15l1.53-1.53a3.5 3.5 0 0 1 4.94 0M19.47 9.47 21 11l-1.53 1.53a3.5 3.5 0 0 1-4.94 0L13 11l1.53-1.53a3.5 3.5 0 0 1 4.94 0"/>',
 'heart':'<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7ZM3.22 12H9.5l.5-1 2 4.5 2-7 1.5 3.5h5.27"/>',
 'briefcase':'<path d="M16 20V4a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/><rect x="2" y="6" width="20" height="14" rx="2"/>',
 'truck':'<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2M15 18H9M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>'}
def icon(n,x,y,s,w=1.5,col=ICE): return f'<g transform="translate({x-s/2:.1f} {y-s/2:.1f}) scale({s/24:.4f})" fill="none" stroke="{col}" stroke-width="{w*24/s:.3f}" stroke-linecap="round" stroke-linejoin="round">{ICON[n]}</g>'
def line(pts,col,w,op=1,close=False,dash=''): return f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x,y in pts)}{"Z" if close else ""}" fill="none" stroke="{col}" stroke-width="{w}" stroke-opacity="{op}" stroke-linejoin="round"{dash and f" stroke-dasharray={chr(34)}{dash}{chr(34)}"}/>'
def uri(im,f='PNG'): b=io.BytesIO(); im.save(b,f); return f'data:image/{f.lower()};base64,'+base64.b64encode(b.getvalue()).decode()
def font(n): return 'data:font/woff2;base64,'+base64.b64encode(open(A+'fonts/'+n,'rb').read()).decode()
def pol(cx,cy,r,a): t=math.radians(a-90); return cx+r*math.cos(t),cy+r*math.sin(t)          # a: degrees clockwise from twelve
def sector(cx,cy,r,a0,a1): (x0,y0),(x1,y1)=pol(cx,cy,r,a0),pol(cx,cy,r,a1); return f'M{cx} {cy}L{x0:.1f} {y0:.1f}A{r} {r} 0 {int(a1-a0>180)} 1 {x1:.1f} {y1:.1f}Z'
def triangles(W=W,H=H,seed=4,s=17,gap=5):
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
    return dict(defs=''.join(d),art=''.join(o),text=text,mid=(cx,cy),corners=triangles,bg=('#3B1A8C','#241058','#170B36','#110A22'),css='')

def hexa(x,y,r,a=0): return [pol(x,y,r,a+60*i) for i in range(6)]
def poly(P,**k): return f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x,y in P)}Z" '+' '.join(f'{a.replace("_","-")}="{v}"' for a,v in k.items())+'/>'
def hexagons(W=W,H=H,seed=3,r=11,gap=3):
    """Small hexagons, loose in the corners."""
    g=np.random.default_rng(seed); o=[]; dx=(r+gap/2)*math.sqrt(3); dy=(r+gap/2)*1.5
    for j in range(int(H/dy)+2):
        for i in range(int(W/dx)+2):
            x,y=i*dx+(j%2)*dx/2,j*dy; L=x<W/2; a,b=(130 if W>1300 else 70,170) if L else (330,190); p=max(0,1-math.hypot(min(x,W-x)/a,min(y,H-y)/b))**1.1
            if g.random()>p*1.15: continue
            c=[V,IND,VL][g.choice(3,p=[.35,.5,.15])]; o.append(poly(hexa(x,y,r-1),fill=c if g.random()<.72 else 'none',stroke=c,stroke_width=1.6,stroke_linejoin='round',opacity=f'{.25+.5*g.random():.2f}'))
    return ''.join(o)
def complexity():
    """What a country makes, as cells that touch (the product space): stone and metal, grapes, cloth and Armenia's export basket on the
    left, circuits and instruments on the right, and the outlines of what could come next. The white line goes from cell to cell."""
    rng=np.random.default_rng(5); d=[];o=[]; R=79; dx,dy=81.5*math.sqrt(3),81.5*1.5; cx,cy=462,256; at=lambda c,r:(cx+c*dx,cy+r*dy)
    SH='#0B0A33'
    def cell(n,c,r,inner,base):
        x,y=at(c,r); d.append(f'<clipPath id="k{n}">{poly(hexa(x,y,R))}</clipPath>')
        low=[(a,b+13) for a,b in hexa(x,y,R)]; o.append(poly(low,fill=SH,stroke=SH,stroke_width=3,stroke_linejoin='round')); o.append(f'<g clip-path="url(#k{n})">{poly(hexa(x,y,R+2),fill=base)}{inner(x,y)}</g>'); o.append(poly(hexa(x,y,R),fill='none',stroke='#F4F6FC',stroke_width=2,stroke_opacity=.9,stroke_linejoin='round'))
    mix=lambda t:'#%02x%02x%02x'%tuple(int(np.interp(t,[0,.3,.55,.8,1],q)) for q in zip((0x1B,0x12,0x5C),(0x45,0x22,0xA8),V_,(0xC7,0x9B,0xF5),(0xF4,0xF6,0xFC)))
    # rays and links behind: the net of products goes on beyond the cells
    N=[(cx+x,cy+y) for x,y in zip(rng.uniform(-330,345,70),rng.uniform(-235,235,70))]; N=[q for i,q in enumerate(N) if all(math.dist(q,c)>52 for c in ((158,118),(160,404))) and all(math.dist(q,c)>26 for c in N[:i])]; E=set(); [E.update({tuple(sorted((f[i],f[(i+1)%3]))) for i in range(3)}) for f in Delaunay(np.array(N)).simplices]
    for i,j in E:
        if math.dist(N[i],N[j])<120: o.append(f'<path d="M{N[i][0]:.0f} {N[i][1]:.0f}L{N[j][0]:.0f} {N[j][1]:.0f}" stroke="#7A6BFF" stroke-width="1" opacity=".5"/>')
    for x,y in N: o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rng.choice([2,3,4.5])}" fill="{rng.choice([VL,"#7A6BFF"])}" opacity=".85"/>')
    def stone(x,y):
        P=np.array([(x+a,y+b) for a,b in zip(rng.uniform(-90,90,64),rng.uniform(-95,95,64))]+[(x+a*90,y+b*95) for a in(-1,0,1) for b in(-1,0,1)]); z=rng.uniform(0,22,len(P)); q=''
        for f in Delaunay(P).simplices:
            a,b,c=[np.array([*P[i],z[i]]) for i in f]; n=np.cross(b-a,c-a); n=n/np.linalg.norm(n)*(1 if n[2]>0 else -1); t=np.clip(.50+.75*(n@[-.55,-.65,.25]),.04,1); q+=poly([tuple(P[i]) for i in f],fill=mix(t),stroke=mix(t),stroke_width=.6)
        return q
    def grapes(x,y):
        d.append(f'<radialGradient id="gr" cx=".34" cy=".3" r=".8"><stop offset="0" stop-color="{ICE}"/><stop offset=".22" stop-color="{VL}"/><stop offset=".6" stop-color="{V}"/><stop offset="1" stop-color="#1F0F66"/></radialGradient><radialGradient id="gr2" cx=".34" cy=".3" r=".8"><stop offset="0" stop-color="{VL}"/><stop offset=".3" stop-color="#7A2BD6"/><stop offset="1" stop-color="#170B52"/></radialGradient>'); r=21
        return ''.join(f'<circle cx="{x-84+i*34+(j%2)*17+rng.uniform(-3,3):.1f}" cy="{y-80+j*27+rng.uniform(-3,3):.1f}" r="{r+rng.uniform(-2,2):.1f}" fill="url(#{"gr2" if rng.random()<.38 else "gr"})"/>' for j in range(7) for i in range(6))
    def cloth(x,y):
        q=''; w=17
        for i in range(-6,7):
            for j in range(-6,7):
                over=(i+j)%2; c=mix(.86-.03*abs(j)) if over else mix(.50+.02*i); q+=f'<rect x="{i*w-8 if over else i*w-6.5:.1f}" y="{j*w-6.5 if over else j*w-8:.1f}" width="{18 if over else 13}" height="{13 if over else 18}" rx="3" fill="{c}" stroke="#1B125C" stroke-width="1"/>'
        return f'<g transform="translate({x} {y}) rotate(30)">{q}</g>'
    def basket(x,y):   # Armenia's largest exports of 2024, areas as in the trade data, without names
        v=[q[1] for q in json.load(open(HERE+'/../../data/complexity/facts.json'))['exports_2024']['top'].values()]; v=sorted(v,reverse=True); tot=json.load(open(HERE+'/../../data/complexity/facts.json'))['exports_2024']['total_musd']; v+=[(tot-sum(v))*k for k in (.22,.17,.14,.11,.09,.08,.07,.06,.06)]; v=sorted(v,reverse=True)
        out=[]
        def split(v,a,b,w,h):
            if len(v)==1: out.append((a,b,w,h)); return
            s=sum(v); k=1; 
            while k<len(v)-1 and sum(v[:k])<s*.45: k+=1
            f=sum(v[:k])/s
            if w>h: split(v[:k],a,b,w*f,h); split(v[k:],a+w*f,b,w*(1-f),h)
            else: split(v[:k],a,b,w,h*f); split(v[k:],a,b+h*f,w,h*(1-f))
        split(v,x-R,y-R,2*R,2*R); return ''.join(f'<rect x="{a+1.2:.1f}" y="{b+1.2:.1f}" width="{max(1,w-2.4):.1f}" height="{max(1,h-2.4):.1f}" fill="{mix([.42,.9,.62,.75,.3,.55,.98,.5,.8,.38][i%10])}"/>' for i,(a,b,w,h) in enumerate(out))
    def fold(x,y):     # one sheet, folded six ways: what policy does with the pieces
        q=''
        for i in range(6):
            a,b=pol(x,y,R+2,60*i),pol(x,y,R+2,60*i+60); m_=((a[0]+b[0])/2,(a[1]+b[1])/2); d.append(f'<linearGradient id="f{i}" gradientUnits="userSpaceOnUse" x1="{a[0]:.0f}" y1="{a[1]:.0f}" x2="{b[0]:.0f}" y2="{b[1]:.0f}"><stop offset="0" stop-color="#22107A"/><stop offset=".5" stop-color="{V}"/><stop offset="1" stop-color="{ICE}"/></linearGradient>'); q+=poly([(x,y),a,b],fill=f'url(#f{i})')
            q+=poly([(x+(a[0]-x)*.52,y+(a[1]-y)*.52),(x+(b[0]-x)*.52,y+(b[1]-y)*.52),(x,y)],fill=mix([.95,.25,.8,.4,.9,.15][i]),fill_opacity=.9)
        return q
    def circuit(x,y):
        q=f'<rect x="{x-24}" y="{y-24}" width="48" height="48" rx="5" fill="{V}" stroke="{ICE}" stroke-width="2.5"/><rect x="{x-12}" y="{y-12}" width="24" height="24" rx="3" fill="{ICE}"/>'
        for a in range(4):
            for k,(u,l) in enumerate(((-16,20),(-5,34),(6,26),(17,14))): 
                s=-1 if u<0 else 1; q+=f'<g transform="rotate({a*90} {x} {y})"><path d="M{x+u} {y-24}v-{l*.55:.0f}l{s*9} -9v-{l*.5:.0f}" fill="none" stroke="{VL if k%2 else ICE}" stroke-width="2.2"/><circle cx="{x+u+s*9}" cy="{y-24-l*1.05-9-2:.0f}" r="3.6" fill="#1B125C" stroke="{ICE}" stroke-width="2"/></g>'
        return q
    def waves(x,y): return ''.join(f'<path d="M{"L".join(f"{x-85+i*4:.0f} {y+k*11-66+9*math.sin(i*.24+k*.62)*(1+.5*math.sin(i*.11+k)):.1f}" for i in range(44))}" fill="none" stroke="{mix(.55+.04*k)}" stroke-width="{2.6}"/>' for k in range(13))
    cell(2,-1,1,cloth,'#1B125C'); cell(5,0,1,waves,'#150C48'); cell(0,-1.5,0,stone,'#2A1480'); cell(4,-.5,0,fold,V); cell(6,.5,0,circuit,'#2B1A8E'); cell(1,-1,-1,grapes,'#170B45'); cell(3,0,-1,basket,'#120A3A')   # from the front row to the back
    # what could come next: outlines, with the line icons of more complex goods
    for n,(c,r) in (('microscope',(1,-1)),('plane',(1.5,0)),('pill',(1,1))):
        x,y=at(c,r); o.append(poly(hexa(x,y,R-2),fill='#1A1150',fill_opacity=.72,stroke=VL,stroke_width=2.4,stroke_dasharray='9 7',stroke_linejoin='round')); o.append(icon(n,x+(14 if n!='plane' else 12),y+(-10 if n=='microscope' else 10 if n=='pill' else 0),58,2.2,'#F4F6FC'))
    # the way from one to the next, along the edges where the cells touch
    v3=lambda c,r,i: pol(*at(c,r),81.5,60*i)
    way=[v3(-1,1,4),v3(-1,1,5),v3(-1,1,0),v3(-1,-1,3),v3(-.5,0,0),v3(-.5,0,1),v3(.5,0,0),v3(1,-1,5),v3(1,-1,0)]
    o.append(line(way,'#0B0A33',9,.6)+line(way,'#fff',4))
    for i,(x,y) in enumerate(way): o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{11 if i==len(way)-1 else 8}" fill="#fff" stroke="#0B0A33" stroke-width="2.5"/>')
    for n,x,y,s in (('gem',158,118,54),('grape',214,52,0),('shirt',160,404,54),('cpu',0,0,0)):
        if s: o.append(icon(n,x,y,s,2,'#DCCBFA'))
    text=('<p class="k"><b>Productica</b> Conference</p><h1>ARMENIA’S <br><b>PRODUCT <br class=w>COMPLEXITY</b></h1><p class="s">A Pathway to <br class=w><b>More Competitive Exports</b></p><p class="d">3 May 2027, Yerevan and online</p>')
    return dict(defs=''.join(d),art=''.join(o),text=text,mid=(cx,cy),corners=hexagons,bg=('#2E2BA0','#1B1968','#120F40','#0D0B26'),css='')

def diamonds(W=W,H=H,seed=6,r=12,gap=4):
    """Small diamonds, loose in the corners."""
    g=np.random.default_rng(seed); o=[]; st=r+gap/2
    for j in range(int(H/st)+2):
        for i in range(int(W/st)+2):
            if (i+j)%2: continue
            x,y=i*st,j*st; L=x<W/2; a,b=(125 if W>1300 else 66,175) if L else (330,190); p=max(0,1-math.hypot(min(x,W-x)/a,min(y,H-y)/b))**1.1
            if g.random()>p*1.15: continue
            c=[V,'#C23BE0',VL][g.choice(3,p=[.55,.25,.2])]; o.append(poly([(x,y-r+1),(x+r-1,y),(x,y+r-1),(x-r+1,y)],fill=c,stroke=c,stroke_width=1.5,stroke_linejoin='round',opacity=f'{.22+.5*g.random():.2f}'))
    return ''.join(o)
def competitiveness():
    """A stone arch over water, as on Armenia's old bridges: every stone is one action, and the keystone locks them. The road on top
    climbs to the right bank; its pillars stand on the arch."""
    rng=np.random.default_rng(11); d=[];o=[]; cx,cy=466,398; ri,ra=148,258; DK='#150628'
    mix=lambda t:'#%02x%02x%02x'%tuple(int(np.interp(t,[0,.3,.55,.8,1],q)) for q in zip((0x2A,0x0C,0x52),(0x5A,0x1A,0xA8),V_,(0xC7,0x9B,0xF5),(0xF4,0xF6,0xFC)))
    road=lambda x: 196-(x-116)*.205+14*math.sin((x-116)/690*math.pi*2)     # height of the road
    # the sun of fine rings behind the arch
    for r in range(292,420,14): o.append(f'<path d="M{cx-r} {cy}A{r} {r} 0 0 1 {cx+r} {cy}" fill="none" stroke="{VL}" stroke-width="1.6" stroke-dasharray="{rng.integers(3,9)} {rng.integers(7,13)}" opacity="{.75-(r-292)/230:.2f}"/>')
    def block(a0,a1,r0,r1,n=12): return [pol(cx,cy,r1,a) for a in np.linspace(a0,a1,n)]+[pol(cx,cy,r0,a) for a in np.linspace(a1,a0,n)]
    arch=[]
    # banks
    def rocks(x0,x1,top,seed):
        g=np.random.default_rng(seed); P=[(x0,cy),(x1,cy)]+[(x,top(x)) for x in np.linspace(x0,x1,7)]+[(x,top(x)+(cy-top(x))*t) for x,t in zip(g.uniform(x0,x1,26),g.uniform(.1,.95,26))]; P=np.array(P); q=''
        for f in Delaunay(P).simplices:
            c=P[f].mean(0); 
            if c[1]<top(c[0])-1: continue
            t=np.clip(.62-.55*(c[0]-x0)/(x1-x0)+g.uniform(-.16,.2),.05,.95); q+=poly([tuple(P[i]) for i in f],fill=mix(t),stroke=mix(t),stroke_width=.7)
        return q
    arch.append(rocks(50,222,lambda x:min(cy-2,road(x)+12+max(0,(x-165))*1.25+max(0,122-x)*2.1+(9*math.sin(x/5) if x<118 else 0)),4)); 
    for i,(x,w,t) in enumerate(((716,34,250),(752,30,196),(784,26,286))):     # the other bank: a city
        arch.append(f'<rect x="{x}" y="{t}" width="{w}" height="{cy-t}" fill="{["#3A1470","#4C1A92","#2C0F58"][i]}" stroke="{VL}" stroke-width="1.8"/>'+''.join(f'<rect x="{x+6+k*((w-12)/2.6):.1f}" y="{yy}" width="5" height="7" fill="{ICE if rng.random()<.45 else V}"/>' for yy in range(t+10,cy-8,16) for k in range(3) if x+6+k*((w-12)/2.6)+5<x+w-3))
    # pillars between the arch and the road: each one in two tones
    for x in np.arange(226,712,21):
        u=abs(x-cx); b=cy-math.sqrt(max(0,ra**2-u**2)) if u<ra else cy; t=road(x)+5
        if b-t>10: arch.append(f'<rect x="{x-6:.1f}" y="{t:.1f}" width="6" height="{b-t+4:.1f}" fill="{mix(.35+.5*(x-226)/486)}"/><rect x="{x:.1f}" y="{t:.1f}" width="6" height="{b-t+4:.1f}" fill="{mix(.16+.35*(x-226)/486)}"/>')
    # the far side of the arch, for depth
    arch.append(poly([(x+17,y-9) for x,y in block(-90,90,ri-2,ri+40,60)],fill='#2A0E50')); arch+=[line([pol(cx+17,cy-9,ri-2,a),pol(cx,cy,ri,a)],VL,1.2,.5) for a in range(-90,91,20)]
    K=[-90+i*20 for i in range(10)]
    def fill(i,a0,a1):
        m_=(a0+a1)/2; mx,my=pol(cx,cy,(ri+ra)/2,m_); q=''; B=block(a0,a1,ri,ra)
        if i in (0,5):       # cut stone
            P=np.array([pol(cx,cy,r,a) for r,a in zip(rng.uniform(ri,ra,30),rng.uniform(a0,a1,30))]+B)
            z=rng.uniform(0,20,len(P))
            for f in Delaunay(P).simplices:
                a,b,c=[np.array([*P[k],z[k]]) for k in f]; n=np.cross(b-a,c-a); n=n/(np.linalg.norm(n)+1e-9)*(1 if n[2]>0 else -1); t=np.clip(.52+.7*(n@[-.5,-.65,.2]),.06,1); q+=poly([tuple(P[k]) for k in f],fill=mix(t),stroke=mix(t),stroke_width=.6)
        elif i==1:           # a net
            P=np.array([pol(cx,cy,r,a) for r,a in zip(rng.uniform(ri,ra,26),rng.uniform(a0,a1,26))]+B[::3]); q=poly(B,fill='#1D0A3C')
            for f in Delaunay(P).simplices: q+=poly([tuple(P[k]) for k in f],fill='none',stroke=VL,stroke_width=1.2,stroke_opacity=.8)
            q+=''.join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{ICE}"/>' for x,y in P[:20])
        elif i in (2,7):     # folds, like the pages of a book
            for k in range(6):
                u0,u1=a0+(a1-a0)*k/6,a0+(a1-a0)*(k+1)/6; (x0,y0),(x1,y1)=pol(cx,cy,ra,u0),pol(cx,cy,ra,u1); d.append(f'<linearGradient id="s{i}{k}" gradientUnits="userSpaceOnUse" x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}"><stop offset="0" stop-color="#3A0F70"/><stop offset=".55" stop-color="{V}"/><stop offset="1" stop-color="{ICE if i==7 else VL}"/></linearGradient>'); q+=poly(block(u0,u1,ri,ra,4),fill=f'url(#s{i}{k})',stroke=f'url(#s{i}{k})',stroke_width=.6)
        elif i==3:           # bricks
            q=poly(B,fill='#220B46')
            for r_ in range(7):
                for k in range(-1,5): u0=a0+(a1-a0)*(k+(r_%2)*.5)/4; q+=poly(block(u0+.35,u0+(a1-a0)/4-.35,ri+r_*16+1.5,ri+r_*16+14.5,4),fill=mix(rng.choice([.4,.55,.7,.85,.95])))
        elif i==6:           # points that grow
            q=poly(B,fill='#3C1280')
            for r_ in range(8):
                for k in range(7): x,y=pol(cx,cy,ri+8+r_*14,a0+(a1-a0)*(k+.5)/7); q+=f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{1.6+r_*.62:.1f}" fill="{ICE if r_>4 else VL}"/>'
        elif i==8:           # rising bars
            q=poly(B,fill='#1D0A3C')
            for k in range(7): u=a0+(a1-a0)*(k+.5)/7; q+=poly(block(u-.95,u+.95,ri,ri+22+k*13,4),fill=mix(.45+.085*k))
        return q
    for i in range(9):
        if i==4: continue
        a0,a1=K[i]+.9,K[i+1]-.9; B=block(a0,a1,ri,ra); d.append(f'<clipPath id="t{i}">{poly(B)}</clipPath>'); arch.append(f'<g clip-path="url(#t{i})">{fill(i,a0,a1)}</g>'+poly(B,fill='none',stroke=ICE,stroke_width=2,stroke_linejoin='round'))
    # the keystone, higher than the others
    B=[pol(cx,cy,ri-16,-8),pol(cx,cy,ra+3,-11),pol(cx,cy,ra+3,11),pol(cx,cy,ri-16,8)]; M=(cx,cy-ra+42); d.append(f'<linearGradient id="ks" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{ICE}"/><stop offset="1" stop-color="{VL}"/></linearGradient>')
    arch.append(poly([(x+9,y+5) for x,y in B],fill=DK,fill_opacity=.6)+poly(B,fill='url(#ks)',stroke='#fff',stroke_width=2.5,stroke_linejoin='round')+poly([B[1],B[2],M],fill='#fff')+poly([B[2],B[3],M],fill='#A566EE')+poly([B[3],B[0],M],fill='#D9BEF9'))
    body=''.join(arch)
    # the water: the arch again, upside down and cut by the waves
    d.append(f'<linearGradient id="wf" x1="0" y1="{cy}" x2="0" y2="{H}" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff" stop-opacity=".62"/><stop offset="1" stop-color="#fff" stop-opacity=".10"/></linearGradient><mask id="wm" maskUnits="userSpaceOnUse" x="0" y="{cy}" width="900" height="230">'+''.join(f'<path d="M{"L".join(f"{x} {cy+6+k*13+2.6*math.sin(x/19+k*1.3):.1f}" for x in range(60,860,8))}" stroke="url(#wf)" stroke-width="{8-k*.45:.1f}" fill="none"/>' for k in range(10))+'</mask>')
    o.append(f'<g mask="url(#wm)"><g transform="translate(0 {2*cy}) scale(1 -1)" id="up">{body}</g></g>'); o.append(f'<g>{body}</g>'); o.append(line([(40,cy),(822,cy)],ICE,2.5,.9))
    for k,(x0,x1) in enumerate(((120,250),(560,760),(300,420),(90,180),(640,820))): y=cy+18+k*15; o.append(line([(x,y+2.6*math.sin(x/12)) for x in range(x0,x1,5)],VL,1.8,.7))
    # the road
    X=np.linspace(116,806,70); R_=[(x,road(x)) for x in X]; o.append(line(R_,DK,13,.6)+line(R_,'#fff',5.5))
    for i,x in enumerate((116,226,346,586,700,806)): o.append(f'<circle cx="{x}" cy="{road(x):.1f}" r="{12 if i==5 else 8}" fill="#fff" stroke="{DK}" stroke-width="2.5"/>')
    for n,x,y,s in (('landmark',166,92,58),('cap',316,66,54),('ship',cx,cy-33,84)):
        if s: o.append(icon(n,x,y,s,2.4,'#EBDDFD'))
    text=('<p class="k"><b>Productica</b> Conference</p><h1><b>POLICY ACTIONS</b> for<br><span>Strengthening Armenia’s</span><br><b>COMPETITIVENESS</b></h1><p class="d">6 September 2027, Yerevan and online</p>')
    return dict(defs=''.join(d),art=''.join(o),text=text,mid=(cx,262),corners=diamonds,k=.78,bg=('#5B1C9E','#36115F','#1E0A38','#130A1C'),css='h1{font-size:78px;line-height:1.08;margin-bottom:0}h1 span{font-size:58px;position:relative;top:-7px}.card h1{font-size:54px}.card h1 span{font-size:42px;top:-4px}')

def leaf(x,y,L,w,a,n=14):
    """A leaf from its stalk (x, y), L long and w wide, pointing a degrees clockwise from twelve."""
    t=math.radians(a); P=[]
    for s,T in ((1,np.linspace(0,1,n)),(-1,np.linspace(1,0,n)[1:])):
        for q in T: u=s*w/2*math.sin(math.pi*q**.82)**1.05 if 0<q<1 else 0; v=L*q; P.append((x+v*math.sin(t)+u*math.cos(t),y-v*math.cos(t)+u*math.sin(t)))
    return P
def leaves(W=W,H=H,seed=6):
    """Small leaves, loose in the corners."""
    g=np.random.default_rng(seed); o=[]; st=23
    for j in range(H//st+2):
        for i in range(W//st+2):
            x,y=i*st+(j%2)*st/2,j*st; L=x<W/2; a,b=(110 if W>1300 else 60,190) if L else ((330,190) if W>1300 else (250,120)); p=max(0,1-math.hypot(min(x,W-x)/a,min(y,H-y)/b))**1.1
            if g.random()>p*1.15: continue
            c=[V,IND,VL][g.choice(3,p=[.5,.3,.2])]; k=45 if (i+j)%2 else -45; o.append(poly(leaf(x-9*math.sin(math.radians(k)),y+9*math.cos(math.radians(k)),21,11,k),fill=c,opacity=f'{.3+.5*g.random():.2f}'))
    return ''.join(o)
def inside(P,x,y):
    c=False
    for (x0,y0),(x1,y1) in zip(P,P[1:]+P[:1]):
        if (y0>y)!=(y1>y) and x<(x1-x0)*(y-y0)/(y1-y0)+x0: c=not c
    return c
def longevity():
    """People in their best years, in two rows: each face is cut from planes of light, white hair in ice, clothes in the patterns of the
    other pictures. Nobody in it exists. Behind them a line goes up."""
    rng=np.random.default_rng(14); d=[];o=[]; cx=446; DK='#1A0730'; nn=[0]
    mix=lambda t:'#%02x%02x%02x'%tuple(int(np.interp(t,[0,.3,.55,.8,1],q)) for q in zip((0x2A,0x0C,0x52),(0x5A,0x1A,0xA8),V_,(0xC7,0x9B,0xF5),(0xF4,0xF6,0xFC)))
    skin=lambda t:'#%02x%02x%02x'%tuple(int(np.interp(t,[0,.35,.7,1],q)) for q in zip((0x6A,0x35,0xB4),(0x9C,0x66,0xE0),(0xCF,0xAE,0xF7),(0xEF,0xE4,0xFD)))
    hair=lambda t:'#%02x%02x%02x'%tuple(int(np.interp(t,[0,.4,.75,1],q)) for q in zip((0x8E,0x6C,0xCB),(0xC6,0xB2,0xEC),(0xEC,0xE6,0xFA),(0xFF,0xFF,0xFF)))
    dark=lambda t:'#%02x%02x%02x'%tuple(int(np.interp(t,[0,.5,1],q)) for q in zip((0x25,0x0C,0x48),(0x4E,0x20,0x8C),(0x92,0x5A,0xD8)))
    Lg=np.array([-.48,-.56,.67])
    def zf(x,y):       # the surface of a face: x from -1 to 1, y from -1.35 to 1.33
        g=lambda a,b,sx,sy,h: h*math.exp(-((x-a)/sx)**2-((y-b)/sy)**2)
        return math.sqrt(max(0,1.02-(x/1.03)**2*.98-(y/1.62)**2))+g(0,.3,.17,.24,.42)+g(0,.0,.13,.3,.16)+sum(g(q*.58,.3,.25,.2,.13)+g(q*.43,-.08,.2,.13,-.14)+g(q*.45,-.36,.3,.1,.06) for q in(1,-1))+g(0,1.1,.28,.16,.13)
    half=[(0,-1.35),(.5,-1.23),(.84,-.86),(1,-.3),(.98,.2),(.87,.68),(.58,1.08),(.24,1.3)]; mid=[(0,-.85),(0,-.32),(0,.02),(0,.36),(0,.52),(0,1.1),(0,1.33)]
    inn=[(.44,-.8),(.74,-.5),(.2,-.36),(.5,-.44),(.8,-.24),(.2,-.06),(.7,-.06),(.45,.1),(.13,.06),(.23,.42),(.6,.3),(.84,.26),(.45,.62),(.68,.66),(.36,1.06),(.3,.9)]
    F=np.array([p for p in half+inn if p[0]]+[(-x,y) for x,y in half+inn if x]+[half[0]]+mid); TF=Delaunay(F).simplices
    def person(x,y,s,yaw,roll,style,cloth,tone,extra='',smile=(.4,.17),lid=.085):
        i=nn[0]; nn[0]+=1; ya,ro=math.radians(yaw),math.radians(roll); E=lambda *k: any(q in extra.split() for q in k)
        def at(u,v,z=None):
            z=zf(u,v) if z is None else z; X=u*math.cos(ya)+(z-.35)*math.sin(ya); return x+s*(X*math.cos(ro)-v*math.sin(ro)),y+s*(X*math.sin(ro)+v*math.cos(ro))
        def mass(P,n,ramp,bump=.9,c=(0,-.5),lo=0,hi=1):     # a faceted volume inside an outline
            P=[tuple(map(float,q)) for q in P]; xs,ys=zip(*P); Q=list(P)
            while len(Q)<len(P)+n:
                u,v=rng.uniform(min(xs),max(xs)),rng.uniform(min(ys),max(ys))
                if inside(P,u,v): Q.append((u,v))
            Q=np.array(Q); rx,ry=max(abs(min(xs)-c[0]),abs(max(xs)-c[0]))*1.05,max(abs(min(ys)-c[1]),abs(max(ys)-c[1]))*1.05; z=np.array([bump*math.sqrt(max(0,1-((u-c[0])/rx)**2-((v-c[1])/ry)**2)) for u,v in Q])+rng.uniform(-.045,.045,len(Q)); q=''
            for f in Delaunay(Q).simplices:
                m=Q[f].mean(0)
                if not inside(P,*m): continue
                A=[np.array([*Q[k],z[k]]) for k in f]; n_=np.cross(A[1]-A[0],A[2]-A[0]); n_=n_/(np.linalg.norm(n_)+1e-9)*(1 if n_[2]>0 else -1); t=np.clip(lo+(hi-lo)*(.42+.62*(n_@Lg)),0,1); q+=poly([at(*Q[k],0.35) for k in f],fill=ramp(t),stroke=ramp(t),stroke_width=.7)
            return q
        puff=lambda r0,r1,cy_,k,amp=.07: [(r0*(1+amp*math.cos(a*.21))*math.sin(math.radians(a)),cy_-r1*(1+amp*math.sin(a*.27))*math.cos(math.radians(a))) for a in np.linspace(0,360,k+1)[:-1]]
        ramp=dark if E('darkhair') else hair; q=''
        # shoulders and clothes
        bt=lambda u,v:(x+s*u,y+s*(v-.34)); B=[bt(u,v) for u,v in ((-.5,1.42),(-1.05,1.72),(-1.75,2.02),(-2.05,2.55),(-2.2,3.6),(-2.3,10),(2.3,10),(2.2,3.6),(2.05,2.55),(1.75,2.02),(1.05,1.72),(.5,1.42))]
        d.append(f'<clipPath id="p{i}">{poly(B)}</clipPath>'); top,left=y+1.02*s,x-2.3*s; w=4.6*s; c=''
        if cloth=='folds': c=''.join(poly([(x+(k-7)*s*.34,top),(x+(k-6)*s*.34,top),(x+(k-6)*s*.42,720),(x+(k-7)*s*.42,720)],fill=mix((.34,.44,.38,.5)[k%4]+(.1 if k<7 else -.08))) for k in range(15))
        elif cloth=='stone':
            Q=np.array([(left+u*w,top+v*(720-top)) for u,v in zip(rng.random(90),rng.random(90)**1.4)]+[(left,top),(left+w,top),(left,720),(left+w,720)])
            for f in Delaunay(Q).simplices: t=np.clip(tone+rng.uniform(-.12,.12)+(.12 if Q[f].mean(0)[0]<x else -.08),.05,1); c+=poly([tuple(Q[k]) for k in f],fill=mix(t),stroke=mix(t),stroke_width=.7)
        elif cloth=='dots': c=f'<rect x="{left}" y="{top}" width="{w}" height="500" fill="{mix(.26)}"/>'+''.join(f'<circle cx="{left+k*17+(j%2)*8.5:.1f}" cy="{top+j*13:.1f}" r="2.5" fill="{VL}" opacity=".8"/>' for j in range(32) for k in range(int(w/17)+1))
        elif cloth=='net':
            Q=np.array([(left+u*w,top+v*420) for u,v in zip(rng.random(96),rng.random(96))]); c=f'<rect x="{left}" y="{top}" width="{w}" height="500" fill="{mix(.1)}"/>'+''.join(poly([tuple(Q[k]) for k in f],fill='none',stroke=VL,stroke_width=1.2) for f in Delaunay(Q).simplices)+''.join(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="2.8" fill="{ICE}"/>' for a,b in Q)
        elif cloth=='waves': c=f'<rect x="{left}" y="{top}" width="{w}" height="500" fill="{mix(.2)}"/>'+''.join(line([(a,top+k*17+4*math.sin(a/22+k*.4)) for a in np.arange(left,left+w,6)],VL,2.4,.75) for k in range(25))
        elif cloth=='bricks': c=f'<rect x="{left}" y="{top}" width="{w}" height="500" fill="{mix(.08)}"/>'+''.join(f'<rect x="{left+k*25+(j%2)*12:.1f}" y="{top+j*13:.1f}" width="22.5" height="10.5" fill="{mix(rng.choice([.38,.5,.62,.75]))}"/>' for j in range(32) for k in range(-1,int(w/25)+1))
        q+=poly(B,fill=DK,stroke=DK,stroke_width=13,stroke_opacity=.55,stroke_linejoin='round')+f'<g clip-path="url(#p{i})">{c}</g>'+poly(B,fill='none',stroke=ICE,stroke_width=1.8,stroke_linejoin='round',stroke_opacity=.9)
        # hair behind the head
        H={'curl':puff(1.38,1.32,-.52,26),'bob':[(-.3,-1.72),(.35,-1.72),(.92,-1.45),(1.24,-.85),(1.3,-.1),(1.36,.55),(1.16,.98),(.7,.9),(-.7,.9),(-1.16,.98),(-1.36,.55),(-1.3,-.1),(-1.24,-.85),(-.92,-1.45)],
           'bun':puff(1.16,1.2,-.42,20,amp=.03),'short':[(-1.06,.02),(-1.14,-.5),(-1.02,-1.1),(-.6,-1.52),(0,-1.64),(.6,-1.54),(1.02,-1.1),(1.14,-.5),(1.06,.02)],'side':[(-1.03,.1),(-1.2,-.1),(-1.2,-.55),(-1.0,-.95),(1.0,-.95),(1.2,-.55),(1.2,-.1),(1.03,.1)]}[style]
        if style=='bun': q+=mass(puff(.5,.44,-1.72,12,amp=.03),8,ramp,c=(0,-1.72))
        q+=poly([at(u*1.05,v*1.03,.35) for u,v in H],fill=DK,fill_opacity=.45)+mass(H,34,ramp,c=(0,-.5),lo=-.05,hi=.95)
        # neck, collar
        q+=poly([at(-.52,.7,.2),at(.52,.7,.2),bt(.62,1.78),bt(0,2.2),bt(-.62,1.78)],fill=skin(.16))+poly([at(-.52,.7,.2),at(-.1,1.2,.2),bt(-.05,2.16),bt(-.62,1.78)],fill=skin(.34))
        if E('collar'): q+=poly([bt(-.56,1.4),bt(0,2.25),bt(-.5,2.55),bt(-1.0,1.72)],fill=ICE,stroke=DK,stroke_width=1)+poly([bt(.56,1.4),bt(0,2.25),bt(.5,2.55),bt(1.0,1.72)],fill='#D5C3F6',stroke=DK,stroke_width=1)
        if E('tie'): q+=poly([bt(-.16,2.12),bt(.16,2.12),bt(.1,2.4),bt(.24,3.7),bt(0,4),bt(-.24,3.7),bt(-.1,2.4)],fill=V,stroke=ICE,stroke_width=1.2)
        if E('beads'): q+=''.join(f'<circle cx="{bt(.78*math.sin(t),1.62+.86*math.cos(t))[0]:.1f}" cy="{bt(0,1.62+.86*math.cos(t))[1]:.1f}" r="{s*.105:.1f}" fill="{ICE if k%2 else VL}" stroke="{DK}" stroke-width="1"/>' for k,t in enumerate(np.linspace(-1.35,1.35,11)))
        if E('scarf'): q+=poly([bt(-.72,1.35),bt(.72,1.35),bt(.95,1.85),bt(.1,2.35),bt(-.95,1.85)],fill=VL,stroke=ICE,stroke_width=1.4)+line([bt(-.86,1.62),bt(-.2,1.98),bt(.6,1.72)],ICE,1.4,.8)+poly([bt(.72,1.35),bt(.95,1.85),bt(.1,2.35),bt(0,1.9)],fill='#A566EE')
        # ears
        if style in('short','side'): q+=''.join(poly([at(g*.96,-.22,.1),at(g*1.1,-.27,.12),at(g*1.15,-.12,.12),at(g*1.12,.12,.12),at(g*1.02,.32,.12)],fill=skin(.55 if g<0 else .22)) for g in(-1,1))
        elif E('ring'): q+=''.join(f'<circle cx="{at(g*.97,.42,.16)[0]:.1f}" cy="{at(g*.97,.42,.16)[1]:.1f}" r="{s*.085:.1f}" fill="#fff"/>' for g in(-1,1))
        # the face
        for f in TF:
            A=[np.array([*F[k],zf(*F[k])]) for k in f]; n_=np.cross(A[1]-A[0],A[2]-A[0]); n_=n_/(np.linalg.norm(n_)+1e-9)*(1 if n_[2]>0 else -1); n_=np.array([n_[0]*math.cos(ya)+n_[2]*math.sin(ya),n_[1],n_[2]*math.cos(ya)-n_[0]*math.sin(ya)]); t=np.clip(.14+.84*max(0,n_@Lg)+(tone-.5)*.15,0,1); q+=poly([at(*F[k]) for k in f],fill=skin(t),stroke=skin(t),stroke_width=.8)
        arc=lambda u0,v0,u1,v1,b,n=9: [at(u0+(u1-u0)*t,v0+(v1-v0)*t+b*4*t*(1-t)) for t in np.linspace(0,1,n)]
        ln=lambda P,c_,w_: line(P,c_,round(w_*s/46,2)).replace('stroke-linejoin','stroke-linecap="round" stroke-linejoin')
        for g in(-1,1):
            q+=ln(arc(g*.22,-.37,g*.7,-.33,-.085),hair(.9) if not E('darkhair') else dark(.12),3.3)                      # brow
            U,Lw=arc(g*.27,-.035,g*.63,-.03,-lid,11),arc(g*.27,-.035,g*.63,-.03,.045,11); ex,ey=at(g*.445,-.055); d.append(f'<clipPath id="y{i}{g+1}">{poly(U+Lw[::-1])}</clipPath>')
            q+=poly(U+Lw[::-1],fill='#EDE2FC')+f'<g clip-path="url(#y{i}{g+1})"><circle cx="{ex:.1f}" cy="{ey:.1f}" r="{s*.098:.1f}" fill="#3A1470"/><circle cx="{ex-s*.03:.1f}" cy="{ey-s*.035:.1f}" r="{s*.026:.1f}" fill="#fff"/></g>'
            q+=ln(U,'#3A1470',2)+ln(arc(g*.3,.075,g*.6,.075,.03),'#8C59D2',1.2)          # lid, and the fold of a smile below it
            q+=ln([at(g*.74,-.06),at(g*.86,-.11)],'#8C59D2',1)+ln([at(g*.74,.0),at(g*.86,.02)],'#8C59D2',1)
            q+=ln(arc(g*.27,.47,g*(smile[0]+.13),.7,-.02),'#8C59D2',1.3)
        if E('lines'): q+=ln(arc(-.4,-.72,.4,-.72,-.05),'#8C59D2',1.3)+ln(arc(-.33,-.6,.33,-.6,-.04),'#8C59D2',1.3)
        q+=ln([at(-.13,.47),at(0,.51),at(.13,.47)],'#6A35B4',1.8)
        m,op=smile; U,Lw=arc(-m,.69,m,.69,.06+op*.12,13),arc(-m,.69,m,.69,.075+op,13)      # how wide, and how far open
        if E('closed'): q+=ln(arc(-m,.68,m,.68,op),'#4A1A86',2.1)+ln(arc(-.14,.93+op*.3,.14,.93+op*.3,.02),'#8C59D2',1.2)
        else: q+=poly(U+Lw[::-1],fill='#F7F2FE',stroke='#5B2A9C',stroke_width=round(1.5*s/46,2),stroke_linejoin='round')+ln(arc(-.16,.83+op,.16,.83+op,.02),'#8C59D2',1.2)
        if E('moustache'): q+=mass([(0,.5),(.3,.54),(.56,.8),(.3,.76),(0,.7),(-.3,.76),(-.56,.8),(-.3,.54)],3,ramp,c=(0,.6),lo=.2)
        if E('beard'): q+=mass([(-.97,.1),(-.8,.5),(-.5,.62),(-.44,.95),(0,1.05),(.44,.95),(.5,.62),(.8,.5),(.97,.1),(.93,.75),(.62,1.22),(.0,1.52),(-.62,1.22),(-.93,.75)],16,ramp,c=(0,.6))+mass([(0,.5),(.3,.54),(.56,.78),(.3,.75),(0,.68),(-.3,.75),(-.56,.78),(-.3,.54)],3,ramp,c=(0,.6),lo=.2)
        # hair in front
        T={'curl':[(-1.1,-.25),(-1.25,-.8),(-.9,-1.5),(-.3,-1.78),(.35,-1.78),(.95,-1.48),(1.25,-.8),(1.1,-.25),(.92,-.62),(.62,-.92),(.25,-.86),(-.08,-1.0),(-.45,-.86),(-.8,-.72)],
           'bob':[(-1.14,.5),(-1.2,-.5),(-.86,-1.4),(-.2,-1.7),(.4,-1.68),(.95,-1.35),(1.2,-.5),(1.14,.5),(.96,-.1),(.86,-.66),(.4,-1.0),(-.1,-1.12),(-.5,-.9),(-.84,-.55),(-.95,0)],
           'bun':[(-1.04,-.2),(-1.1,-.75),(-.75,-1.38),(0,-1.62),(.75,-1.38),(1.1,-.75),(1.04,-.2),(.86,-.72),(.4,-1.06),(0,-.98),(-.4,-1.06),(-.86,-.72)],
           'short':[(-1.02,-.1),(-1.1,-.7),(-.82,-1.35),(-.2,-1.64),(.45,-1.6),(.92,-1.25),(1.1,-.7),(1.02,-.1),(.9,-.72),(.6,-1.02),(.1,-.94),(-.35,-1.1),(-.78,-.9),(-.92,-.55)],'side':None}[style]
        if T: q+=mass(T,16,lambda t: ramp(max(t,.5 if ramp is hair else .3)),c=(0,-.6),lo=.1)
        else: q+=''.join(mass([(g*.92,-.95),(g*1.16,-.6),(g*1.16,-.15),(g*1.0,.08),(g*.93,-.3)],4,ramp,c=(0,-.5),lo=.1) for g in(-1,1))
        if E('glasses','round'):
            rr=.27 if E('round') else .29; col='#fff' if E('light') else DK
            for g in(-1,1):
                P=[at(g*.45+rr*math.copysign(abs(math.cos(t))**(1 if E('round') else .6),math.cos(t)),-.04+rr*(.96 if E('round') else .8)*math.copysign(abs(math.sin(t))**(1 if E('round') else .6),math.sin(t)),zf(.45,-.04)+.16) for t in np.linspace(0,2*math.pi,28)[:-1]]; q+=poly(P,fill='#fff',fill_opacity=.16,stroke=col,stroke_width=round(3*s/46,2))+ln([at(g*.73,-.1),at(g*1.02,-.16,.1)],col,2.6)
            q+=ln([at(-.18,-.09),at(0,-.14),at(.18,-.09)],col,2.6)
        o.append(q)
    # the line that goes up, and what a longer life is made of
    for k in range(17): o.append(line([(cx+(r_:=150+k*19)*math.sin(t)*1.12,300-r_*math.cos(t)) for t in np.linspace(-1.75,1.75,70)],VL,1.5,round(.55-k*.026,2),dash='5 9'))
    X=np.linspace(40,800,60); up=lambda a:112-84*((a-40)/760)**.72+5*math.sin((a-40)/760*math.pi*3)
    o.append(line([(a,up(a)) for a in X],DK,13,.5)+line([(a,up(a)) for a in X],'#fff',5))
    for a in (40,800): o.append(f'<circle cx="{a}" cy="{up(a):.1f}" r="{12 if a>700 else 8}" fill="#fff" stroke="{DK}" stroke-width="2.5"/>')
    # the back row, then the front row
    person(190,178,44,7,-3,'short','stone',.42,'collar glasses lines',(.36,.13)); person(334,162,42,6,3,'bob','waves',.6,'ring',(.4,.2)); person(486,160,43,-4,-2,'side','folds',.45,'collar tie beard round',(.3,.1),.075); person(630,166,42,-10,3,'curl','stone',.3,'darkhair ring beads',(.43,.22))
    person(112,322,47,13,2,'curl','dots',.6,'round beads ring',(.4,.19),.075); person(260,332,49,5,-3,'bob','stone',.66,'glasses scarf light',(.34,.1)); person(410,326,49,0,2,'side','stone',.24,'collar moustache lines',(.34,.13)); person(562,334,48,-6,-2,'bun','folds',.6,'beads ring',(.44,.23),.07); person(712,322,47,-13,-2,'short','stone',.48,'collar glasses closed',(.38,.13))
    text=('<p class="k"><b>Productica</b> Policy Roundtable</p><h1>The <b>ECONOMICS</b> of<br><b>AGEING <br class=w>AND LONGEVITY</b></h1><p class="s">Leveraging <b>Demographic Change</b> for<br>Productivity and <b>Economic Growth</b></p><p class="d">4 October 2027, Yerevan, by invitation</p>')
    return dict(defs=''.join(d),art=''.join(o),text=text,mid=(418,250),corners=leaves,k=.72,bg=('#6C22B4','#411379','#210A42','#130A1C'),css='h1{font-size:72px}.t{left:862px}.card .t{left:632px}.card h1{font-size:56px}.card .s{font-size:29px}')

ART={'longevity':longevity,'labour':labour,'complexity':complexity,'competitiveness':competitiveness}
CSS="""*{margin:0;box-sizing:border-box}body{overflow:hidden;position:relative;font-family:I;color:#fff;background:#110A22}svg{position:absolute;inset:0}b{font-weight:760}
.t{position:absolute;left:846px;top:0;height:100%;display:flex;flex-direction:column;justify-content:center;white-space:nowrap}
.k{font-size:36px;font-weight:330;letter-spacing:.035em}h1{font-size:77px;line-height:1.1;font-weight:300;letter-spacing:-.018em;margin:20px 0 14px}.s{font-size:41px;font-weight:330;letter-spacing:-.01em}.d{font-size:32px;font-weight:400;margin-top:24px}
.w,.card .n{display:none}.card .w{display:inline}
.card .t{left:622px}.card .k{font-size:32px}.card h1{font-size:64px;margin:22px 0 18px}.card .s{font-size:35px;line-height:1.25}.card .d{font-size:29px;margin-top:26px}"""
def page(n,card=False):
    q=ART[n](); d,o,t,(cx,cy)=q['defs'],q['art'],q['text'],q['mid']; c0,c1,c2,c3=q['bg']; w,h=(1200,630) if card else (W,H); k=q.get('k',.86) if card else 1; X,Y=(300,315) if card else (cx,cy)
    return f'''<!doctype html><meta charset="utf-8"><style>@font-face{{font-family:I;src:url({font('inter-latin-wght-normal.woff2')});font-weight:100 900}}{CSS}{q['css']}body{{width:{w}px;height:{h}px}}</style>
<body class="{'card' if card else ''}"><svg viewBox="0 0 {w} {h}" width="{w}" height="{h}"><defs><radialGradient id="bg" gradientUnits="userSpaceOnUse" cx="{X}" cy="{Y}" r="{950 if card else 1150}"><stop offset="0" stop-color="{c0}"/><stop offset=".3" stop-color="{c1}"/><stop offset=".62" stop-color="{c2}"/><stop offset="1" stop-color="{c3}"/></radialGradient>{d}</defs><rect width="{w}" height="{h}" fill="url(#bg)"/>{q['corners'](w,h)}<g transform="translate({X-cx*k} {Y-cy*k}) scale({k})">{o}</g></svg><div class="t">{t}</div>'''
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
