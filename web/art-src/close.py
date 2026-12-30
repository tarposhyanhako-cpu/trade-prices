"""The violet block at the end of the home page: the same low hills, in violet on violet."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from things import *
w,h=1800,560; s=reset(w,h,32); mats()
os.environ['RIDGE']='.6'
o=ground(seed=51,ridge=.55,front=-15,n=1500); n=len(o.data.polygons); r=random.Random(5)
o.data.attributes['v'].data.foreach_set('value',[.35+.5*r.random() for _ in range(n)])
std_lights(3.2,.6); el=11; c=cam((0,-26*math.cos(math.radians(el)),1.6+26*math.sin(math.radians(el))),(0,0,1.6),lens=70,shift=(0,-.06))
a=render('close')
V_=(0x8A,0x2B,0xE2); ramp=[(0,(0x5C,0x17,0x9C)),(.25,(0x66,0x1A,0xAE)),(.45,(0x78,0x22,0xC8)),(.62,(0x86,0x2A,0xDC)),(.8,(0x93,0x3A,0xEA)),(1,(0x9C,0x4A,0xEE))]
x=np.linspace(0,1,w); m=np.clip((x-.24)/.45,0,1); m=m*m*(3-2*m); y=np.linspace(0,1,h)[:,None]; mm=m[None,:]*np.ones((h,1))
grade(a,ramp=ramp,bg=V_,mask=mm).save(OUT+'close.png'); print('ok')
