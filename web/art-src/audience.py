"""The five pictures of "Who our work serves" (gov, biz, res, don, med) and the abacus of the Data page.
Usage, as they were made:
  KEY=2.5 FILL=.5 python audience.py gov sq 1200 1200 48        (and biz, res, don, med)
  KEY=2.5 FILL=.5 python audience.py abacus tile 1200 900 48
  KEY=2.5 FILL=.5 SCALE=.88 SY=.030 python audience.py abacus band 2880 840 40
then: python export.py gov biz res don med abacus"""
import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import things as t0
from things import *

def arch_hole(cx,w,h0,top,n=8):
    """A doorway: straight sides from h0 up, a half circle on top. Points run counter-clockwise."""
    r=w/2; y=top-r
    return [(cx-r,h0),(cx+r,h0)]+arc(r,0,180,n,cx,y)
def wall(M,w,h,holes,m,seed,depth=.22,s=.62): return plate([(0,0),(w,0),(w,h),(0,h)],depth,s,holes=holes,seed=seed,m=m,M=M)

def t_gov():
    # the government house on the square: a clock tower between two arcades
    MV,ML,MX,MD=t0.MV,t0.ML,t0.MX,t0.MD
    for sg in (-1,1):
        A=T(sg*1.12,.12,0)@rz(sg*9)            # the wings turn slightly towards the square
        L_=4.05; W=lambda x: x if sg>0 else -x
        H=[arch_hole(.62+.94*i,.60,.16,1.42) for i in range(4)]; H2=[arch_hole(.62+.94*i,.34,1.92,2.46,6) for i in range(4)]
        hs=H+H2
        if sg<0: hs=[[(-x,y) for x,y in h][::-1] for h in hs]; out=[(-L_,0),(0,0),(0,2.72),(-L_,2.72)]
        else: out=[(0,0),(L_,0),(L_,2.72),(0,2.72)]
        plate(out,.26,.60,holes=hs,seed=11+sg,m=MV,M=A@T(0,0,0)@rx(90))
        cx=sg*L_/2
        plate([(cx-L_/2,0),(cx+L_/2,0),(cx+L_/2,2.7),(cx-L_/2,2.7)],.08,1.2,seed=15+sg,m=MD,M=A@T(0,.55,0)@rx(90))                    # shade inside the arches
        plate([(cx-L_/2-.10,-.2),(cx+L_/2+.10,-.2),(cx+L_/2+.10,1.15),(cx-L_/2-.10,1.15)],.17,.62,seed=17+sg,m=ML,M=A@T(0,0,2.80))      # cornice
        plate([(cx-L_/2,-.18),(cx+L_/2,-.18),(cx+L_/2,.0),(cx-L_/2,.0)],.10,.6,seed=19+sg,m=ML,M=A@T(0,0,1.66))                          # band between the floors
        plate([(0,0),(.95,0),(.95,2.72),(0,2.72)],.1,.6,seed=23+sg,m=MV,M=A@T(sg*L_,0,0)@rz(90)@rx(90))                                   # end wall
    # tower
    w=2.05
    plate([(-w/2,0),(w/2,0),(w/2,4.35),(-w/2,4.35)],.3,.6,holes=[arch_hole(0,1.05,.0+.02,2.0,12)],seed=31,m=MV,M=T(0,-.28,0)@rx(90))
    plate([(-w/2,0),(w/2,0),(w/2,4.3),(-w/2,4.3)],.1,1.2,seed=32,m=MD,M=T(0,.35,0)@rx(90))
    for sg in (-1,1): plate([(0,0),(1.5,0),(1.5,4.35),(0,4.35)],.12,.6,seed=33+sg,m=MV,M=T(sg*(w/2-.02),-.40,0)@rz(90)@rx(90))
    boxf(w+.34,1.95,.20,T(0,.30,4.42),ML,seed=41,s=.6)
    lathe([(.62,-.05),(.66,.02),(.66,.10),(.58,.13)],22,T(0,-.44,3.22)@rx(90),ML,seed=43); lathe([(.55,.10),(.55,.12),(0,.12)],22,T(0,-.44,3.22)@rx(90),ML,seed=44)
    for a,l_ in ((0,.42),(-90,.30)): plate([(-.035,-.06),(.035,-.06),(.035,l_),(-.035,l_)],.04,2,seed=3,m=MD,M=T(0,-.60,3.22)@rx(90)@rz(a))
    # open belfry: columns under a roof
    for i in range(5):
        for y in (-.42,.95):
            lathe([(.10,0),(.085,.10),(.085,.92),(.11,1.02)],7,T(-.86+.43*i,y,4.52),MV if i%2 else ML,seed=50+i)
    boxf(1.75,1.2,.7,T(0,.28,4.88),MD,seed=55,s=.8)
    boxf(w+.22,1.85,.18,T(0,.28,5.62),ML,seed=57,s=.6)
    lathe([(.03,0),(.03,1.0)],5,T(0,.28,5.7),ML,seed=59)
    plate([(0,0),(.62,.05),(1.05,-.04),(1.05,.46),(.62,.55),(0,.50)],.03,.4,seed=60,m=MV,M=T(.03,.28,6.17)@rz(-8)@rx(90))
    plate([(-6.2,-1.6),(6.2,-1.6),(6.2,1.8),(-6.2,1.8)],.10,1.0,seed=61,m=MX,M=T(0,0,-.05))

def t_biz():
    # a works with a saw-tooth roof, the goods in front of it
    MV,ML,MX,MD=t0.MV,t0.ML,t0.MX,t0.MD
    A=T(.15,.3,0)@rz(33); W=2.05; D=3.3; h=1.9; r_=1.15
    front=[(0,0),(3*W,0),(3*W,h)]
    pts=[(0,0),(3*W,0)]
    for i in (2,1,0): pts+=[((i+1)*W,h),((i)*W,h+r_)]          # each tooth: a slope down to the right, a glazed step on the left
    door=[(4.35,.02),(5.55,.02),(5.55,1.28),(4.35,1.28)]
    B=A@T(-1.5*W,0,0)
    for y,sd in ((-D/2,71),(D/2,72)): plate(pts,.14,.62,holes=[door] if y<0 else (),seed=sd,m=MV,M=B@T(0,y,0)@rx(90))
    plate([(4.2,0),(5.7,0),(5.7,1.4),(4.2,1.4)],.05,1,seed=73,m=MD,M=B@T(0,-D/2+.3,0)@rx(90))
    for i in range(3):
        a=(i*W,h+r_); b=((i+1)*W,h); L_=math.hypot(b[0]-a[0],b[1]-a[1]); an=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
        plate([(-.06,-D/2-.12),(L_+.06,-D/2-.12),(L_+.06,D/2+.12),(-.06,D/2+.12)],.12,.68,seed=80+i,m=MV,M=B@T(a[0],0,a[1]+.04)@ry(-an))
        plate([(-D/2,0),(D/2,0),(D/2,r_),(-D/2,r_)],.10,.5,seed=84+i,m=ML,M=B@T(i*W-.02,0,h)@rz(-90)@rx(90))      # glass
        for k in range(3): plate([(-.04,0),(.04,0),(.04,r_),(-.04,r_)],.16,2,seed=9,m=MX,M=B@T(i*W-.03,-D/4+k*D/4,h)@rz(-90)@rx(90))
    plate([(-D/2,0),(D/2,0),(D/2,h),(-D/2,h)],.12,.62,seed=88,m=MV,M=B@T(0,0,0)@rz(-90)@rx(90)); plate([(-D/2,0),(D/2,0),(D/2,h),(-D/2,h)],.12,.62,seed=89,m=MV,M=B@T(3*W,0,0)@rz(90)@rx(90))
    for i,(x,hh) in enumerate(((1.2,5.4),(2.55,4.7))):
        lathe([(.36,0),(.30,hh*.55),(.26,hh-.42),(.33,hh-.40),(.33,hh-.10),(.24,hh)],10,B@T(x,D/2-.75,0),MV,seed=90+i,jit=.006); lathe([(.34,hh-.36),(.35,hh-.34),(.35,hh-.16),(.34,hh-.14)],10,B@T(x,D/2-.75,0),ML,seed=93+i)
    for i,(x,y,z,s_,a,mm) in enumerate(((-1.1,-2.75,.52,1.04,8,ML),(.15,-2.85,.46,.92,-14,MV),(-.6,-2.75,1.44,.86,24,MV))):
        boxf(s_,s_,s_*.92,B@T(x+1.7,y,z)@rz(a),mm,seed=100+i*9,s=.5); boxf(s_*1.03,s_*1.03,.09,B@T(x+1.7,y,z+.03)@rz(a),MX if mm is ML else ML,seed=104+i*9,s=.5)

def t_res():
    # an open book under a magnifying glass
    MV,ML,MX,MD=t0.MV,t0.ML,t0.MX,t0.MD
    A=T(0,0,.10)@rz(-14)
    for sg in (-1,1):
        # pages: a low curved block, higher at the spine
        n=7; w=3.05; d=2.15; V=[]; F=[]
        prof=[(0,.10),(.20,.42),(.62,.56),(1.2,.52),(1.85,.40),(2.5,.29),(w,.24)]
        r=random.Random(5+sg); m_=6
        for i,(x,z) in enumerate(prof):
            for j in range(m_): V.append((sg*x,-d+2*d*j/(m_-1)+(0 if j in(0,m_-1) else (r.random()-.5)*.3),z+(r.random()-.5)*.05))
        for i in range(len(prof)-1):
            for j in range(m_-1):
                a,b,c,e=i*m_+j,(i+1)*m_+j,(i+1)*m_+j+1,i*m_+j+1
                F+=[(a,b,c),(a,c,e)] if (i+j)%2 else [(a,b,e),(b,c,e)]
        if sg<0: F=[f[::-1] for f in F]
        obj('page',[A@Vector(v) for v in V],F,ML,seed=20+sg)
        # front edge of the pages and the cover under them
        e=[(sg*x,z) for x,z in prof]+[(sg*w,0),(0,0)]
        plate(e if sg>0 else e[::-1],.03,.5,seed=24+sg,m=MV,M=A@T(0,-d,0)@rx(90))
        plate([(0,-d),(0,d),(.03,d),(.03,-d)][::-1],.2,.7,seed=26+sg,m=MV,M=A@T(sg*w,0,.11))
        q=[(0,-d-.14),(sg*(w+.18),-d-.14),(sg*(w+.18),d+.14),(0,d+.14)]
        plate(q if sg>0 else q[::-1],.10,.7,seed=28+sg,m=MV,M=A@T(0,0,-.04))
        for k in range(4): plate([(-.0,0),(1.55 if k<3 else .9,0),(1.55 if k<3 else .9,.07),(0,.07)],.02,3,seed=k,m=MX,M=A@T(sg*(1.72 if sg>0 else 1.75)-.78,1.05-.62*k,.47)@ry(sg*11.5))
    # the glass stands over the page, tilted
    G=T(.55,-.55,2.62)@rz(-16)@rx(62)@rz(-42)
    lathe([(1.52,-.16),(1.70,-.10),(1.70,.10),(1.52,.16),(1.38,.08),(1.38,-.08)],22,G,ML,seed=41,jit=.004)
    plate(circle(1.44,18),.08,.82,seed=52,m=mat('lens',.34,rough=.3,spec=.6,vary=.75),M=G,relief=.10)
    lathe([(.15,1.62),(.15,2.05),(.25,2.10),(.28,2.35),(.27,4.0),(.20,4.2),(0,4.24)],9,G@rx(90)@ry(0),MV,seed=45,jit=.006)
    lathe([(.30,2.06),(.33,2.12),(.33,2.34),(.30,2.40)],9,G@rx(90),ML,seed=46)

def t_don():
    # a bridge: wedge-shaped stones that hold because each one leans on the next; the keystone is the white one
    MV,ML,MX,MD=t0.MV,t0.ML,t0.MX,t0.MD
    A=T(0,0,0)@rz(-22); R0,R1=2.45,3.45; n=11; D=1.75
    for i in range(n):
        a0,a1=180-180*i/n,180-180*(i+1)/n; g=.55
        p=[(R0*math.cos(math.radians(a0-g)),R0*math.sin(math.radians(a0-g))),(R0*math.cos(math.radians(a1+g)),R0*math.sin(math.radians(a1+g))),
           (R1*math.cos(math.radians(a1+g)),R1*math.sin(math.radians(a1+g))),(R1*math.cos(math.radians(a0-g)),R1*math.sin(math.radians(a0-g)))]
        k=(i==n//2)
        if k: p=[p[0],p[1],(p[2][0]*1.22,p[2][1]+.42),(p[3][0]*1.22,p[3][1]+.42)]
        plate(p[::-1],D+(.26 if k else 0),.62,seed=120+i,m=ML if k else MX,M=A@T(0,0,.35)@rx(90))
    # the road over it: two halves that meet at the keystone
    for sg in (-1,1):
        x0,x1=.46,5.35; q=[(sg*x0,3.62),(sg*x1,2.62),(sg*x1,2.98),(sg*x0,3.98)]; q=q if sg>0 else q[::-1]
        plate(q,D+.10,.62,seed=140+sg,m=ML,M=A@T(0,0,.35)@rx(90))
        # filling between the arch and the road
        f=[(sg*R1*math.cos(math.radians(a)),R1*math.sin(math.radians(a))) for a in (8,24,40,56,70)]
        q=f+[(sg*.9,3.53),(sg*5.15,2.70),(sg*5.15,.0),(sg*3.42,0)]
        plate(q if sg>0 else q[::-1],D-.10,.66,seed=144+sg,m=MV,M=A@T(0,0,.35)@rx(90))
        boxf(1.05,D+.35,3.3,A@T(sg*5.0,0,1.60),MV,seed=150+sg*3,s=.7); boxf(1.25,D+.55,.22,A@T(sg*5.0,0,3.40),ML,seed=160+sg*3,s=.7)

def t_med():
    # a megaphone
    MV,ML,MX,MD=t0.MV,t0.ML,t0.MX,t0.MD
    M=T(-.35,0,2.75)@rz(-30)@ry(74)
    lathe([(0,-2.15),(.52,-2.12),(.66,-1.98),(.70,-1.20),(.66,-1.02)],13,M,ML,seed=6,jit=.004)
    lathe([(.60,-1.05),(.68,-.30),(.95,.60),(1.35,1.45),(1.92,2.18),(2.05,2.30)],15,M,MV,seed=8,jit=.004)
    lathe([(2.02,2.22),(2.20,2.26),(2.20,2.46),(2.02,2.50),(1.86,2.36)],20,M,ML,seed=10)
    lathe([(1.90,2.34),(1.30,1.62),(.60,1.0),(0,.86)],15,M,MD,seed=12)
    lathe([(0,2.05),(.30,1.98),(.40,1.72),(.34,1.2),(0,1.0)],10,M,ML,seed=14)
    plate([(-.36,.1),(.36,.1),(.46,-1.95),(-.28,-2.05)],.50,.5,seed=16,m=MV,M=T(-1.10,.35,2.10)@rz(-30)@rx(90)@rz(-8))
    plate([(-.38,0),(.38,0),(.38,.22),(-.38,.22)],.56,.5,seed=18,m=ML,M=T(-1.42,.52,.02)@rz(-30)@rx(90)@rz(-8))

def t_abacus():
    # an abacus: counting, before it became data
    MV,ML,MX,MD=t0.MV,t0.ML,t0.MX,t0.MD
    A=T(0,0,.12)@rz(-20)@rx(-14); W,H=5.9,4.5; b=.36
    for (x0,y0,x1,y1),sd in (((-W/2,0,W/2,b),1),((-W/2,H-b,W/2,H),2),((-W/2,b,-W/2+b,H-b),3),((W/2-b,b,W/2,H-b),4)):
        plate([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],.62,.5,seed=200+sd,m=MV,M=A@rx(90))
    left=[5,4,6,3,7]; N=9; rw=.345
    for i in range(5):
        z=b+.40+i*.755; lathe([(.035,-W/2+b*.5),(.035,W/2-b*.5)],6,A@T(0,0,z)@ry(90),ML,seed=7)
        for k in range(N):
            x=-W/2+b+rw*.55+k*rw if k<left[i] else W/2-b-rw*.55-(N-1-k)*rw
            last=(i==4)
            lathe([(.10,-.155),(.24,-.13),(.345,0),(.24,.13),(.10,.155)],10,A@T(x,0,z)@ry(90)@rz(17*k+9*i),ML if last else (MV if (k+i)%4 else MX),seed=210+i*10+k,jit=.01)
    for sg in (-1,1): plate([(-.75,0),(.75,0),(.75,.22),(-.75,.22)],.36,.5,seed=260+sg,m=MV,M=A@T(sg*(W/2-.2),0,-.12)@rz(90)@rx(90))

THINGS={k[2:]:v for k,v in list(globals().items()) if k.startswith('t_') and v.__module__==__name__}
FR={'gov':(0,2.75),'biz':(.1,2.25),'res':(.1,2.0),'don':(0,2.0),'med':(.05,2.45),'abacus':(0,2.3)}
if __name__=='__main__':
    name,mode,w,h,spp=sys.argv[1],sys.argv[2],*map(int,sys.argv[3:6]); s=reset(w,h,spp); mats()
    for k in ('MV','ML','MD','MX','MC'): globals()[k]=getattr(t0,k)
    THINGS[name](); ground(seed={'gov':44,'biz':19,'res':61,'don':25,'med':37,'abacus':21}[name]); std_lights(key=float(os.environ.get('KEY','3.4')),fill=float(os.environ.get('FILL','.55')))
    x,z=FR[name]; elev=float(os.environ.get('EL',{'res':'24','biz':'17','abacus':'12','don':'12'}.get(name,'11'))); D_=26; tz=z*.92
    lens=float(os.environ.get('LENS',{'gov':'60','biz':'84','res':'92','don':'68','med':'96','abacus':'100'}[name]))
    if mode in('tile','sq'):
        c=cam((x,-D_*math.cos(math.radians(elev)),tz+D_*math.sin(math.radians(elev))),(x,0,tz),lens=lens)
        if mode=='sq': c.data.sensor_width=36
    else:
        c=cam((x,-D_*math.cos(math.radians(elev)),tz+D_*math.sin(math.radians(elev))),(x,0,tz),lens=lens*float(os.environ.get('SCALE','1.08')),shift=(float(os.environ.get('SX','-.17')),float(os.environ.get('SY','.022')))); c.data.sensor_width=36*w/h/1.3333
    t=time.time(); a=render(f'{name}-{mode}')
    q=np.linspace(0,1,w); sm=lambda a,b: (lambda t:t*t*(3-2*t))(np.clip((q-a)/(b-a),0,1)); g_=(.20+.80*sm(.26,.56))*sm(0,.12)*(1-sm(.90,1))
    grade(a,mask=np.repeat(g_[None,:],h,0) if mode=='band' else None).save(OUT+f'{name}-{mode}.png'); print(name,mode,'render',round(time.time()-t,1),'s')
