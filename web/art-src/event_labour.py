"""The picture of the event on labour productivity: a clock with twelve hours. Each hour is one year, 2013-2024, and its height
follows what an hour of work produced in Armenia (data/productivity/productivity.csv, gdp_per_hour_ppp; the base is cut off, so the
steps are steeper than in the data). Usage: event_labour.py [spp]  ->  out/labour-clock.png and out/labour-clock.json (where points land)"""
import sys,json; import things; from things import *
from bpy_extras.object_utils import world_to_camera_view as wcv
W,H_=1800,1600; s=reset(W,H_,int((sys.argv+['32'])[1])); mats(); MV,MX,ML=things.MV,things.MX,things.ML
d={int(r['year']):float(r['value']) for r in csv.DictReader(open(HERE+'/../../data/productivity/productivity.csv')) if r['iso3']=='ARM' and r['variable']=='gdp_per_hour_ppp' and r['value'] not in('','NA')}
ys=sorted(d)[-12:]; h=[(d[y]-14)*.27 for y in ys]; print(list(zip(ys,[round(d[y],1) for y in ys])))
def cw(R,a,z=0): t=math.radians(90-a); return Vector((R*math.cos(t),R*math.sin(t),z))      # a = degrees clockwise from twelve
r0,r1=1.62,3.55
tone=[mat(f'y{i}',v,rough=.5,spec=.3,vary=.30) for i,v in enumerate(np.geomspace(.10,.60,11))]+[ML]
def wedge(i):
    a0,a1=i*30+1.6,(i+1)*30-1.6; r=random.Random(40+i); k=3; V=[];F=[]; top=h[i]
    C=[cw(r0,a0),cw(r1,a0)]+[cw(r1,a0+(a1-a0)*j/k) for j in range(1,k)]+[cw(r1,a1),cw(r0,a1)]; n=len(C); mid=sum(C,Vector())/n
    zs=[0,top*.5,top-.10,top]; rows=[]
    for q,z in enumerate(zs):
        rows.append([]) 
        for c in C:
            p=c.lerp(mid,.055) if q==3 else c.copy(); p=p+Vector(((r.random()-.5)*.07,(r.random()-.5)*.07,0))*(q==1); p.z=z+((r.random()-.5)*.25*top if q==1 else (r.random()-.5)*.05*(q==3)); rows[-1].append(len(V)); V.append(p)
    for q in range(3):
        for j in range(n):
            a,b=rows[q][j],rows[q][(j+1)%n]; c,e=rows[q+1][j],rows[q+1][(j+1)%n]; F+=[(a,b,e),(a,e,c)] if (q+j)%2 else [(a,b,c),(b,e,c)]
    V.append(mid.lerp(cw((r0+r1)/2+.2,(a0+a1)/2),.6)+Vector((0,0,top+.07))); F+=[(rows[3][j],rows[3][(j+1)%n],len(V)-1) for j in range(n)]
    o=obj('w',V,F,tone[i],60+i); bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
for i in range(12): wedge(i)
# the face under the years, its rim, the hub and the two hands
plate(circle(3.78,60),.10,.85,seed=5,m=mat('face',.035,rough=.7,spec=.1,vary=.7),M=T(0,0,-.07)); plate(circle(3.98,60),.24,.5,holes=(circle(3.78,60),),seed=6,m=MX,M=T(0,0,-.05))
def hand(a,L,w,z,m,seed): plate([(-w*.5,-.34),(w*.5,-.34),(w*.62,L*.62),(0,L),(-w*.62,L*.62)],.10,.42,seed=seed,m=m,M=T(0,0,z)@rz(-a))
zc=1.05
lathe([(.34,0),(.30,.5),(.24,zc),(.0,zc+.02)],8,m=MV,seed=3,jit=.02); hand(330,1.05,.24,zc+.08,ML,8); hand(62,1.42,.17,zc+.22,ML,9); lathe([(.17,zc),(.17,zc+.36),(0,zc+.42)],8,m=MV,seed=4)
std_lights(key=3.6,fill=1.0); EL=math.radians(54); Dd=40; c=cam((0,-Dd*math.cos(EL),Dd*math.sin(EL)),(0,0,.45),ortho=11.6)
a=render('labour-clock'); grade(a).save(OUT+'labour-clock.png'); al=Image.fromarray((np.clip(a[...,3],0,1)*255).astype('uint8')); al.save(OUT+'labour-clock-alpha.png')
bpy.context.view_layer.update(); P=lambda v:(lambda q:[round(q.x*W,1),round((1-q.y)*H_,1)])(wcv(s,c,Vector(v)))
json.dump({'w':W,'h':H_,'years':ys,'tops':[P(cw(3.0,i*30+15,h[i]+.05)) for i in range(12)],
  'rings':{str(R):[P(cw(R,a*1.0)) for a in range(360)] for R in (4.15,4.3,4.5,4.62,4.95,5.4)}},open(OUT+'labour-clock.json','w'))
