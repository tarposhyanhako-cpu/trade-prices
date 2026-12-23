"""Jigyar's five audience pictures in the palette: graphite ground, violet in the shade, ice in the light; the object in the middle of the frame."""
import os; import numpy as np
from PIL import Image
G,V,I=(0x16,)*3,(0x8A,0x2B,0xE2),(0xF4,0xF6,0xFC); HERE=os.path.dirname(os.path.abspath(__file__)); src=HERE+'/original/'; out=HERE+'/../assets/art/'
stops=[(0,G),(54,G),(76,(0x3B,0x1C,0x5A)),(95,V),(140,(0xC7,0x9B,0xF5)),(190,I),(255,I)]; X=[s[0] for s in stops]
def gm(im):
    g=np.asarray(im.convert('L')); return np.dstack([np.interp(np.arange(256),X,[s[1][c] for s in stops]).astype('uint8')[g] for c in range(3)])
for n in ('gov','biz','res','don','med'):
    im=Image.open(src+f'audience-{n}.jpg').convert('RGB'); o=gm(im)
    if n=='gov':   # the flag keeps its own colours: a small patch is set back in
        o[352:410,672:738]=np.asarray(Image.open(src+'flag.png').convert('RGB'))
    far=(np.abs(o.astype(int)-22).max(-1)>60); ys=np.where(far.sum(1)>o.shape[1]*.004)[0]; mid=(ys[0]+ys[-1])/2; h=o.shape[0]; d=int(round(mid-h*.515))
    q=np.empty_like(o); q[:]=22
    if d>0: q[:h-d]=o[d:]
    else: q[-d:]=o[:h+d]
    print(n,o.shape,'object',ys[0],ys[-1],'moved up',d,'last rows',np.abs(o[-3:].astype(int)-22).max()); r=Image.fromarray(q); r=r if r.width<=1200 else r.resize((1200,round(r.height*1200/r.width)),Image.LANCZOS); r.save(out+f'audience-{n}.webp',quality=92,method=6)
