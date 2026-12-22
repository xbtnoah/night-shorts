"""Night yard. A decorated fir stands up on branch legs; its baubles are eyes.
usage: python tree.py out.png rise(0..1) samples scale"""
import bpy, sys, math, random
from mathutils import Vector, Matrix, noise
OUT, RISE, SPP, SC = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; C = S.collection

def nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes['Principled BSDF']
def flat(name, col, rough=.6, emit=0, metal=0, coat=0):
    m, n, l, b = nodes(name)
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m
def snowy(name, col, lo=.35, hi=.62, rough=.8):
    """base colour with snow lying on every upward surface"""
    m, n, l, b = nodes(name)
    g = n.new('ShaderNodeNewGeometry'); sx = n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Normal'], sx.inputs[0])
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3
    ad = n.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = .5
    l.new(nz.outputs[0], ad.inputs[0]); l.new(sx.outputs[2], ad.inputs[2])
    r = n.new('ShaderNodeMapRange'); r.inputs[1].default_value = lo+.25; r.inputs[2].default_value = hi+.25; l.new(ad.outputs[0], r.inputs[0])
    mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (*col, 1); mx.inputs[7].default_value = (.75, .8, .88, 1)
    l.new(r.outputs[0], mx.inputs[0]); l.new(mx.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    return m
def obj(name, me, mat=None):
    o = bpy.data.objects.new(name, me); C.objects.link(o)
    if mat: me.materials.append(mat)
    return o
def mesh(name, v, f):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update(); return me
def tube(name, pts, radii, mat, res=4):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1; cu.bevel_resolution = res; cu.use_fill_caps = True
    sp = cu.splines.new('NURBS'); sp.points.add(len(pts)-1); sp.use_endpoint_u = True; sp.order_u = 3; sp.resolution_u = 8
    for p, q, r in zip(sp.points, pts, radii): p.co = (*q, 1); p.radius = r
    o = bpy.data.objects.new(name, cu); C.objects.link(o); cu.materials.append(mat); return o

CAM = Vector((0.4, -13.5+1.6*RISE, 1.65))
BODY = Vector((0, 0, 4.6*RISE))
NEEDLE = snowy('needle', (.03, .085, .035), .5, .85)
BARK = snowy('bark', (.035, .022, .014), .6, .9, .9)
n = BARK.node_tree.nodes; l = BARK.node_tree.links
nt = n.new('ShaderNodeTexNoise'); nt.inputs['Scale'].default_value = 14; nt.inputs['Detail'].default_value = 8
bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1; bp.inputs['Distance'].default_value = .06
l.new(nt.outputs[0], bp.inputs['Height']); l.new(bp.outputs[0], n['Principled BSDF'].inputs['Normal'])

# ---- fir frond: a twig with side twigs, each carrying needles
def frond(seed):
    rnd = random.Random(seed); v, f = [], []
    def needle(p, d, L, w):
        up = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))); s = d.cross(up).normalized()*w
        i = len(v); v.extend([p-s, p+s, p+d*L]); f.append((i, i+1, i+2))
    def twig(p0, d, L):
        k = int(L*120)
        for i in range(k):
            t = i/k; p = p0+d*L*t+Vector((0, 0, -.12*t*t*L)); a = rnd.uniform(0, 6.283)
            side = d.orthogonal().normalized(); side = Matrix.Rotation(a, 3, d) @ side
            needle(p, (d*.75+side*.8).normalized(), rnd.uniform(.06, .1), .0065)
    main = Vector((1, 0, 0)); twig(Vector(), main, 1)
    for i in range(9):
        t = .12+i*.095
        for sgn in (-1, 1): twig(main*t+Vector((0, 0, -.12*t*t)), Vector((.72, sgn*.7, rnd.uniform(-.12, .08))).normalized(), .5*(1-t)+.1)
    return mesh('frond%d' % seed, v, f)
FR = [frond(i) for i in range(4)]
for m_ in FR: m_.materials.append(NEEDLE)

def fir(origin, h, rad, seed, dens=1., mouth=False):
    rnd = random.Random(seed); layers = int(h*5.2)
    tube('trunk', [origin+Vector((0, 0, -.2)), origin+Vector((.04, 0, h*.5)), origin+Vector((0, 0, h*.98))], [.16*h/7, .1*h/7, .015], BARK)
    for i in range(layers):
        t = i/layers; z = .55+(h-.75)*t; R = rad*(1-t)**.85+.12; k = max(5, int((11+17*(1-t))*dens))
        for j in range(k):
            a = 6.283*(j+rnd.random()*.7)/k+i*1.3; r = R*rnd.uniform(.82, 1.12)
            if mouth and abs((a % 6.283)-4.712) < 1.05*math.sin(max(0, min(1, (z-1.5)/2.6))*math.pi) and 1.5 < z < 4.1: continue
            o = bpy.data.objects.new('b', rnd.choice(FR)); C.objects.link(o)
            o.location = origin+Vector((0, 0, z)); o.scale = (r, r*.8, r)
            o.rotation_euler = (rnd.uniform(-.3, .3), .28+.18*(1-t)+rnd.uniform(-.1, .1), a)
    return lambda z: rad*(1-(z-.55)/(h-.75))**.85+.12
H, RAD = 7.2, 2.35
surf = fir(BODY, H, RAD, 3, 1.0, RISE > .5)

# ---- baubles = eyes
def eye_mat(i):
    m, n, l, b = nodes('eye%d' % i); tc = n.new('ShaderNodeTexCoord'); sx = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'], sx.inputs[0])
    r = n.new('ShaderNodeValToRGB'); l.new(sx.outputs[2], r.inputs[0]); e = r.color_ramp; e.interpolation = 'EASE'
    e.elements[0].position = .70; e.elements[0].color = (.72, .68, .6, 1); e.elements[1].position = .985; e.elements[1].color = (0, 0, 0, 1)
    iris = random.choice([(.5, .02, .01), (.55, .25, .02), (.45, .4, .02)])
    for p, c in ((.79, (.35, .06, .04)), (.82, (.04, .01, .005)), (.85, iris), (.93, tuple(x*.7 for x in iris)), (.95, (0, 0, 0))):
        q = e.elements.new(p); q.color = (*c, 1)
    l.new(r.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .12; b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .03
    l.new(r.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .10
    return m
EYES = [eye_mat(i) for i in range(5)]
BAUB = [flat('ba%d' % i, c, .16, 0, .9, 1) for i, c in enumerate([(.5, .01, .01), (.6, .32, .05), (.02, .1, .35), (.5, .5, .55)])]
LAMPC = [(1, .12, .05), (1, .55, .15), (.1, .45, 1), (.15, 1, .25), (1, .2, .6)]
LAMP = [flat('lamp%d' % i, c, .4, 14) for i, c in enumerate(LAMPC)]
def ball(p, r, mat, look=None, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=seg, ring_count=seg//2, location=p); o = bpy.context.object; o.scale = (r,)*3
    o.data.materials.append(mat); bpy.ops.object.shade_smooth()
    if look is not None: o.rotation_euler = (look-p).to_track_quat('Z', 'Y').to_euler()
    return o
rnd = random.Random(21); placed = []; tries = 0
while len(placed) < 30 and tries < 3000:
    tries += 1; z = .9+(H-2.0)*rnd.random()**1.25; a = 4.712+rnd.uniform(-1.35, 1.35); r = surf(z)*.9
    p = BODY+Vector((math.cos(a)*r, math.sin(a)*r, z-.12-r*.33)); R = rnd.uniform(.12, .27)*(1.05 if z < 4 else .8)
    if any((p-q).length < R+s+.12 for q, s in placed): continue
    if RISE > .5 and abs(p.x) < .75 and 1.1 < z < 4.0: continue
    placed.append((p, R)); k = len(placed)
    is_eye = RISE > .3 or k == 5
    ball(p, R, rnd.choice(EYES) if is_eye else rnd.choice(BAUB), CAM+Vector((rnd.uniform(-.3, .3), 0, rnd.uniform(-.2, .3))) if is_eye else None)
    bpy.ops.mesh.primitive_cylinder_add(radius=R*.22, depth=R*.28, location=p+Vector((0, 0, R*1.05))); bpy.context.object.data.materials.append(BAUB[1])
for i in range(190):       # light string
    t = i/190; z = .75+(H-1.2)*t; a = t*6.283*8.5; r = surf(z)*.9
    if RISE > .5 and abs(((a) % 6.283)-4.712) < .42 and 1.5 < z < 4.0: continue
    ball(BODY+Vector((math.cos(a)*r, math.sin(a)*r, z-.05-r*.33)), .032, LAMP[i % 5], None, 8)
# star
st = ball(BODY+Vector((0, 0, H+.12)), .16, flat('star', (1, .72, .3), .3, 9), None, 12)

# ---- mouth of icicles, legs
if RISE > .5:
    ICE, n, l, b = nodes('ice'); b.inputs['Base Color'].default_value = (.55, .68, .8, 1); b.inputs['Roughness'].default_value = .1; b.inputs['Transmission Weight'].default_value = .8; b.inputs['IOR'].default_value = 1.31
    b.inputs['Emission Color'].default_value = (.5, .7, 1, 1); b.inputs['Emission Strength'].default_value = .05
    dark = flat('gum', (.06, .004, .004), .45)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=48, ring_count=24, location=BODY+Vector((0, -1.42, 2.75))); o = bpy.context.object; o.scale = (.95, .95, 1.5); o.data.materials.append(dark); bpy.ops.object.shade_smooth()
    import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[q for q in bm.verts if q.co.y < -.02], context='VERTS')
    for q in bm.verts:       # ribbed, uneven flesh
        a_ = math.atan2(q.co.z, q.co.x); w_ = 1+.05*math.sin(q.co.y*26)+.09*noise.noise(q.co*4)
        q.co.x *= w_; q.co.z *= w_
    bm.to_mesh(o.data); bm.free()
    for ring, yy, sc_, nn in ((1, -1.05, .84, 15), (2, -.82, .62, 11)):       # inner rows of teeth
        for i in range(nn):
            aa = 6.283*i/nn+ring*.3; p0 = BODY+Vector((math.cos(aa)*.95*sc_, yy, 2.75+math.sin(aa)*1.5*sc_)); tip = p0+Vector((-math.cos(aa)*.3, -.16, -math.sin(aa)*.4))
            tube('tooth2', [p0, p0.lerp(tip, .5), tip], [.045, .03, .003], ICE)
    for side in (1, -1):
        for i in range(15):
            u = -1+2*i/14; x = .92*u; z0 = 2.75+side*(1.42*math.sqrt(max(0, 1-u*u*.92))+.05); L = rnd.uniform(.22, .95)*(1-.5*abs(u)); x += rnd.uniform(-.05, .05); z0 += rnd.uniform(-.09, .09)
            p0 = BODY+Vector((x, -1.5-.1*(1-abs(u)), z0)); tip = p0+Vector((-x*.2, -.12, -side*L))
            tube('tooth', [p0, p0.lerp(tip, .5), tip], [rnd.uniform(.035, .075), .034, .003], ICE)
    for i, (a, reach, kz) in enumerate([(3.9, 4.6, 6.4), (5.5, 4.3, 6.9), (3.2, 5.0, 5.8), (6.2, 5.1, 6.0), (2.3, 4.4, 6.2), (.8, 4.4, 6.2)]):
        d = Vector((math.cos(a), math.sin(a), 0)); root = BODY+Vector((0, 0, 1.0))+d*.3
        knee = d*reach*.62+Vector((0, 0, kz)); foot = d*reach+Vector((0, 0, -.05)); q = knee.lerp(foot, .5)+d*.35
        key = [root, root.lerp(knee, .5)+Vector((0, 0, .4)), knee, q, foot]; pts = []; rad = []
        for sgi in range(4):
            for kk in range(6):
                tt = (sgi+kk/6)/4; pp = key[sgi].lerp(key[sgi+1], kk/6); jj = .09*(1-tt)+.03
                pts.append(pp+Vector((rnd.uniform(-jj, jj), rnd.uniform(-jj, jj), rnd.uniform(-jj, jj)))); rad.append((.25*(1-tt)**.8+.055)*rnd.uniform(.72, 1.3)*(1.35 if abs(tt-.5) < .05 else 1))
        pts.append(foot); rad.append(.05); tube('leg', pts, rad, BARK)
        for kk in range(9):
            b0 = pts[rnd.randrange(3, 22)]; dd = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-.2, 1))).normalized()*rnd.uniform(.25, .8)
            tube('stub', [b0, b0+dd*.5+Vector((0, 0, .06)), b0+dd], [.05, .03, .006], BARK, 2)
        for k in range(16):      # twigs + needles hanging on the legs
            t = rnd.random(); p = (root.lerp(knee, t*2) if t < .5 else knee.lerp(foot, t*2-1))
            o = bpy.data.objects.new('lb', rnd.choice(FR)); C.objects.link(o); o.location = p; s = rnd.uniform(.35, .8); o.scale = (s, s, s); o.rotation_euler = (rnd.uniform(-1, 1), rnd.uniform(.3, 1.2), rnd.uniform(0, 6.28))
        for k in range(3):
            aa = a+(k-1)*.6; tube('toe', [foot+Vector((0, 0, .25)), foot+Vector((math.cos(aa)*.3, math.sin(aa)*.3, .2)), foot+Vector((math.cos(aa)*.6, math.sin(aa)*.6, -.02))], [.06, .045, .008], BARK)

# ---- ground
N = 220; v = []; f = []
for j in range(N):
    for i in range(N):
        x = (i/(N-1)-.5)*60; y = -15+(j/(N-1))**1.5*75
        z = .16*noise.noise(Vector((x*.35, y*.35, 1)))+.05*noise.noise(Vector((x*1.6, y*1.6, 4)))
        if -10.6 < y < -7.4: z = z*.15-.16
        v.append((x, y, z))
for j in range(N-1):
    for i in range(N-1): a = j*N+i; f.append((a, a+1, a+N+1, a+N))
SN, n, l, b = nodes('snow'); b.inputs['Base Color'].default_value = (.78, .82, .9, 1); b.inputs['Roughness'].default_value = .65; b.inputs['Subsurface Weight'].default_value = .15; b.inputs['Subsurface Radius'].default_value = (.1, .12, .15)
t1 = n.new('ShaderNodeTexNoise'); t1.inputs['Scale'].default_value = 60; t1.inputs['Detail'].default_value = 10; bb = n.new('ShaderNodeBump'); bb.inputs['Strength'].default_value = .5; bb.inputs['Distance'].default_value = .03
gc = n.new('ShaderNodeTexCoord'); l.new(gc.outputs['Object'], t1.inputs['Vector']); l.new(t1.outputs[0], bb.inputs['Height']); l.new(bb.outputs[0], b.inputs['Normal'])
o = obj('ground', mesh('ground', v, f), SN); [setattr(p, 'use_smooth', True) for p in o.data.polygons]
# ---- fence, houses, lamp, background firs
WOOD = snowy('wood', (.09, .07, .055), .5, .7)
def box(c, s, mat, rz=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=(0, 0, rz)); o = bpy.context.object; o.scale = s; o.data.materials.append(mat); return o
for i in range(46):
    x = -11.5+i*.5
    if abs(x) < 4.6: continue
    box((x, 5.2, .5), (.09, .04, 1.05+.06*random.random()), WOOD)
WALL = flat('wall', (.10, .115, .14), .8); ROOF = snowy('roof', (.03, .03, .035), .2, .4); WIN = flat('win', (1, .56, .2), .5, 5); FRM = flat('frm', (.5, .5, .5), .6)
def house(x, y, w, d, h, rz, lit):
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rz, 4, 'Z')
    o = box((0, 0, 0), (w, d, h), WALL); o.matrix_world = M @ Matrix.Translation((0, 0, h/2)) @ Matrix.Diagonal((w, d, h, 1))
    r = w*.36; vv = [(-w/2-.4, -d/2-.4, h), (w/2+.4, -d/2-.4, h), (w/2+.4, d/2+.4, h), (-w/2-.4, d/2+.4, h), (0, -d/2-.4, h+r), (0, d/2+.4, h+r)]
    q = obj('roof', mesh('roof', vv, [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)]), ROOF); q.matrix_world = M
    for wx, wz, on in lit:
        for s, mat, dy in (((1.25, .06, 1.55, 1), FRM, .02), ((1.05, .06, 1.35, 1), WIN if on else flat('off', (.01, .012, .02), .1), .05)):
            k = box((0, 0, 0), (1, 1, 1), mat); k.matrix_world = M @ Matrix.Translation((wx, -d/2-dy, wz)) @ Matrix.Diagonal(s)
        for s in ((.05, .06, 1.35, 1), (1.05, .06, .05, 1)): k = box((0, 0, 0), (1, 1, 1), FRM); k.matrix_world = M @ Matrix.Translation((wx, -d/2-.09, wz)) @ Matrix.Diagonal(s)
house(-10.5, 17, 8, 7, 5.4, .22, [(-2.2, 1.6, 1), (1.8, 1.6, 0), (-1.8, 4.2, 0), (1.8, 4.2, 1)])
house(9.5, 20, 9, 7, 5.2, -.15, [(-2.6, 1.6, 0), (2.2, 1.6, 1), (0, 4.1, 0)])
for x, y, h in [(-5.5, 24, 8), (3, 28, 10), (16, 15, 8), (-17, 14, 9)]: fir(Vector((x, y, 0)), h, h*.28, int(h*x), .7)
LP = flat('pole', (.03, .03, .03), .5, 0, .6)
tube('pole', [(5.3, 3.5, 0), (5.3, 3.5, 4), (5.3, 3.5, 6.6), (4.9, 3.2, 7.1), (4.2, 2.9, 7.1)], [.07, .06, .05, .045, .045], LP)
box((3.95, 2.8, 7.03), (.6, .25, .08), flat('head', (1, .62, .3), .5, 60))
def light(kind, loc, e, col, size=.3, tgt=None, spot=None):
    L = bpy.data.lights.new('L', kind); L.energy = e; L.color = col; L.volume_factor = 0 if loc[1] > 4 else 1
    if kind == 'SPOT': L.spot_size = spot; L.spot_blend = .6; L.shadow_soft_size = size
    elif kind == 'AREA': L.size = size
    else: L.shadow_soft_size = size
    o = bpy.data.objects.new('L', L); C.objects.link(o); o.location = loc; o.visible_volume_scatter = loc[1] <= 4
    if tgt is not None: o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
light('SPOT', (3.95, 2.8, 6.9), 1500, (1, .58, .27), .15, (2.6, .6, 0), 2.4)
light('AREA', (-9, -4, 15), 520, (.35, .5, 1), 8, (0, 0, 3))                 # moon
light('SPOT', tuple(CAM+Vector((.05, 0, .1))), 1500, (.95, .97, 1), .03, tuple(BODY+Vector((0, 0, 2.9))), 1.0)   # phone torch
light('SPOT', (-6, 6, 11), 2600, (.4, .55, 1), .6, (0, 0, 3+4*RISE), .9); light('SPOT', (7, 7, 9), 1500, (.45, .6, 1), .6, (0, 0, 3+4*RISE), .9)                     # rim
# ---- snowfall
FL = flat('flake', (.85, .9, 1), .6, .25)
fm = None
for i in range(420):
    p = Vector((random.uniform(-6, 6), random.uniform(-12.4, 5), random.uniform(0, 12)))
    if fm is None: bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1); fo = bpy.context.object; fo.data.materials.append(FL); fm = fo.data; fo.location = (0, 0, -9)
    o = bpy.data.objects.new('fl', fm); C.objects.link(o); o.location = p; r = random.uniform(.007, .016); o.scale = (r, r, r*random.uniform(1, 2.2))
# ---- fog + world
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 25.5, 7)); fog = bpy.context.object; fog.scale = (80, 45, 16)
fm2 = bpy.data.materials.new('fog'); fm2.use_nodes = True; nt = fm2.node_tree; nt.nodes.clear(); vs = nt.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = .02; vs.inputs['Anisotropy'].default_value = .45; vs.inputs['Color'].default_value = (.75, .85, 1, 1)
mo = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(vs.outputs[0], mo.inputs['Volume']); fog.data.materials.append(fm2)
W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = (.012, .018, .035, 1); W.node_tree.nodes['Background'].inputs[1].default_value = .8
# ---- camera
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); C.objects.link(cam); S.camera = cam; cam.location = CAM; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.lens = 27 if RISE < .5 else 25
aim = Vector((0, 0, 3.5+2.9*RISE)); q = (aim-CAM).to_track_quat('-Z', 'Y'); cam.rotation_euler = q.to_euler(); cam.rotation_euler.rotate_axis('Z', .03)
cd.dof.use_dof = True; cd.dof.focus_distance = 12.3; cd.dof.aperture_fstop = 2.2
S.render.engine = 'CYCLES'; S.cycles.samples = SPP; S.cycles.use_denoising = True; S.cycles.max_bounces = 5; S.cycles.volume_bounces = 0; S.cycles.sample_clamp_indirect = 3
S.render.resolution_x = 1080; S.render.resolution_y = 1920; S.render.resolution_percentage = SC
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - High Contrast'; S.view_settings.exposure = .75
S.render.filepath = OUT; bpy.ops.render.render(write_still=True)
