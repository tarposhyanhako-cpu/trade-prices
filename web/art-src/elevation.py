"""Heights around Mount Ararat from the open Terrain Tiles collection (SRTM, courtesy of the U.S. Geological Survey). Writes out/elevation.npz."""
import os,math,urllib.request,concurrent.futures as cf,io,numpy as np
from PIL import Image
Z=11
def tx(lon): return (lon+180)/360*2**Z
def ty(lat): r=math.radians(lat); return (1-math.asinh(math.tan(r))/math.pi)/2*2**Z
x0,x1=int(tx(43.75)),int(tx(44.95)); y0,y1=int(ty(40.05)),int(ty(39.35))
print(x0,x1,y0,y1)
def g(a):
    x,y=a
    b=urllib.request.urlopen(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png',timeout=40).read()
    im=np.asarray(Image.open(io.BytesIO(b)).convert('RGB')).astype('float64')
    return a,im[...,0]*256+im[...,1]+im[...,2]/256-32768
T=[(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)]
H=np.zeros(((y1-y0+1)*256,(x1-x0+1)*256))
with cf.ThreadPoolExecutor(8) as ex:
    for (x,y),h in ex.map(g,T): H[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=h
HERE=os.path.dirname(os.path.abspath(__file__)); os.makedirs(HERE+'/out',exist_ok=True)
np.savez(HERE+'/out/elevation.npz',H=H.astype('float32'),x0=x0,y0=y0,Z=Z)
i=np.unravel_index(H.argmax(),H.shape); print(H.shape,H.max(),i)
def lonlat(px,py): X=(x0+px/256)/2**Z*360-180; n=math.pi*(1-2*(y0+py/256)/2**Z); return X,math.degrees(math.atan(math.sinh(n)))
print(lonlat(i[1],i[0]))
