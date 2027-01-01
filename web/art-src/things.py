"""One landscape, many things: every page's object, built from facets. Usage: things.py name mode w h spp"""
import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from facets import *
from scipy.spatial import Delaunay
from mathutils.bvhtree import BVHTree
import time, csv
R_=lambda *a: Matrix.Rotation(*a)
T=lambda x,y,z: Matrix.Translation((x,y,z))
rx=lambda d: Matrix.Rotation(math.radians(d),4,'X'); ry=lambda d: Matrix.Rotation(math.radians(d),4,'Y'); rz=lambda d: Matrix.Rotation(math.radians(d),4,'Z')
S=lambda x,y=None,z=None: Matrix.Diagonal((x,y if y is not None else x,z if z is not None else x,1))

def inside(P,poly):
    x,y=P[:,0],P[:,1]; q=np.zeros(len(P),bool); n=len(poly)
    for i in range(n):
        (x1,y1),(x2,y2)=poly[i],poly[(i+1)%n]
        c=((y1>y)!=(y2>y)); 
        with np.errstate(divide='ignore',invalid='ignore'): q^=c&(x<(x2-x1)*(y-y1)/(y2-y1+1e-30)+x1)
    return q
def resample(poly,s):
    out=[]
    for i in range(len(poly)):
        a,b=np.array(poly[i],float),np.array(poly[(i+1)%len(poly)],float); k=max(1,int(round(np.linalg.norm(b-a)/s)))
        out+=[a+(b-a)*j/k for j in range(k)]
    return np.array(out)
def plate(outline,depth,s=.5,holes=(),seed=1,m=None,M=Matrix(),relief=0,name='plate',edge=None):
    """A flat shape cut from a sheet, front and back broken into irregular triangles."""
    r=np.random.default_rng(seed); loops=[resample(p,s) for p in (outline,*holes)]; B=np.vstack(loops)
    lo,hi=B.min(0),B.max(0); C=r.uniform(lo,hi,(4000,2)); ok=inside(C,loops[0])
    for h in loops[1:]: ok&=~inside(C,h)
    I=[]
    for c in C[ok]:
        if np.min(np.hypot(*(B-c).T))<s*.62: continue
        if I and np.min(np.hypot(*(np.array(I)-c).T))<s*1.05: continue
        I.append(c)
    P=np.vstack([B,I]) if I else B; F=Delaunay(P).simplices; c=P[F].mean(1); k=inside(c,loops[0])
    for h in loops[1:]: k&=~inside(c,h)
    F=F[k]; n=len(P); z=np.zeros(n); 
    if relief and I: z[len(B):]=r.uniform(-relief,relief,n-len(B))
    V=[(p[0],p[1],depth/2+zz) for p,zz in zip(P,z)]+[(p[0],p[1],-depth/2) for p in P]
    def cc(f): a,b,c=P[f[0]],P[f[1]],P[f[2]]; return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])>0
    fr=[tuple(int(i) for i in (f if cc(f) else f[::-1])) for f in F]; faces=fr+[tuple(i+n for i in f[::-1]) for f in fr]; o=0
    for L_ in loops:
        q=len(L_)
        for i in range(q):
            a,b=o+i,o+(i+1)%q; faces+=[(a,a+n,b+n),(a,b+n,b)]
        o+=q
    V=[M@Vector(v) for v in V]; ob=obj(name,V,faces,m,seed)
    bm=bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); bm.to_mesh(ob.data); bm.free(); return ob
def arc(R,a0,a1,n,cx=0,cy=0): return [(cx+R*math.cos(math.radians(a0+(a1-a0)*i/n)),cy+R*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
def circle(R,n,cx=0,cy=0,a0=0): return arc(R,a0,a0+360,n,cx,cy)[:-1]
def box(w,d,h,M=Matrix(),m=None,seed=1,s=.6,name='box'):
    """A box whose six sides are broken into triangles."""
    for i,(a,b,dd,Q) in enumerate(((w,d,h,Matrix()),)):
        o=plate([(-a/2,-b/2),(a/2,-b/2),(a/2,b/2),(-a/2,b/2)],dd,s,seed=seed,m=m,M=M@Q,name=name)
    return o
def boxf(w,d,h,M=Matrix(),m=None,seed=1,s=.7):
    """Box with facets on all sides (six plates)."""
    e=.012
    plate([(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)],e,s,seed=seed,m=m,M=M@T(0,0,h/2)); plate([(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)],e,s,seed=seed+1,m=m,M=M@T(0,0,-h/2))
    for k,sg in ((2,-1),(3,1)):
        plate([(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)],e,s,seed=seed+k,m=m,M=M@T(0,sg*d/2,0)@rx(90))
        plate([(-d/2,-h/2),(d/2,-h/2),(d/2,h/2),(-d/2,h/2)],e,s,seed=seed+k+2,m=m,M=M@T(sg*w/2,0,0)@rz(90)@rx(90))
def lathe(profile,n,M=Matrix(),m=None,seed=1,jit=0,twist=.5,name='lathe'):
    """Round body from a profile [(r,z)…], n sides, triangles offset row by row as in cut stone."""
    r=random.Random(seed); V=[];rows=[]
    for k,(rad,z) in enumerate(profile):
        if rad<1e-6: rows.append([len(V)]); V.append(M@Vector((0,0,z))); continue
        row=[]
        for i in range(n):
            a=2*math.pi*(i+(k%2)*twist)/n; q=1+(r.random()-.5)*2*jit; row.append(len(V)); V.append(M@Vector((rad*q*math.cos(a),rad*q*math.sin(a),z+(r.random()-.5)*jit*rad)))
        rows.append(row)
    F=[]
    for k in range(len(rows)-1):
        a,b=rows[k],rows[k+1]
        if len(a)==1 and len(b)==1: continue
        if len(a)==1: F+=[(a[0],b[(i+1)%n],b[i]) for i in range(n)]
        elif len(b)==1: F+=[(a[i],a[(i+1)%n],b[0]) for i in range(n)]
        else:
            for i in range(n):
                j=(i+1)%n
                if k%2==0: F+=[(a[i],a[j],b[i]),(a[j],b[j],b[i])]
                else: F+=[(a[i],b[j],b[i]),(a[i],a[j],b[j])]
    if len(rows[0])>1: F.append(tuple(rows[0][::-1]))
    if len(rows[-1])>1: F.append(tuple(rows[-1]))
    bm=bmesh.new(); vs=[bm.verts.new(v) for v in V]; bm.verts.ensure_lookup_table()
    for f in F:
        try: bm.faces.new([vs[i] for i in f])
        except ValueError: pass
    return from_bm(bm,name,m,seed)
def mats():
    global MV,ML,MD,MX,MC
    MC=mat('mc',.13,rough=.5,spec=.3,vary=.38)
    MV=mat('mv',.50,rough=.5,spec=.3,vary=.42); ML=mat('ml',.93,rough=.55,spec=.25,vary=.10); MD=mat('md',.10,rough=.5,spec=.35,vary=.6); MX=mat('mx',.24,rough=.5,spec=.3,vary=.5)
def ground(seed=7,x=26,ridge=1.0,front=-2.5,n=700):
    """Low hills at the horizon, faint, as in Jigyar's pictures."""
    r=np.random.default_rng(seed); P=np.c_[r.uniform(-x,x,n),front+(r.random(n)**.8)*(19.5-front)]
    K=[]; 
    for p in P:
        d=1.0+max(0,p[1])*.045
        if all((p[0]-q[0])**2+(p[1]-q[1])**2>d*d for q in K): K.append(p)
    P=np.array(K); far=np.clip((P[:,1]-4)/7,0,1)*np.clip((19.2-P[:,1])/5.5,0,1); h=far*ridge*(.16+2.9*np.array([max(0,noise.noise(Vector((p[0]*.21+seed,p[1]*.10,seed*1.3)))+.30) for p in P]))+r.random(len(P))*.10*np.clip((P[:,1]+1)/3,0,1)
    F=Delaunay(P).simplices; V=np.c_[P,h-.02]
    m=bpy.data.materials.new('gr'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=.8; b.inputs['Specular IOR Level'].default_value=.05
    a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name='v'; nt.links.new(a.outputs['Color'],b.inputs['Base Color'])
    o=obj('ground',V,[tuple(int(i) for i in f) for f in F],m); fh=np.array([h[f].mean() for f in F]); fy=np.array([P[f,1].mean() for f in F]); rr=r.random(len(F))
    alb=(.009+float(os.environ.get('RIDGE','.05'))*np.clip((fh-.35)/.9,0,1.3)**1.5)*(.35+1.3*rr)*np.clip((fy+1.7)/3,0,1); o.data.attributes['v'].data.foreach_set('value',alb.astype('float32')); return o
# ---- the mark: open ring (gap at the upper right) and the wedge in it. Numbers from the logo (60-unit box, centre 30,30.99)
def mark(M,m1,m2,k=.1,depth=.9,s=.55,seed=3,wedge=None,wdepth=None):
    c=(29.7,31.0); f=lambda x,y:((x-c[0])*k,-(y-c[1])*k)
    a0,a1=math.degrees(math.atan2(-(18.64-31.02),50.57-30)),math.degrees(math.atan2(-(7.02-31.02),28.95-30))   # ends of the arc
    R,rr=26.75*k,21.25*k; cx,cy=f(30,31.02)
    n=44; o=arc(R,a1,a0+360,n,cx,cy)+arc(rr,a0+360,a1,n,cx,cy)
    plate(o,depth,s,seed=seed,m=m1,M=M,name='ring')
    w=[f(30.74,29.58)]+[f(30+0+27.35*math.cos(t),0) for t in ()]
    A0=math.degrees(math.atan2(-(12.56-29.6),52.14-30.74)); A1=math.degrees(math.atan2(-(2.28-29.6),32.41-30.74)); wx,wy=f(30.74,29.6)
    W=[(wx,wy)]+arc(27.36*k,A0,A1,9,wx,wy)
    plate(W,wdepth or depth*1.35,s*.9,seed=seed+4,m=m2,M=wedge if wedge is not None else M,name='wedge')

# ================= the things =================
def t_about(): mark(T(0,0,2.72)@rz(-14)@rx(90),MV,ML,k=.103,depth=1.15,s=.62)
def t_lost():
    mark(T(-.3,0,2.72)@rz(-14)@rx(90),MV,ML,k=.103,depth=1.15,s=.62,wedge=T(3.3,-1.5,.9)@rz(-26)@ry(104)@rx(90)@T(-1.6,-1.5,0))
def book(M,w,h,d,mc,mp,seed,emb=False):
    c=.09
    plate([(0,0),(w,0),(w,h),(0,h)],c,.62,seed=seed,m=mc,M=M@T(0,0,d/2)); plate([(0,0),(w,0),(w,h),(0,h)],c,.62,seed=seed+1,m=mc,M=M@T(0,0,-d/2))
    plate([(0,-d/2-c/2),(c*1.4,-d/2-c/2),(c*1.4,d/2+c/2),(0,d/2+c/2)],h,.5,seed=seed+2,m=mc,M=M@T(0,h/2,0)@rx(90)@Matrix.Identity(4))
    q=int(d/.055)
    for i in range(q): plate([(c,.07),(w-.09-(i%3)*.012,.07),(w-.09-(i%3)*.012,h-.07),(c,h-.07)],.03,3,seed=seed+9+i,m=mp,M=M@T(0,0,-d/2+c*.8+(d-c*1.6)*(i+.5)/q))
    if emb: mark(M@T(w*.52,h*.60,d/2+c*.5+.012),ML,ML,k=.0265,depth=.035,s=.5,seed=seed+30,wdepth=.05)   # stamped flat: thick letters throw light on the cover
def t_report():
    book(T(-1.15,-.1,0)@rz(-22)@rx(90),2.8,3.8,.62,MV,ML,3,True)
    book(T(-3.35,1.55,0)@rz(-16)@rx(90),2.3,3.0,.46,MX,ML,60)
    book(T(1.75,.35,.30)@rz(24),2.7,1.9,.50,MV,ML,110)
def t_data():
    # heights: Armenia's output per hour worked, every second year, from the productivity dataset
    d={int(r['year']):float(r['value']) for r in csv.DictReader(open(HERE+'/../../data/productivity/productivity.csv')) if r['iso3']=='ARM' and r['variable']=='gdp_per_hour_ppp' and r['value'] not in('','NA')}
    ys=sorted(d)[-15::2][:8]; v=[d[y] for y in ys]; print('data',list(zip(ys,v))); mx=max(v); r=random.Random(4)
    for i,q in enumerate(v):
        h=4.9*q/mx; n=6; R=.40+.05*r.random(); x=(i-(len(v)-1)/2)*.98; lean=(r.random()-.5)*5; last=i==len(v)-1
        lathe([(R*1.02,-.1),(R*1.04,h*.36),(R,h*.72),(R*.92,h-.42),(R*.34,h-.02),(0,h+.03)],n,T(x,(i%2)*.35-.1*i,0)@ry(lean)@rz(r.random()*60),ML if last else (MV if i%3 else MX),seed=20+i,jit=.045)
def chair(M,m,seed,k=1.0):
    A=M@S(k); plate([(-.5,-.48),(.5,-.48),(.46,.46),(-.46,.46)],.13,.5,seed=seed,m=m,M=A@T(0,0,.98))
    B=A@T(0,.45,1.05)@rx(80)   # the back stands on two posts that rise from the seat
    for i,x in enumerate((-.33,.33)): plate([(x-.05,-.10),(x+.05,-.10),(x+.05,.60),(x-.05,.60)],.09,.35,seed=seed+20+i,m=m,M=B)
    plate([(-.47,.26),(.47,.26),(.5,.86),(.34,1.06),(-.34,1.06),(-.5,.86)],.12,.45,seed=seed+1,m=m,M=B)
    for i,(x,y) in enumerate(((-.40,-.38),(.40,-.38),(.36,.38),(-.36,.38))):
        lathe([(.045,0),(.075,.95)],5,A@T(x*1.16,y*1.16,0)@Matrix.Shear('XY',4,(-x*.17,-y*.17)),m,seed=seed+3+i)
def t_events():
    # the mark is the table; people sit around it
    M=T(0,0,1.50); mark(M,MV,ML,k=.098,depth=.26,s=.6,wdepth=.36)
    lathe([(1.15,0),(.95,.10),(.30,.32),(.24,1.3),(.55,1.5)],9,Matrix(),MX,seed=8,jit=.02)
    n=9
    for i in range(n):
        a=math.radians(10+i*360/n); x,y=3.95*math.cos(a),3.95*math.sin(a); chair(T(x,y,0)@Matrix.Rotation(a-math.pi/2,4,'Z'),MV,200+i*11,1.06)
def t_careers():
    chair(T(0,0,0)@rz(34),ML,31,2.75)
def t_tools():
    M=T(0,0,2.75)@rz(-16)@rx(64)
    lathe([(2.72,-.42),(2.9,-.1),(2.86,.22),(2.55,.42),(2.38,.26),(2.34,.02),(0,.0)],20,M,MV,seed=5,jit=.012)
    for i in range(12):
        a=30*i; big=i%3==0; plate([(-.06 if big else -.035,0),(.06 if big else .035,0),(.06 if big else .035,.42 if big else .24),(-.06 if big else -.035,.42 if big else .24)],.05,1,seed=i+3,m=ML,M=M@rz(a)@T(0,1.72 if big else 1.9,.06))
    q=-37
    for s_,mm in ((1,ML),(-1,MX)): 
        V=[(-.36,0,.10),(.36,0,.10),(0,1.98*s_,.12),(0,0,.44)]; F=[(0,3,2),(3,1,2),(0,1,3)] if s_>0 else [(3,0,2),(1,3,2),(1,0,3)]
        o=obj('needle',[M@rz(q)@Vector(v) for v in V],F,mm,seed=5+s_)
    lathe([(.17,.40),(.15,.52),(0,.56)],8,M,ML,seed=3)
    lathe([(.42,0),(.46,.4),(.30,.52)],9,M@T(0,2.86,-.1)@rx(-90),MV,seed=17); 
    o=arc(.62,-60,240,18)+arc(.40,240,-60,18); plate(o,.24,.35,seed=9,m=MX,M=M@T(0,3.75,-.05))
def t_podcast():
    M=T(0,0,3.55)@rz(-16)@ry(9)@rx(6)
    lathe([(0,-1.72),(.62,-1.60),(.90,-1.22),(1.0,-.70),(1.0,.0)],12,M,MV,seed=6,jit=.006)
    lathe([(1.09,-.02),(1.12,.06),(1.12,.22),(1.09,.30)],12,M,ML,seed=9)
    z=.34
    for i in range(4):                                       # grille rings
        q=[1.0,1.0,.97,.90][i]; lathe([(q-.12,z),(q,z+.05),(q,z+.23),(q-.12,z+.28)],12,M,MV,seed=14+i); z+=.31
    lathe([(.86,z-.02),(.80,z+.18),(.52,z+.38),(0,z+.46)],12,M,ML,seed=20,jit=.01)
    lathe([(.80,.2),(.80,z+.1)],12,M,MX,seed=22)
    o=arc(1.62,-14,-166,18)+arc(1.36,-166,-14,18); plate(o,.34,.5,seed=21,m=MX,M=M@T(0,0,-.30)@rx(90))
    for sx in(-1,1): lathe([(.0,-.24),(.27,-.2),(.30,0),(.27,.2),(0,.24)],8,M@T(sx*1.42,0,-.62)@ry(90),ML,seed=30+sx)
    lathe([(.17,0),(.15,1.55)],8,T(-.06,0,.38),MV,seed=40); lathe([(1.35,0),(1.42,.14),(1.05,.32),(.34,.46),(.22,.66)],12,T(-.06,0,0),MV,seed=41,jit=.01)
def t_blog():
    # a nib writing on a sheet
    plate([(-3.6,-1.7),(2.3,-1.7),(2.3,2.5),(-3.6,2.5)],.05,.95,seed=3,m=MX,M=T(.1,.2,.05)@rz(-12),relief=.03)
    for i,(w) in enumerate((3.6,4.1,2.4)): plate([(0,0),(w,0),(w,.07),(0,.07)],.03,3,seed=i,m=ML,M=T(.1,.2,.10)@rz(-12)@T(-3.0,1.75-i*.62,0))
    M=T(-.42,-.02,.14)@rz(-28)@rx(-10)@ry(34)
    nib=[(0,0),(.14,.55),(.52,1.55),(.50,2.35),(.34,2.75),(-.34,2.75),(-.50,2.35),(-.52,1.55),(-.14,.55)]
    Q=M@rx(90)
    # two halves, bent along the slit
    for sg in(1,-1):
        h=[(0.018*sg,0.0),(.14*sg,.55),(.52*sg,1.55),(.50*sg,2.35),(.34*sg,2.75),(.018*sg,2.75)]
        plate(h if sg>0 else h[::-1],.07,.5,seed=5+sg,m=ML,M=Q@Matrix.Rotation(math.radians(24*sg),4,'Y'))
    lathe([(.52,2.45),(.60,2.62),(.66,3.0),(.74,4.4),(.80,6.9),(.72,7.3),(.3,7.45)],11,M,MV,seed=11,jit=.008)
    lathe([(.70,2.86),(.72,2.95),(.72,3.12),(.70,3.2)],11,M@T(0,0,.12),ML,seed=12)
def glyph(ch,font,size,depth,M,m,seed=1):
    f=bpy.data.fonts.load(font,check_existing=True); c=bpy.data.curves.new('t','FONT'); c.body=ch; c.font=f; c.size=size; c.extrude=depth/2; c.align_x='CENTER'; c.resolution_u=2
    o=bpy.data.objects.new('t',c); bpy.context.collection.objects.link(o); bpy.context.view_layer.update()
    me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); mid=(v.max(0)+v.min(0))/2
    me.transform(M@Matrix.Translation((-mid[0],-mid[1],0))); return finish(me,'glyph',m,seed)
def coin(M,seed,R=1.6):
    lathe([(R*.95,-.2),(R,-.12),(R,.12),(R*.95,.2),(R*.82,.2),(R*.80,.09)],22,M,MV,seed=seed,jit=.006); lathe([(R*.81,.08),(R*.80,.12),(0,.12)],22,M,MC,seed=seed+1)
def t_dram():
    # the dram next to a foreign currency
    A=T(-1.35,-.2,1.95)@rz(-20)@rx(90); coin(A,60,1.95); glyph('\u058f',HERE+'/fonts/arm800.ttf',2.6,.16,A@T(0,0,.20),ML)
    B=T(2.35,-.75,1.45)@rz(-8)@rx(90); coin(B,63,1.45); glyph('$',HERE+'/fonts/inter800.ttf',1.6,.16,B@T(0,0,.20),ML)
def t_industry():
    # brandy: a cask and a bottle
    C=T(-.75,.55,1.52)@rz(-24)@ry(90); n=16
    lathe([(0,-1.78),(1.02,-1.78),(1.10,-1.86),(1.16,-1.86),(1.36,-1.0),(1.46,0),(1.36,1.0),(1.16,1.86),(1.10,1.86),(1.02,1.78),(0,1.78)],n,C,MV,seed=6,twist=0,jit=.004)
    for z,r_ in ((-1.45,1.285),(-.72,1.43),(.72,1.43),(1.45,1.285)): lathe([(r_-.02,z-.13),(r_+.035,z-.12),(r_+.035,z+.12),(r_-.02,z+.13)],n,C,ML,seed=9,twist=0)
    B=T(2.05,-.75,0)@rz(8)
    lathe([(.72,0),(.80,.10),(.80,1.62),(.70,1.98),(.40,2.34),(.25,2.52),(.23,3.02),(.29,3.06),(.29,3.22),(.23,3.24)],10,B,MV,seed=3,jit=.006)
    lathe([(.20,3.22),(.30,3.34),(.30,3.62),(.18,3.72),(0,3.74)],8,B,ML,seed=5)
    lathe([(.795,.50),(.813,.505),(.813,1.34),(.795,1.345)],20,B,ML,seed=4,twist=0)          # the label, wrapped round
def t_hour():
    # an hourglass: what a country makes of one hour of work
    n=14
    for z,k in ((0,1),(5.02,-1)):
        q=[(1.62,0),(1.72,.09),(1.72,.33),(1.56,.44),(0,.44)] if k>0 else [(0,0),(1.56,0),(1.72,.11),(1.72,.35),(1.62,.44),(0,.44)]
        lathe(q,n,T(0,0,z),MV,seed=4 if k>0 else 6,jit=.006)
    for i in range(3):
        a=math.radians(38+120*i); lathe([(.13,.42),(.17,.62),(.10,.9),(.10,4.6),(.17,4.86),(.13,5.04)],7,T(1.40*math.cos(a),1.40*math.sin(a),0),MV,seed=30+i)
    glass=[(1.02,.45),(1.14,.86),(1.06,1.45),(.70,2.08),(.15,2.70),(.70,3.32),(1.06,3.95),(1.14,4.56),(1.02,5.02)]
    lathe(glass,11,Matrix(),MX,seed=11,jit=.006,name='glass')
    lathe([(1.035,.45),(1.165,.86),(1.10,1.38),(.62,1.62),(0,1.86)],11,Matrix(),ML,seed=12,jit=.012,name='sand')
    lathe([(.10,2.60),(.175,2.72),(.725,3.32),(1.01,3.78),(.60,3.70),(0,3.60)],11,Matrix(),ML,seed=15,jit=.006,name='sand2')
def t_price():
    # a balance: goods on one side, their price on the other
    lathe([(1.35,0),(1.4,.14),(1.0,.30),(.32,.46),(.19,.7),(.16,4.3),(.28,4.4),(.28,4.72),(0,5.0)],10,Matrix(),MV,seed=4,jit=.01)
    t=6; B=T(0,0,4.42)@ry(t)
    plate([(-2.75,-.12),(0,-.24),(2.75,-.12),(2.75,.12),(0,.28),(-2.75,.12)],.26,.55,seed=8,m=ML,M=B@rx(90))
    for sx in(-1,1):
        p=(B@Vector((2.62*sx,0,0))); zp=p.z-2.45
        for k in range(3):
            a=math.radians(90+120*k); q=Vector((p.x+1.42*math.cos(a),1.42*math.sin(a),zp)); d=q-p; Mx=Matrix.Translation(p)@d.to_track_quat('Z','Y').to_matrix().to_4x4(); lathe([(.028,0),(.028,d.length)],5,Mx,ML,seed=k)
        lathe([(.55,-.42),(1.2,-.20),(1.58,.0),(1.50,.06),(1.15,-.10),(0,-.24)],14,T(p.x,0,zp),MV,seed=20+sx,jit=.008)
        if sx<0: boxf(1.25,1.25,1.12,T(p.x,0,zp+.44)@rz(28),ML,seed=70,s=.55); boxf(1.29,1.29,.10,T(p.x,0,zp+.46)@rz(28),MV,seed=77,s=.5)
        else:
            for k in range(6): lathe([(.66,0),(.69,.05),(.69,.18),(.66,.22)],13,T(p.x+(k%3)*.06-.06,0,zp-.14+.23*k)@rz(11*k),ML if k%2 else MV,seed=80+k)
def skin(rings,seed=1,jit=0,flip=.3,name='skin',caps=(True,True)):
    """Skin over a row of rings (lists of points of one length); every four-sided patch is cut into two triangles."""
    r=random.Random(seed); n=len(rings[0]); V=[Vector(p)+Vector([(r.random()-.5)*2*jit for _ in range(3)]) for ring in rings for p in ring]; F=[]
    for k in range(len(rings)-1):
        for i in range(n):
            j=(i+1)%n; a,b,c,d=k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i; s=(V[a]-V[c]).length<(V[b]-V[d]).length
            if r.random()<flip: s=not s
            F+=[(a,b,c),(a,c,d)] if s else [(a,b,d),(b,c,d)]
    return shell(V,F,seed,name,[[k*n+i for i in range(n)] for on,k in zip(caps,(0,len(rings)-1)) if on])
def shell(V,F,seed,name,caps=()):
    bm=bmesh.new(); vs=[bm.verts.new(v) for v in V]
    for f in F:
        if len({tuple(round(x,4) for x in V[i]) for i in f})<3: continue
        try: bm.faces.new([vs[i] for i in f])
        except ValueError: pass
    for ring in caps:
        c=bm.verts.new(sum((Vector(V[i]) for i in ring),Vector())/len(ring))
        for a,b in zip(ring,ring[1:]+ring[:1]):
            try: bm.faces.new((vs[a],vs[b],c))
            except ValueError: pass
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-4); bmesh.ops.dissolve_degenerate(bm,edges=bm.edges[:],dist=1e-4)
    return from_bm(bm,name,tone_mat(),seed,tri=False)
def tone_mat():
    """Material whose brightness is set facet by facet (attribute 'v'); black facets do not shine."""
    m=bpy.data.materials.get('tone')
    if m: return m
    m=bpy.data.materials.new('tone'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=.5
    a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name='v'; nt.links.new(a.outputs['Color'],b.inputs['Base Color'])
    q=nt.nodes.new('ShaderNodeMapRange'); q.inputs['From Max'].default_value=.12; q.inputs['To Max'].default_value=.3; nt.links.new(a.outputs['Fac'],q.inputs['Value']); nt.links.new(q.outputs['Result'],b.inputs['Specular IOR Level']); return m
def tone(o,base,vary,seed,foot=None):
    """A brightness for every facet: base, give or take vary. With foot=(low,high) the light runs out between these two heights."""
    r=random.Random(seed); q=[]
    for p in o.data.polygons:
        f=min(1,max(0,(p.center.z-foot[0])/(foot[1]-foot[0])))**2 if foot else 1
        q.append(max(.004,base*(1+(r.random()-.5)*2*vary)*f))
    o.data.attributes['v'].data.foreach_set('value',q); return o
def t_edge():
    # a unicorn: the rare one among the exports. Head and neck, set plane by plane; the foot of the neck melts into the night
    M=T(-.55,0,3.45)@rz(18); Q=M.to_3x3(); foot=(.35,2.35)
    a=math.radians(47); u=Vector((-math.cos(a),0,-math.sin(a))); v=Vector((-math.sin(a),0,math.cos(a))); y=Vector((0,1,0))
    H=lambda t,n,b: M@(u*t+v*n+y*b)               # t: from the poll to the lips, n: out of the face, b: to the side
    body=lambda o,s,k=1.0,vr=.30,f=None: tone(o,.62*k,vr,s,f)
    #      t    front   edge of the face (half width, n)  brow  cheek  edge of the jaw  jaw
    st=[(-.06,  .06, (.13,.03),  (.24,-.08), (.24,-.26), (.14,-.40), -.44),
        ( .24,  .27, (.20,.24),  (.38, .06), (.36,-.36), (.20,-.66), -.76),
        ( .56,  .37, (.25,.33),  (.47, .14), (.43,-.48), (.22,-.92), -1.03),
        ( .90,  .34, (.25,.31),  (.52, .13), (.43,-.55), (.22,-.97), -1.07),
        (1.26,  .25, (.18,.22),  (.38,-.02), (.35,-.47), (.17,-.82), -.90),
        (1.66,  .18, (.13,.155), (.29,-.05), (.26,-.35), (.13,-.58), -.64),
        (2.08,  .15, (.115,.125),(.23,-.05), (.22,-.24), (.13,-.40), -.44),
        (2.46,  .19, (.13,.155), (.29,-.01), (.25,-.19), (.13,-.29), -.31),
        (2.76,  .20, (.14,.16),  (.31, .00), (.27,-.18), (.13,-.29), -.31),
        (2.95,  .15, (.13,.11),  (.27,-.03), (.24,-.19), (.13,-.30), -.32),
        (3.07,  .06, (.10,.02),  (.20,-.07), (.19,-.19), (.11,-.28), -.30),
        (3.14, -.07, (.05,-.08), (.10,-.11), (.10,-.18), (.05,-.23), -.24)]
    R=[]
    for t,f,(w1,n1),(w2,n2),(w3,n3),(w4,n4),j in st:
        q=[(f,0),(n1,w1),(n2,w2),(n3,w3),(n4,w4),(j,0)]; off=[0,.05,-.05,.07,-.03,.03] if t<2.9 else [0]*6
        R.append([H(t+o,n,-w) for (n,w),o in zip(q,off)]+[H(t+o,n,w) for (n,w),o in list(zip(q,off))[4:0:-1]])
    head=body(skin(R,seed=11,jit=.012,name='head'),1); tree=BVHTree.FromPolygons([p.co for p in head.data.vertices],[tuple(p.vertices) for p in head.data.polygons])
    chin=[(1.86,(-.30,.18),(-.42,.15),(-.50,.06)),(2.20,(-.27,.19),(-.42,.15),(-.49,.06)),(2.52,(-.28,.20),(-.47,.16),(-.55,.06)),(2.74,(-.28,.18),(-.45,.14),(-.51,.05)),(2.90,(-.28,.12),(-.38,.09),(-.41,.03))]
    body(skin([[H(t,n,-w) for n,w in q]+[H(t,n,w) for n,w in q[::-1]] for t,*q in chin],seed=14,jit=.005,name='chin'),2,.9)
    # neck: a point of the crest, a point of the throat, half the width; rows get shorter towards the foot
    ne=[((.02,-.02),(-.02,-.62),.24),((.52,.02),(.16,-.98),.33),((1.02,-.24),(.24,-1.36),.38),((1.42,-.78),(.16,-1.80),.43),((1.68,-1.42),(-.02,-2.20),.49),((1.80,-1.96),(-.18,-2.50),.55),((1.90,-2.38),(-.32,-2.78),.60),((2.00,-2.78),(-.45,-3.05),.66),((2.12,-3.18),(-.58,-3.34),.73),((2.36,-4.1),(-.80,-4.2),.86)]
    N=[]; prof=[(0,.10),(.14,.62),(.42,1.0),(.70,.92),(.92,.52),(1.0,.12)]; P3=lambda q: Vector((q[0],0,q[1]))
    for k,(c,q,w) in enumerate(ne):
        c,q=P3(c),P3(q); dn=(P3(ne[min(k+1,len(ne)-1)][0])-P3(ne[max(k-1,0)][0])).normalized(); o=[(.13 if i%2 else -.13)*min(1,k/4) for i in range(6)]
        N.append([M@(c.lerp(q,s_)-y*w*e+dn*oo) for (s_,e),oo in zip(prof,o)]+[M@(c.lerp(q,s_)+y*w*e+dn*oo) for (s_,e),oo in list(zip(prof,o))[::-1]])
    body(skin(N,seed=21,jit=.03,name='neck'),3,f=foot)
    for sg in (-1,1):                               # ears
        base=H(.02,.08,.21*sg); up=(Q@(-u*.74+v*.58+y*.30*sg)).normalized(); fw=(Q@(u*.6+v*.5+y*.75*sg)).normalized(); side=up.cross(fw).normalized(); fw=side.cross(up).normalized()
        P=lambda l,s_,f: base+up*l*.84+side*s_+fw*f
        body(skin([[P(-.12,-.13,.03),P(-.12,0,-.13),P(-.12,.13,.03),P(-.12,0,.05)],[P(.32,-.19,.07),P(.34,0,-.13),P(.32,.19,.07),P(.34,0,-.03)],[P(.70,-.11,.03),P(.70,0,-.08),P(.70,.11,.03),P(.70,0,-.03)],[P(1,0,0)]*4],seed=31+sg,jit=.004,name='ear',flip=0),4+sg)
    # horn: one ridge that winds up to the point
    e=math.radians(60); K=Matrix.Translation(H(.48,.30,0))@(Q@Vector((-math.cos(e),0,math.sin(e)))).to_track_quat('Z','Y').to_matrix().to_4x4()
    Lh,R0,n,turns=2.5,.215,7,7; V=[];F=[]; tot=(turns+1)*n
    def pt(tau,k,i): z=min(Lh,(tau-1)*Lh/turns); r_=R0*max(0,1-z/Lh)**.88*k; th=2*math.pi*i/n; return K@Vector((r_*math.cos(th),r_*math.sin(th),z))
    for m in range(tot+1): V+=[pt(m/n,1.0,m),pt(m/n+.80,.74,m)]
    for m in range(tot):
        F+=[(2*m,2*m+2,2*m+3),(2*m,2*m+3,2*m+1)]
        if m+n+1<=tot: F+=[(2*m+1,2*m+3,2*(m+n+1)),(2*m+1,2*(m+n+1),2*(m+n))]
    tone(shell(V,F,41,'horn'),.80,.12,7)
    # mane: locks along a curve (four control points), thick at the root, pointed at the end
    def lock(P,w,th,seed,k=1.0,n=6):
        P=[Vector(q) for q in P]; B=lambda f:P[0]*(1-f)**3+P[1]*3*f*(1-f)**2+P[2]*3*f*f*(1-f)+P[3]*f**3; rings=[]
        for i in range(n+1):
            f=i/n; c=B(f); d=(B(min(1,f+.02))-B(max(0,f-.02))).normalized(); sd=Vector((-d.z,0,d.x)).normalized(); nn=d.cross(sd).normalized(); nn=nn if nn.y>0 else -nn; wd=w*(.62+1.8*f*(1-f))*(1-f**2.2); t_=th*(1-f**1.8)
            rings.append([M@c]*4 if i==n else [M@(c+sd*wd*.5),M@(c-nn*t_*.5+sd*wd*(.10 if i%2 else -.12)),M@(c-sd*wd*.5),M@(c+nn*t_*.5)])
        tone(skin(rings,seed=seed,jit=.016,name='lock'),.27*k,.48,seed,foot)
    for i,(P,w,th) in enumerate((                   # behind the crest, blown back
        (((.00,.02,.00),(.35,0,.46),(1.00,0,.34),(1.82,0,.42)),.42,.34),(((.36,0,-.02),(.90,0,.40),(1.62,0,.12),(2.38,0,-.12)),.48,.38),(((.70,0,-.10),(1.30,0,.16),(1.95,0,-.32),(2.58,0,-.88)),.52,.40),
        (((1.00,0,-.28),(1.62,0,-.12),(2.16,0,-.86),(2.74,0,-1.60)),.54,.42),(((1.24,0,-.58),(1.82,0,-.60),(2.14,0,-1.45),(2.50,0,-2.30)),.56,.44),(((1.42,0,-.95),(1.98,0,-1.15),(2.32,0,-2.00),(2.80,0,-2.80)),.58,.46),(((1.58,0,-1.40),(2.05,0,-1.75),(2.22,0,-2.60),(2.48,0,-3.40)),.60,.48))): lock(P,w,th,51+i)
    for i,(P,w,th) in enumerate((                   # over the near side of the neck
        (((.40,-.10,.04),(.72,-.48,-.10),(.92,-.58,-.75),(.66,-.40,-1.40)),.36,.20),(((.78,-.12,-.08),(1.16,-.55,-.30),(1.22,-.68,-1.05),(.90,-.49,-1.88)),.42,.22),
        (((1.12,-.12,-.36),(1.48,-.55,-.70),(1.50,-.74,-1.55),(1.14,-.60,-2.42)),.46,.24),(((1.42,-.12,-.86),(1.74,-.55,-1.30),(1.72,-.84,-2.15),(1.40,-.74,-3.02)),.50,.26))): lock(P,w,th,71+i,1.15)
    # eye between two lids, with a glint, and the nostril: laid on the surface of the head
    for sg in (-1,1):
        def on(t,n,lift): p,nn,_,_=tree.ray_cast(H(t,n,1.5*sg),Q@(y*-sg)); return p+(nn if nn.dot(Q@(y*sg))>0 else -nn)*lift
        def spot(at,pts): (t0,n0,rot)=at; c_,s_=math.cos(math.radians(rot)),math.sin(math.radians(rot)); return [on(t0+p*c_-q*s_,n0+p*s_+q*c_,l) for p,q,l in pts]
        def patch(at,pts,lift,mid,col,seed): P=spot(at,[(*p,lift) for p in pts])+[on(at[0],at[1],mid)]; m=len(pts); tone(obj('patch',P,[(i,(i+1)%m,m) for i in range(m)],tone_mat(),seed),col,.25,seed)
        def lid(at,outer,inner,lift,col,seed):
            P=spot(at,[(*p,-.01) for p in outer]+[(*p,lift) for p in inner]); k=len(outer); tone(obj('lid',P,[f for i in range(k-1) for f in ((i,i+1,k+i+1),(i,k+i+1,k+i))],tone_mat(),seed),col,.12,seed)
        E=(.93,-.01,20); top=[(-.18,-.01),(-.10,.095),(.04,.115),(.17,.0)]; low=[(-.18,-.01),(-.09,-.095),(.06,-.095),(.17,.0)]
        patch(E,top+low[2:0:-1],.012,.03,.018,81); tone(obj('glint',spot(E,[(.035,.085,.034),(.095,.045,.030),(.02,.030,.040)]),[(0,1,2)],tone_mat(),82),1.0,0,82)
        lid(E,[(-.28,-.03),(-.13,.18),(.06,.20),(.26,.0)],top,.045,.72,83); lid(E,[(-.28,-.03),(-.11,-.16),(.08,-.16),(.26,.0)],low,.028,.60,87)
        patch((2.80,.05,-50),[(-.09,.0),(-.03,.036),(.04,.04),(.08,.008),(.03,-.028),(-.03,-.024)],.01,.012,.03,85)
def limb(P,m,n=8,seed=1,jit=.012,up=(0,0,1),name='limb',cut=None):
    """A limb: rings along points (x, y, z, half height, half depth), with a blunt end; cut into facets."""
    C=[Vector(p[:3]) for p in P]; R=[]; r=random.Random(seed)
    for k,p in enumerate(P):
        d=(C[min(k+1,len(C)-1)]-C[max(k-1,0)]).normalized(); s=d.cross(Vector(up)).normalized(); u=s.cross(d).normalized(); tw=(.5 if k%2 else 0)
        R.append([C[k]+u*p[3]*math.sin(2*math.pi*(i+tw)/n)+s*p[4]*math.cos(2*math.pi*(i+tw)/n)+Vector([(r.random()-.5)*2*jit for _ in range(3)]) for i in range(n)])
    o=skin(R,seed=seed,jit=0,name=name)
    if cut is not None:                                # stands on the ground: nothing shows below it
        bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,cut),plane_no=(0,0,1),clear_inner=True); bm.to_mesh(o.data); bm.free()
    o.data.materials.clear(); o.data.materials.append(m); rr=random.Random(seed+900)
    o.data.attributes['v'].data.foreach_set('value',[rr.random() for _ in o.data.polygons]); return o
def t_handshake():
    # two hands that meet, and rays over them. Near hand light, far hand violet, so that each can be told from the other
    A=mat('hand',.66,rough=.5,spec=.3,vary=.30); B=MV
    def finger(q,r_,m,seed,up=(0,0,1)): (a,b,c)=q; l=lambda p,o,t: tuple(p[i]+(o[i]-p[i])*t for i in range(3)); limb([(*a,r_,r_),(*l(a,b,.55),r_*.94,r_*.94),(*b,r_*1.06,r_*1.06),(*l(b,c,.6),r_*.92,r_*.92),(*c,r_*.74,r_*.74),(*(c[i]+(c[i]-b[i])*.13 for i in range(3)),r_*.34,r_*.34)],m,7,seed,.008,up)
    for sg,m,y in ((-1,A,-.12),(1,B,.22)):           # sleeve, cuff, hand
        limb([(sg*5.0,y,-1.1,1.12,1.0),(sg*4.55,y,-.25,1.08,.96),(sg*4.05,y,.52,1.03,.92),(sg*3.52,y,1.25,.98,.88),(sg*3.0,y,1.84,.90,.80)],MV if sg<0 else MX,10,5+sg,.03,cut=0)
        limb([(sg*3.10,y,1.78,.98,.86),(sg*3.02,y,1.84,1.02,.90),(sg*2.74,y,2.04,1.0,.88),(sg*2.68,y,2.09,.84,.74)],ML,10,15+sg,.01)
        limb([(sg*2.9,y,1.92,.60,.44),(sg*2.35,y,2.20,.60,.42),(sg*1.75,y,2.44,.80,.42),(sg*1.05,y,2.64,.94,.40),(sg*.38,y,2.74,.90,.36),(sg*.10,y,2.76,.76,.26)],m,10,25+sg,.03)
    for i,q in enumerate((((-.20,-.28,3.26),(.92,-.52,3.16),(1.78,-.44,2.62)),((-.12,-.32,2.86),(.98,-.58,2.66),(1.74,-.48,2.06)),((-.18,-.32,2.44),(.82,-.56,2.18),(1.46,-.46,1.62)),((-.34,-.28,2.06),(.52,-.50,1.76),(1.02,-.42,1.30)))): finger(q,(.27,.27,.25,.22)[i],A,40+i)
    for i,x in enumerate((-.52,-.98,-1.42,-1.84)): finger(((x+.34,.10,1.46),(x+.10,-.60,1.66),(x-.20,-.64,2.36-.06*i)),(.235,.235,.225,.20)[i],B,50+i,(1,0,0))
    finger(((-1.55,-.02,2.95),(-.62,.02,3.62),(.34,.30,3.72)),.27,A,60)
    finger(((1.45,.05,3.0),(.52,-.34,3.66),(-.52,-.72,3.10)),.30,B,61)
    for i in range(7):
        a=18+24*i; ra,rb=2.05,(3.15 if i%2 else 3.55); w0,w1=.085,.15
        plate([(ra,-w0),(rb,-w1),(rb,w1),(ra,w0)],.16,.55,seed=70+i,m=ML,M=T(0,.1,2.55)@rx(90)@rz(a))
THINGS={k[2:]:v for k,v in list(globals().items()) if k.startswith('t_')}
FRAME={'handshake':(0,3.0),'hour':(0,2.74),'about':(0,2.7),'lost':(1.0,2.45),'report':(.2,1.8),'data':(0,2.5),'events':(0,1.0),'careers':(0,2.6),'tools':(0,float(os.environ.get('FZ','3.15'))),'podcast':(0,2.85),'blog':(.6,2.3),'price':(0,2.45),'edge':(0,3.05),'dram':(0,1.95),'industry':(.35,1.75)}
if __name__=='__main__':
    name,mode,w,h,spp=sys.argv[1],sys.argv[2],*map(int,sys.argv[3:6]); s=reset(w,h,spp); mats()
    if name=='handshake': os.environ.setdefault('RIDGE','.02')      # low hills, so that the rays stand clear
    THINGS[name](); ground(seed={'handshake':18,'about':12,'report':4,'data':21,'events':9,'careers':16,'tools':27,'lost':12,'podcast':33,'blog':6,'price':41,'edge':30,'dram':52,'industry':24,'hour':16}.get(name,7)); std_lights(key=float(os.environ.get('KEY','3.4')),fill=float(os.environ.get('FILL','.55')))
    x,z=FRAME[name]
    if name=='edge': sun((.35,.9,.12),.6,.1)      # a little light from the front, for the muzzle
    elev=float(os.environ.get('EL',{'events':'36','edge':'11'}.get(name,'13'))); D_=26; tz=z*.92
    # the chairs and the horn need a little more room in the 4:3 picture, or phones and the menu cut them off
    lens=float(os.environ.get('LENS',({'handshake':'80','careers':'84','events':'85','edge':'108'}.get(name) if mode=='tile' else None) or {'handshake':'88','events':'92','careers':'96','tools':'88','price':'100','blog':'98','data':'104','about':'93','lost':'92','report':'96','edge':'112','dram':'104','industry':'112','hour':'96'}.get(name,'100')))
    if mode=='tile': cam((x+0,-D_*math.cos(math.radians(elev)),tz+D_*math.sin(math.radians(elev))),(x,0,tz),lens=lens)
    else:   # band, 24:7, anchored to the middle of the page: the thing stands 17% right of the middle, clear of the menu above it
        c=cam((x,-D_*math.cos(math.radians(elev)),tz+D_*math.sin(math.radians(elev))),(x,0,tz),lens=lens*float(os.environ.get('SCALE',{'edge':'.92','handshake':'.80'}.get(name,'.80'))),shift=(float(os.environ.get('SX',{'handshake':'-.185'}.get(name,'-.17'))),float(os.environ.get('SY','.022')))); c.data.sensor_width=36*w/h/1.3333
    t=time.time(); a=render(f'{name}-{mode}')
    q=np.linspace(0,1,w); sm=lambda a,b: (lambda t:t*t*(3-2*t))(np.clip((q-a)/(b-a),0,1))
    g_=(.20+.80*sm(.26,.56))*sm(0,.12)*(1-sm(.90,1))      # darker under the text, and gone at both ends
    grade(a,mask=np.repeat(g_[None,:],h,0) if mode=='band' else None).save(OUT+f'{name}-{mode}.png'); print(name,mode,'render',round(time.time()-t,1),'s')
