import numpy as np, sys
from scipy.spatial import Delaunay
W,H=int(sys.argv[1]),int(sys.argv[2]); out=sys.argv[3]
rng=np.random.default_rng(5)
sx=W/1600; sy=H/1000
G=H*0.94; sy=sy*1.25
def masis(x):
    u=np.clip(np.abs(x-1000*sx)/(700*sx),0,1); return G-560*sy*(1-u**1.5)**1.8
def sis(x):
    u=np.clip(np.abs(x-420*sx)/(340*sx),0,1); return G-350*sy*(1-u)**1.15
def hills(x): return G-60*sy-25*sy*np.sin(x/(90*sx))-15*sy*np.sin(x/(37*sx)+1)
def top(x): return np.minimum(np.minimum(masis(x),sis(x)),hills(x))
# points: edge + interior
xs=np.linspace(-20*sx,W+20*sx,90)
edge=np.c_[xs,top(xs)]
n=650
px=rng.uniform(-20*sx,W+20*sx,n); py=rng.uniform(150*sy,G,n)
inside=py>top(px)+2
pts=np.r_[edge,np.c_[px[inside],py[inside]],np.c_[np.linspace(-20*sx,W+20*sx,40),np.full(40,G)]]
tri=Delaunay(pts)
def which(x,y):
    return 'm' if masis(x)<=sis(x) else 's'
def zof(x,y):
    pk=np.where(masis(x)<=sis(x),1000*sx,420*sx); hw=np.where(masis(x)<=sis(x),700*sx,340*sx)
    return (hw-np.abs(x-pk))*0.9+(y-top(x))*0.25
Z=zof(pts[:,0],pts[:,1])+rng.normal(0,13*sx,len(pts))
L=np.array([-0.8,-0.3,0.45]);L/=np.linalg.norm(L)
polys=[]
for t in tri.simplices:
    P=pts[t]; cx,cy=P.mean(0)
    if cy<top(cx)-1: continue
    A=np.c_[P,Z[t]]
    nrm=np.cross(A[1]-A[0],A[2]-A[0]); nrm/=np.linalg.norm(nrm)
    if nrm[2]<0:nrm=-nrm
    lam=max(0,nrm@L)
    rel=(G-cy)/(560*sy)
    if masis(cx)<=sis(cx): snow = cy < masis(cx)+ (G-masis(cx))*(0.40+0.08*np.sin(cx/(41*sx))) and rel>0.36
    else: snow = cy < sis(cx)+ (G-sis(cx))*0.35 and rel>0.32
    if cy>G-70*sy and not snow:
        base=np.array([14,32,120])
    else:
        base=np.array([14,34,130])+np.array([30,60,150])*min(1,rel)
    key=np.array([95,165,255])
    c=base*(1-lam**1.8)+key*lam**1.8*(0.55+0.35*min(1,rel))
    if snow: c=np.array([90,130,230])*(1-lam**1.3)+np.array([225,238,255])*lam**1.3
    polys.append(([tuple(p) for p in P],tuple(int(min(255,v)) for v in c)))
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
 '<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#050B4A"/><stop offset=".65" stop-color="#1636B8"/><stop offset="1" stop-color="#2F5BE6"/></linearGradient></defs>',
 f'<rect width="{W}" height="{H}" fill="url(#sky)"/>']
for pp,c in polys:
    d=" ".join(f"{x:.1f},{y:.1f}" for x,y in pp)
    svg.append(f'<polygon points="{d}" fill="rgb{c}" stroke="rgb{c}" stroke-width="0.7"/>')
svg.append(f'<rect y="{G:.0f}" width="{W}" height="{H-G+2:.0f}" fill="rgb(10,22,96)"/>')
svg.append('</svg>')
open(out,'w').write("\n".join(svg))
