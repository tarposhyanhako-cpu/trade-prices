import numpy as np, sys
from scipy.spatial import Delaunay
rng=np.random.default_rng(7)
W,H=int(sys.argv[1]),int(sys.argv[2]); out=sys.argv[3]
def noise(x,y):
    v=0
    for k,(a,b,c) in enumerate([(3.1,2.3,.5),(6.7,5.1,1.3),(13.,11.,2.1),(27.,23.,.7)]):
        v+=np.abs(np.sin(a*x+c+np.sin(b*y)))*0.5**k
    return v
def h(x,y):
    peaks=[(0.15,0.55,0.95,0.95),(-0.45,0.8,0.55,0.75),(0.75,0.9,0.5,0.7),(-1.0,1.15,0.38,0.7),(1.15,1.25,0.35,0.6),(-0.1,1.35,0.3,0.6)]
    z=0
    for px,py,ph,r in peaks:
        d=np.sqrt((x-px)**2+((y-py)*1.25)**2)
        ang=np.arctan2((y-py),(x-px))
        arms=0.62+0.38*np.abs(np.cos(2.5*ang+px*7))   # ridges running down from each summit
        z=np.maximum(z,ph*np.clip(1-d/(r*arms),0,None)**1.35)
    d0=np.sqrt((x-0.15)**2+((y-0.55)*1.25)**2); z=z+0.28*np.clip(1-d0/0.32,0,None)**1.6
    return z*(0.86+0.14*noise(x,y)/1.6)
n=1100
pts=np.c_[rng.uniform(-1.4,1.4,n),rng.uniform(0.0,1.7,n)]
# denser near peaks
extra=np.c_[rng.normal(0.15,0.3,700),rng.normal(0.6,0.28,700)]
pts=np.r_[pts,extra]
pts=pts[(pts[:,1]>=0)&(pts[:,1]<=1.7)]
tri=Delaunay(pts)
z=h(pts[:,0],pts[:,1])
def proj(x,y,zz):
    s=1/(0.55+0.55*y)            # perspective, y = distance
    X=W/2+x*s*W*0.42
    Y=H*0.93-zz*s*H*0.62+(-y)*s*H*0.06-(1-s)*H*0.02
    return X,Y,s
X,Y,S=proj(pts[:,0],pts[:,1],z)
L=np.array([-0.75,0.25,0.6]);L/=np.linalg.norm(L)
cols=[(0,(8,16,74)),(0.35,(22,52,170)),(0.6,(40,110,220)),(0.8,(88,190,205)),(1,(214,236,255))]
def cmap(t):
    t=min(max(t,0),1)
    for (a,ca),(b,cb) in zip(cols,cols[1:]):
        if t<=b:
            u=(t-a)/(b-a);return tuple(int(ca[i]+(cb[i]-ca[i])*u) for i in range(3))
polys=[]
for t in tri.simplices:
    P=np.c_[pts[t,0],pts[t,1],z[t]]
    nrm=np.cross(P[1]-P[0],P[2]-P[0]);nrm/=np.linalg.norm(nrm)
    if nrm[2]<0:nrm=-nrm
    lam=max(0,nrm@L); rim=max(0,nrm@np.array([0.8,0.3,0.5])/1.0)
    hz=P[:,2].mean(); depth=P[:,1].mean()
    if hz<0.03:
        c=(12,26,105)
    else:
        base=np.array([10,22,95])+np.array([20,50,150])*min(1,0.3+hz)
        key=np.array([150,225,235]) if hz<0.55 else np.array([215,238,255])
        c=base*(1-lam**1.6)+key*lam**1.6
        c=c+np.array([35,45,140])*rim**3*0.35
        fog=min(1,depth/1.8)*0.45
        c=c*(1-fog)+np.array([40,80,210])*fog
        c=tuple(int(min(255,v)) for v in c)
    polys.append((-depth,[(X[i],Y[i]) for i in t],c))
polys.sort(key=lambda p:p[0])
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
 '<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#050B4A"/><stop offset=".6" stop-color="#1636B8"/><stop offset="1" stop-color="#2F5BE6"/></linearGradient></defs>',
 f'<rect width="{W}" height="{H}" fill="url(#sky)"/>']
for _,pp,c in polys:
    d=" ".join(f"{x:.1f},{y:.1f}" for x,y in pp)
    svg.append(f'<polygon points="{d}" fill="rgb{c}" stroke="rgb{c}" stroke-width="0.6"/>')
# ground plane
svg.append(f'<rect y="{H*0.93:.0f}" width="{W}" height="{H*0.07+2:.0f}" fill="rgb(10,22,96)"/>')
svg.append('</svg>')
open(out,'w').write("\n".join(svg))
