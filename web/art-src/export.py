"""Renders in out/ -> the pictures in web/assets/art. python export.py [names]; without names it takes everything in out/.
Three renders have another name on the site: handshake is `support`, data (the eight stones) is `output`, abacus is `data`."""
import sys,os; HERE=os.path.dirname(os.path.abspath(__file__))
import numpy as np
from PIL import Image
O=HERE+'/out/'; A=HERE+'/../assets/art/'; G=np.array([0x16]*3,float)
os.makedirs(A,exist_ok=True)
def save(im,name,q=95): im.save(A+name,'WEBP',quality=q,method=6)
sz={}
def ss(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
only=set(sys.argv[1:])
if not only or 'hero' in only:
    im=Image.open(O+'hero.png').convert('RGB'); a=np.asarray(im).astype('float32'); h,w=a.shape[:2]
    x=np.linspace(0,1,w)[None,:]; y=np.linspace(0,1,h)[:,None]
    m=(.0+1.0*ss(x,-.02,.34))*(1-ss(y,.80,1.0)*.92)            # the plain melts into the graphite on the left and at the foot
    b=G+(a-G)*m[...,None]; im=Image.fromarray(np.clip(b+.5,0,255).astype('uint8'))
    for W in (3200,2000,1400): save(im if W==w else im.resize((W,round(h*W/w)),Image.LANCZOS),f'ararat-{W}.webp')
    # phone: both peaks, cut from the middle of the scene
    ph=Image.fromarray(np.clip(G+(a-G)*((1-ss(y,.82,1.0)*.95)*ss(x,.27,.40))[...,None]+.5,0,255).astype('uint8')).crop((1010,h-1200,3000-0,h)); 
    ph=ph.crop((0,ph.height-round(ph.width*.60),ph.width,ph.height)).resize((1200,720),Image.LANCZOS); save(ph,'ararat-phone.webp')
for f in sorted(os.listdir(O)):
    if not f.endswith(('-band.png','-tile.png')): continue
    n=f[:-4]; im=Image.open(O+f).convert('RGB')
    if only and n.split('-')[0] not in only: continue
    if n.endswith('band'):
        if im.width<2880: continue
        sz_=(2880,1920)
    else:
        if im.width<1200: continue
        sz_=(1200,640)
    k,part=n.split('-'); n={'handshake':'support','data':'output','abacus':'data'}.get(k,k)+'-'+part
    for W in sz_: save(im if W==im.width else im.resize((W,round(im.height*W/im.width)),Image.LANCZOS),f'{n}-{W}.webp',95 if n.endswith('band') else 92)
    sz[n]=os.path.getsize(A+f'{n}-{sz_[0]}.webp')//1024
for n in ('gov','biz','res','don','med'):   # the audience pictures are square
    if (not only or n in only) and os.path.exists(O+n+'-sq.png'): save(Image.open(O+n+'-sq.png').convert('RGB'),f'audience-{n}.webp',92)
if (not only or 'close' in only) and os.path.exists(O+'close.png'): save(Image.open(O+'close.png').convert('RGB'),'close.webp')
print(sz); 
b=np.asarray(Image.open(A+'ararat-2000.webp').convert('RGB')); print('bg',b[3,3],b[200,300],[os.path.getsize(A+f'ararat-{W}.webp')//1024 for W in(3200,2000,1400,'phone')])
