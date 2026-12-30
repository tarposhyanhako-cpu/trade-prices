"""Logo PNGs, touch icons and the link-preview picture, drawn by the browser from the site's own mark and fonts."""
import os,sys
from playwright.sync_api import sync_playwright
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','')
RING='<path d="M50.57,18.64 A24,24 0 1 1 28.95,7.02" fill="none" stroke="%s" stroke-width="%s"/><path d="M30.74,29.58 L32.41,2.28 A27.35,27.35 0 0 1 52.14,12.56 Z" fill="%s"/>'
def svg(px,ring,wedge,sw=5.5): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 60 60" width="{px}" height="{px}">'+RING%(ring,sw,wedge)+'</svg>'
FONT=f'<style>@font-face{{font-family:N;src:url(file://{A}fonts/newsreader-display-latin.woff2);font-weight:400 600}}@font-face{{font-family:I;src:url(file://{A}fonts/inter-latin-wght-normal.woff2);font-weight:100 900}}*{{margin:0;box-sizing:border-box}}</style>'
with sync_playwright() as p:
    b=p.chromium.launch(args=['--no-sandbox','--allow-file-access-from-files'])
    def shot(w,h,html,out,**k):
        open(A+'../art-src/out/_i.html','w').write('<!doctype html>'+FONT+html); pg=b.new_page(viewport={'width':w,'height':h}); pg.goto('file://'+os.path.abspath(A+'../art-src/out/_i.html')); pg.wait_for_timeout(250); pg.screenshot(path=out,**k); pg.close()
    shot(1024,1024,f'<body style="background:#fff;display:grid;place-items:center;height:1024px">{svg(760,"#161616","#8A2BE2")}</body>',A+'logo-1024.png')
    shot(180,180,f'<body style="background:#161616;display:grid;place-items:center;height:180px">{svg(124,"#fff","#C79BF5",6)}</body>',A+'icon-180.png')
    shot(48,48,f'<body style="background:transparent">{svg(48,"#161616","#8A2BE2",6.5)}</body>',A+'icon-48.png',omit_background=True)
    shot(1200,630,f'''<body style="width:1200px;height:630px;background:#161616;color:#fff;position:relative;overflow:hidden">
<img src="file://{A}art/ararat-2000.webp" style="position:absolute;right:-120px;bottom:0;width:1320px">
<div style="position:absolute;left:72px;top:64px;display:flex;align-items:center;gap:26px">{svg(104,"#fff","#C79BF5")}<div><div style="font:500 72px/1 N;letter-spacing:-.01em">Productica</div></div></div>
<div style="position:absolute;left:72px;top:208px;font:460 44px/1.18 N;max-width:640px">Institute for Competitiveness and Productivity</div></body>''',A+'share.png')
    b.close()
from PIL import Image
import os
im=Image.open(A+'share.png').convert('RGB'); im.save(A+'share.jpg',quality=88,optimize=True); os.remove(A+'share.png')
for f in('logo-1024.png','icon-180.png','icon-48.png','share.jpg'): print(f,os.path.getsize(A+f)//1024,'KB')
