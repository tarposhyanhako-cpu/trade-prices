"""Mount Ararat as a low-poly mesh from open elevation data (Terrain Tiles on AWS), seen from the Ararat plain to the north-east."""
import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from facets import *
import time
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import Delaunay
W,H,SPP=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]); NAME=sys.argv[4]
d=np.load(HERE+'/out/elevation.npz'); Z=d['H'].astype('float64'); x0,y0,z=int(d['x0']),int(d['y0']),int(d['Z'])
MPP=156543.03392*math.cos(math.radians(39.7))/2**z      # metres per pixel at this latitude
def px(lon,lat):
    r=math.radians(lat); return ((lon+180)/360*2**z-x0)*256,((1-math.asinh(math.tan(r))/math.pi)/2*2**z-y0)*256
A=px(44.2983,39.7019); B=px(44.4128,39.6497); 
def m(p): return np.array([(p[0]-A[0])*MPP/1000,-(p[1]-A[1])*MPP/1000])     # km, x east, y north, Great Ararat at 0,0
eye_ll=(44.62,40.02) if len(sys.argv)<6 else tuple(map(float,sys.argv[5].split(',')))
E_=m(px(*eye_ll)); mid=(m(A)+m(B)*1.0)/2; vd=(m(A)*.55+m(B)*.45)-E_; vd/=np.linalg.norm(vd); rt=np.array([vd[1],-vd[0]])
print('eye km',E_,'little',m(B))
Zs=gaussian_filter(Z,1.6)
def height(x,y):                       # km east/north -> km height
    return map_coordinates(Zs,[(-y*1000/MPP+A[1]),(x*1000/MPP+A[0])],order=1,mode='nearest')/1000
# adaptive points: dense where the mountain bends, sparse on the plain
r=np.random.default_rng(11)
curv=np.abs(gaussian_filter(Z,3)-gaussian_filter(Z,9)); 
def sample(n,dmin):
    """Uneven Poisson points: dense where the mountain bends, sparse on the plain. Grid hash keeps it fast."""
    k=120000; u=r.uniform(-46,46,k); v=r.uniform(-30,24,k); c=(m(A)*.5+m(B)*.5); Q=c+rt*u[:,None]+vd*v[:,None]
    ix=(Q[:,0]*1000/MPP+A[0]).astype(int); iy=(-Q[:,1]*1000/MPP+A[1]).astype(int)
    ok=(ix>=0)&(ix<Z.shape[1])&(iy>=0)&(iy<Z.shape[0]); Q,ix,iy=Q[ok],ix[ok],iy[ok]
    w=np.minimum(1,.08+curv[iy,ix]/70+np.maximum(0,Z[iy,ix]-1500)/5200); keep=r.random(len(Q))<w; Q,w=Q[keep],w[keep]
    cell=dmin*1.9; G_={}; P=[]
    for q,wi in zip(Q,w):
        dm=dmin*(1.9-1.25*wi); gx,gy=int(q[0]//cell),int(q[1]//cell)
        if any((q[0]-p[0])**2+(q[1]-p[1])**2<dm*dm for i in(-1,0,1) for j in(-1,0,1) for p in G_.get((gx+i,gy+j),())): continue
        G_.setdefault((gx,gy),[]).append(q); P.append(q)
        if len(P)>=n: break
    return np.array(P)
t=time.time(); P=sample(int(os.environ.get('N','1500')),float(os.environ.get('DM','1.15'))); 
P=np.vstack([P,[m(A)],[m(B)]]); print(len(P),'pts',round(time.time()-t,1),'s')
h=height(P[:,0],P[:,1]); tri=Delaunay(P).simplices
base=.85; VEX=float(os.environ.get('VEX','1.42'))                                # vertical exaggeration, as painters of Ararat do
V3=np.c_[P,(np.maximum(h,base)-base)*VEX]
V3[:,2]+=0
s=reset(W,H,SPP)
gm=bpy.data.materials.new('m'); gm.use_nodes=True; nt=gm.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=.7; b.inputs['Specular IOR Level'].default_value=.1
at=nt.nodes.new('ShaderNodeAttribute'); at.attribute_name='v'; nt.links.new(at.outputs['Color'],b.inputs['Base Color'])
F=[tuple(int(i) for i in f) for f in tri]; o=obj('ararat',V3,F,gm,seed=5)
fh=np.array([h[list(f)].mean() for f in F]); rr=np.random.default_rng(4).random(len(F))
# tone by height: dark plain, violet slopes, white snow line above about 4 km (3.4 on the small peak's tip)
alb=np.interp(fh+(rr-.5)*.35,[.85,1.1,1.7,2.6,3.6,4.1,4.6],[.0,.02,.105,.25,.44,.80,.95])*(1+(rr-.5)*.5)
o.data.attributes['v'].data.foreach_set('value',np.clip(alb,0,1).astype('float32'))
bpy.ops.object.select_all(action='DESELECT')
# light relative to the view: from the left and slightly behind the viewer
def rel(a,b,c): v=rt*a+vd*b; return (v[0],v[1],c)
L_=[float(q) for q in os.environ.get('SUN','.90,.05,-.34,4.6').split(',')]; sun(rel(*L_[:3]),L_[3],.01); sun(rel(-.8,.55,-.30),float(os.environ.get('FILL','.5')),.2)
eye=E_-vd*float(os.environ.get('BACK','18')); ez=float(os.environ.get('EZ','1.35')); 
look=(m(A)*.5+m(B)*.5)+rt*float(os.environ.get('PAN','-5.5'))
c=cam((eye[0],eye[1],ez),(look[0],look[1],ez),lens=float(os.environ.get('LENS','50')),shift=(0,float(os.environ.get('SY','.02'))))
c.data.sensor_width=36
t=time.time(); a=render(NAME); print('render',round(time.time()-t,1),'s')
np.save(OUT+NAME+'.npy',a.astype('float16'))
grade(a,gain=float(os.environ.get('GAIN','.9'))).save(OUT+NAME+'.png')
