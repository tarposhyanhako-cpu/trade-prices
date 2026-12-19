import numpy as np, math
rng=np.random.default_rng(11)
W,H=1200,1200
def svg(body,defs=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><defs>{defs}</defs>{body}</svg>'
# ---------- data lines ----------
b=[f'<rect width="{W}" height="{H}" fill="#040A2C"/>']
sx,sy=W*0.5,H*0.97
for i in range(170):
    t=i/170
    ang=math.pi*(0.08+0.84*t)+rng.normal(0,0.05)
    R=rng.uniform(0.38,0.62)*W
    ex,ey=W/2+math.cos(ang)*R*1.25, H*0.42-math.sin(ang)*R*0.55
    c1=(sx+rng.normal(0,60), sy-H*rng.uniform(0.25,0.45))
    sw=rng.uniform(-0.9,0.9); c2=(W/2+math.cos(ang+sw)*R*1.35, H*0.62-abs(math.sin(ang+sw))*R*0.5)
    op=rng.uniform(0.18,0.55); dash=' stroke-dasharray="1.5 5"' if rng.random()<0.3 else ''
    col=['#5FA8FF','#7FD3E8','#9DB8FF'][i%3]
    b.append(f'<path d="M{sx:.0f},{sy:.0f} C{c1[0]:.0f},{c1[1]:.0f} {c2[0]:.0f},{c2[1]:.0f} {ex:.0f},{ey:.0f}" fill="none" stroke="{col}" stroke-opacity="{op:.2f}" stroke-width="{rng.uniform(0.8,1.8):.1f}"{dash}/>')
for i in range(110):
    a=rng.uniform(0.05,0.95)*math.pi; r=rng.uniform(0.15,1)**0.6
    x=W/2+math.cos(a)*r*W*0.55; y=H*0.5-math.sin(a)*r*H*0.36+rng.normal(0,40)
    rad=rng.choice([3,4,6,8,11,15,20],p=[.25,.2,.18,.14,.11,.07,.05])
    b.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rad}" fill="#6FB6F0" fill-opacity="{rng.uniform(0.45,0.9):.2f}"/>')
b.append(f'<circle cx="{sx}" cy="{sy}" r="5" fill="#BFE6FF"/>')
open('/tmp/art/data.svg','w').write(svg("".join(b)))
# ---------- origami birds ----------
pal=['#F27A6E','#F6C46B','#F29AD8','#7FB8FF','#F8E3B0','#5C86FF','#FF9F7A']
def fan(A,B,C,n,k0):
    out=[]
    for j in range(n):
        p=[B[0]+(C[0]-B[0])*j/n,B[1]+(C[1]-B[1])*j/n]; q=[B[0]+(C[0]-B[0])*(j+1)/n,B[1]+(C[1]-B[1])*(j+1)/n]
        out.append(([A,p,q],pal[(k0+j)%len(pal)]))
    return out
def bird(tx,ty,s,rot,k):
    parts=[]
    parts+=fan((-15,2),(-100,-105),(-25,-130),5,k)        # back wing
    parts+=fan((25,-4),(-30,-120),(55,-95),4,k+2)        # front wing
    parts+=[([(-110,-20),(-5,0),(-30,30)],pal[(k+3)%7])]  # tail
    parts+=[([(-5,0),(60,-16),(30,34)],pal[(k+4)%7]),([(-30,30),(-5,0),(30,34)],pal[(k+5)%7])]  # body
    parts+=[([(60,-16),(98,-30),(74,8)],pal[(k+1)%7]),([(60,-16),(74,8),(30,34)],pal[(k+6)%7])]   # head
    parts+=fan((10,22),(-20,45),(40,75),3,k+5)            # lower wing
    g=[]
    for pts,c in parts:
        d=" ".join(f"{x:.1f},{y:.1f}" for x,y in pts)
        g.append(f'<polygon points="{d}" fill="{c}" stroke="{c}" stroke-width="0.5" stroke-linejoin="round"/>')
    return f'<g transform="translate({tx},{ty}) rotate({rot}) scale({s})">{"".join(g)}</g>'
b=[f'<rect width="{W}" height="{H}" fill="#2B52EE"/>',
   f'<path d="M-50,{H*0.3} C{W*0.3},{H*0.12} {W*0.7},{H*0.5} {W+50},{H*0.28} L{W+50},{H*0.44} C{W*0.7},{H*0.66} {W*0.3},{H*0.28} -50,{H*0.46}Z" fill="#2347DC"/>',
   f'<path d="M-50,{H*0.72} C{W*0.35},{H*0.55} {W*0.65},{H*0.9} {W+50},{H*0.7} L{W+50},{H*0.86} C{W*0.65},{H*1.05} {W*0.35},{H*0.72} -50,{H*0.88}Z" fill="#1F3FCC"/>',
   f'<path d="M{W*0.55},-50 C{W*0.85},{H*0.2} {W*0.6},{H*0.5} {W+50},{H*0.62} L{W+50},-50Z" fill="#3560F5"/>',
   bird(W*0.28,H*0.42,2.2,-8,0),bird(W*0.7,H*0.36,2.9,-4,2),bird(W*0.5,H*0.72,2.4,-14,4)]
open('/tmp/art/birds.svg','w').write(svg("".join(b)))
# ---------- glossy ribbons ----------
defs=""
b=[f'<rect width="{W}" height="{H}" fill="url(#bg)"/>']
defs+='<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0A1F8F"/><stop offset="1" stop-color="#2F6BFF"/></linearGradient>'
n=7
for i in range(n):
    x0=W*(-0.05+i*0.16); w=W*0.26; top=H*(0.62-0.07*i); 
    defs+=(f'<linearGradient id="g{i}" x1="0" y1="0" x2="1" y2="0.25">'
           '<stop offset="0" stop-color="#0A1680"/><stop offset=".35" stop-color="#1F4FF0"/>'
           f'<stop offset=".55" stop-color="#{"B9C9FF" if i%2 else "D9C4FF"}"/><stop offset=".7" stop-color="#3D6BFF"/><stop offset="1" stop-color="#{"5A3DE0" if i%2 else "0C2AB8"}"/></linearGradient>')
    d=(f'M{x0:.0f},{H+20} L{x0:.0f},{top+w*0.5:.0f} C{x0:.0f},{top-w*0.1:.0f} {x0+w:.0f},{top-w*0.1:.0f} {x0+w:.0f},{top+w*0.5:.0f} L{x0+w:.0f},{H+20} Z')
    b.append(f'<path d="{d}" fill="url(#g{i})"/>')
    b.append(f'<path d="M{x0+w*0.12:.0f},{H} L{x0+w*0.12:.0f},{top+w*0.5:.0f} C{x0+w*0.12:.0f},{top+w*0.12:.0f} {x0+w*0.4:.0f},{top+w*0.06:.0f} {x0+w*0.55:.0f},{top+w*0.1:.0f}" fill="none" stroke="#FFFFFF" stroke-opacity=".55" stroke-width="3"/>')
open('/tmp/art/ribbons.svg','w').write(svg("".join(b),defs))
