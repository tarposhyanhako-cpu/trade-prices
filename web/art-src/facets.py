"""Facet library: low-poly objects lit from the upper left, graded with the same palette ramp as Jigyar's own art."""
import bpy, bmesh, math, random, os, sys
import numpy as np
from mathutils import Vector, Matrix, noise
from PIL import Image
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'out',''); os.makedirs(OUT,exist_ok=True)
G,D,V,L,I=(0x16,)*3,(0x3B,0x1C,0x5A),(0x8A,0x2B,0xE2),(0xC7,0x9B,0xF5),(0xF4,0xF6,0xFC)
RAMP=[(0.0,G),(0.055,G),(0.16,(0x2B,0x1A,0x3E)),(0.27,(0x4C,0x1C,0x7C)),(0.42,V),(0.62,L),(0.86,I),(1.0,I)]

def reset(w=1600,h=1200,spp=64):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=spp
    s.cycles.use_denoising=True
    try: s.cycles.denoiser='OPENIMAGEDENOISE'
    except Exception as e: print('no oidn',e)
    s.cycles.max_bounces=4; s.cycles.diffuse_bounces=2; s.cycles.glossy_bounces=2
    s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=100
    s.render.film_transparent=True
    s.view_settings.view_transform='Standard'
    s.render.image_settings.file_format='OPEN_EXR'; s.render.image_settings.color_mode='RGBA'; s.render.image_settings.color_depth='32'
    s.render.threads_mode='AUTO'
    wd=bpy.data.worlds.new('w'); s.world=wd; wd.use_nodes=True
    wd.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); wd.node_tree.nodes['Background'].inputs[1].default_value=0.06
    return s

def mat(name,value=.8,rough=.55,spec=.25,emit=0,vary=.0,metal=0):
    """Neutral material: colour comes later from the ramp. vary = per-face tone difference (attribute 'v')."""
    m=bpy.data.materials.get(name)
    if m: return m
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=spec; b.inputs['Metallic'].default_value=metal
    if vary:
        a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name='v'
        mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=0; mr.inputs['From Max'].default_value=1
        mr.inputs['To Min'].default_value=value*(1-vary); mr.inputs['To Max'].default_value=min(1,value*(1+vary))
        nt.links.new(a.outputs['Fac'],mr.inputs['Value']); c=nt.nodes.new('ShaderNodeCombineColor')
        for i in range(3): nt.links.new(mr.outputs['Result'],c.inputs[i])
        nt.links.new(c.outputs[0],b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value=(value,value,value,1)
    if emit: b.inputs['Emission Color'].default_value=(1,1,1,1); b.inputs['Emission Strength'].default_value=emit
    return m

def obj(name,verts,faces,material,seed=0):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts],[],faces); me.update(); me.validate()
    return finish(me,name,material,seed)

def finish(me,name,material,seed=0):
    at=me.attributes.get('v') or me.attributes.new('v','FLOAT','FACE'); r=random.Random(seed or name)
    at.data.foreach_set('value',[r.random() for _ in me.polygons])
    for p in me.polygons: p.use_smooth=False
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); o.data.materials.append(material); return o

def from_bm(bm,name,material,seed=0,tri=True):
    if tri: bmesh.ops.triangulate(bm,faces=bm.faces[:],quad_method='BEAUTY')
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return finish(me,name,material,seed)

def jitter(bm,amt,seed=1,keep=None):
    r=random.Random(seed)
    for v in bm.verts:
        if keep and keep(v.co): continue
        v.co+=Vector([(r.random()-.5)*2*a for a in (amt if hasattr(amt,'__len__') else (amt,)*3)])

def sun(dirv,strength,angle=.03):
    l=bpy.data.lights.new('sun','SUN'); l.energy=strength; l.angle=angle
    o=bpy.data.objects.new('sun',l); bpy.context.collection.objects.link(o)
    o.rotation_euler=Vector(dirv).to_track_quat('-Z','Y').to_euler(); return o

def area(loc,target,size,power):
    l=bpy.data.lights.new('area','AREA'); l.energy=power; l.size=size
    o=bpy.data.objects.new('area',l); bpy.context.collection.objects.link(o); o.location=loc
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o

def cam(loc,target,lens=70,ortho=None,shift=(0,0)):
    c=bpy.data.cameras.new('cam'); o=bpy.data.objects.new('cam',c); bpy.context.collection.objects.link(o)
    o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    c.lens=lens; c.shift_x,c.shift_y=shift; c.clip_end=1e6
    if ortho: c.type='ORTHO'; c.ortho_scale=ortho
    bpy.context.scene.camera=o; return o

def std_lights(key=3.2,fill=.55,rim=.0):
    sun((.62,.55,-.62),key)          # key: from upper left, in front
    sun((-.8,.35,-.35),fill)         # fill: low from the right
    if rim: sun((.1,-.9,-.35),rim)

def render(name):
    s=bpy.context.scene; s.render.filepath=OUT+name+'.exr'; bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(OUT+name+'.exr'); im.colorspace_settings.name='Non-Color' if False else im.colorspace_settings.name
    w,h=im.size; a=np.empty(w*h*4,'float32'); im.pixels.foreach_get(a); a=a.reshape(h,w,4)[::-1]
    np.save(OUT+name+'.npy',a.astype('float16')); bpy.data.images.remove(im); os.remove(OUT+name+'.exr'); return a

def grade(a,ramp=RAMP,gain=1.0,gamma=2.0,bg=G,mask=None):
    """Linear light -> perceptual tone -> palette ramp, on a flat #161616 ground (so a picture melts into the band)."""
    al=np.clip(a[...,3:4],0,1); lum=(a[...,0]*.2126+a[...,1]*.7152+a[...,2]*.0722).astype('float32')
    lum=np.where(al[...,0]>1e-3,lum/np.maximum(al[...,0],1e-3),0)   # un-premultiply
    t=np.clip(lum*gain,0,1)**(1/gamma)
    x=[s[0] for s in ramp]; rgb=np.stack([np.interp(t,x,[s[1][c] for s in ramp]) for c in range(3)],-1)
    out=rgb*al+np.array(bg)*(1-al)
    if mask is not None: out=np.array(bg)+(out-np.array(bg))*mask[...,None]
    rng=np.random.default_rng(3); out=out+(rng.random(out.shape[:2])[...,None]-.5)*.9*(np.abs(out-np.array(bg)).max(-1,keepdims=True)>.6)
    return Image.fromarray(np.clip(out+.5,0,255).astype('uint8'))
