"""The wide pictures at the top of the event pages: the thing from Blender, with fine lines around it.
Usage: event_art.py labour  (after event_labour.py)  ->  assets/art/ev-labour-band-2880/1920.webp and ev-labour-tile-1200.webp.
Icons: Lucide (ISC licence). Needs Playwright; CHROME: path of a browser, if Playwright has none."""
import base64,io,json,math,os,sys
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__)); O=HERE+'/out/'; A=HERE+'/../assets/art/'
V,VL,ICE,GR='#8A2BE2','#C79BF5','#F4F6FC','#161616'
ICON={
 'cpu':'<path d="M12 20v2M12 2v2M17 20v2M17 2v2M2 12h2M2 17h2M2 7h2M20 12h2M20 17h2M20 7h2M7 20v2M7 2v2"/><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="8" y="8" width="8" height="8" rx="1"/>',
 'factory':'<path d="M12 16h.01M16 16h.01M8 16h.01M3 19a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V8.5a.5.5 0 0 0-.769-.422l-4.462 2.844A.5.5 0 0 1 15 10.5v-2a.5.5 0 0 0-.769-.422L9.77 10.922A.5.5 0 0 1 9 10.5V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2z"/>',
 'building':'<path d="M10 12h4M10 8h4M14 21v-3a2 2 0 0 0-4 0v3M6 10H4a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-2M6 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16"/>',
 'wheat':'<path d="M2 22 16 8M3.47 12.53 5 11l1.53 1.53a3.5 3.5 0 0 1 0 4.94L5 19l-1.53-1.53a3.5 3.5 0 0 1 0-4.94M7.47 8.53 9 7l1.53 1.53a3.5 3.5 0 0 1 0 4.94L9 15l-1.53-1.53a3.5 3.5 0 0 1 0-4.94M11.47 4.53 13 3l1.53 1.53a3.5 3.5 0 0 1 0 4.94L13 11l-1.53-1.53a3.5 3.5 0 0 1 0-4.94M20 2h2v2a4 4 0 0 1-4 4h-2V6a4 4 0 0 1 4-4M11.47 17.47 13 19l-1.53 1.53a3.5 3.5 0 0 1-4.94 0L5 19l1.53-1.53a3.5 3.5 0 0 1 4.94 0M15.47 13.47 17 15l-1.53 1.53a3.5 3.5 0 0 1-4.94 0L9 15l1.53-1.53a3.5 3.5 0 0 1 4.94 0M19.47 9.47 21 11l-1.53 1.53a3.5 3.5 0 0 1-4.94 0L13 11l1.53-1.53a3.5 3.5 0 0 1 4.94 0"/>',
 'truck':'<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2M15 18H9M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>'}
def icon(n,x,y,s,w=1.5,col=ICE): return f'<g transform="translate({x-s/2:.1f} {y-s/2:.1f}) scale({s/24:.4f})" fill="none" stroke="{col}" stroke-width="{w*24/s:.3f}" stroke-linecap="round" stroke-linejoin="round">{ICON[n]}</g>'
def line(pts,col,w,op=1,close=False,dash=''): return f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x,y in pts)}{"Z" if close else ""}" fill="none" stroke="{col}" stroke-width="{w}" stroke-opacity="{op}" stroke-linejoin="round"{dash and f" stroke-dasharray={chr(34)}{dash}{chr(34)}"}/>'
def mesh(x0,y0,x1,y1,step,dens,seed):
    """Small triangles that thin out: dens(x,y) gives the chance of one."""
    r=np.random.default_rng(seed); h=step*.866; o=[]
    for j in range(int((y1-y0)/h)+1):
        for i in range(-1,int((x1-x0)/step*2)+2):
            up=(i+j)%2==0; x=x0+i*step/2; y=y0+j*h; p=dens(x+step/2,y+h/2); u,t=r.random(),r.random()
            if u>p: continue
            T=[(x,y+h),(x+step,y+h),(x+step/2,y)] if up else [(x,y),(x+step,y),(x+step/2,y+h)]
            o.append(f'<path d="M{"L".join(f"{a:.1f} {b:.1f}" for a,b in T)}Z" fill="{V if t>.25 else VL}" fill-opacity="{(.10+.50*t*p) if t>.25 else .5*p:.2f}"/>')
    return ''.join(o)
def labour(cx,cy,k,t_=1):
    """cx, cy: where the middle of the clock lands; k: size, t_: how thick the lines are. Returns what lies under and over the clock."""
    d=json.load(open(O+'labour-clock.json')); ox,oy=cx-900*k,cy-760*k; f=lambda q:(ox+q[0]*k,oy+q[1]*k); R={n:[f(p) for p in v] for n,v in d['rings'].items()}
    u=line(R['4.3'],VL,1,.55,True)+line(R['5.4'],VL,1,.35,True,'2 7')
    for m in range(60):
        a=m*6; big=m%5==0; u+=line([R['4.3'][a],R['4.95' if big else '4.62'][a]],ICE if big else VL,(2.2 if big else 1.2)*t_,1 if big else .8)
    im=Image.open(O+'labour-clock.png').convert('RGB'); im.putalpha(Image.open(O+'labour-clock-alpha.png')); b=io.BytesIO(); im.save(b,'PNG')
    u+=f'<image x="{ox:.1f}" y="{oy:.1f}" width="{1800*k:.1f}" height="{1600*k:.1f}" href="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}"/>'
    t=[f(p) for p in d['tops']]; v=line(t,GR,4.6*t_,.9)+line(t,'#fff',1.8*t_)
    for i,(x,y) in enumerate(t): v+=f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{(7 if i==11 else 4.6)*t_}" fill="#fff" stroke="{GR}" stroke-width="2"/>'
    for n,a in (('wheat',243),('factory',292),('building',118),('truck',74),('cpu',28)):   # what people work in, on the outer ring
        x,y=R['5.4'][a]; v+=f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{31*k/.37:.1f}" fill="{GR}" stroke="{VL}" stroke-width="{1.4*t_}"/>'+icon(n,x,y,37*k/.37,1.7*t_)
    return u+v
ART={'labour':labour}
def svg(w,h,body): return f'<!doctype html><style>*{{margin:0}}svg{{display:block;overflow:hidden}}body{{background:{GR}}}</style><svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" fill="{GR}"/>{body}</svg>'
if __name__=='__main__':
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('CHROME'),args=['--no-sandbox'])
        def shot(w,h,s,body):
            g=b.new_page(viewport={'width':w,'height':h},device_scale_factor=s); g.set_content(svg(w,h,body)); g.wait_for_timeout(300); im=Image.open(io.BytesIO(g.screenshot())).convert('RGB'); g.close(); return im
        for n in sys.argv[1:] or ART:
            right=lambda x,y: max(0,1-math.hypot((1920-x)/430,(640-y)/250))**.8*.95
            left=lambda x,y: max(0,1-math.hypot(x/330,(640-y)/330))**.8*.95
            im=shot(1920,640,1.5,mesh(0,0,1920,640,26,lambda x,y:max(right(x,y),left(x,y)),5)+ART[n](625,345,.385))
            for W in (2880,1920): (im if W==2880 else im.resize((W,640),Image.LANCZOS)).save(f'{A}ev-{n}-band-{W}.webp','WEBP',quality=92,method=6)
            im=shot(1200,900,1,mesh(0,0,1200,900,40,lambda x,y:max(0,1-math.hypot((1200-x)/380,(900-y)/330))*.9+max(0,1-math.hypot(x/330,(900-y)/300))*.9,6)+ART[n](600,425,.64,2.2)); im.save(f'{A}ev-{n}-tile-1200.webp','WEBP',quality=92,method=6)
            print(n,[os.path.getsize(f'{A}ev-{n}-{q}.webp')//1024 for q in('band-2880','band-1920','tile-1200')],'KB')
        b.close()
