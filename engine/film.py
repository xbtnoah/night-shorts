"""Render frames: blender -b --factory-startup -P engine/film.py -- out_dir start end step scale% samples [hair 0..1]
Usually started by make.py. step 0 = even frames first, then odd, so half the film is watchable early. Finished frames are skipped."""
import bpy, sys, os, math, random, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Matrix, noise
import rig, act, fx, creature as CR
from rig import V, unit, X, Y, Z, rot, H0
from act import T, CS, LC, CUT, TX, ap, key, ss
A = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
OUT, F0, F1, FS, SC, SPP = A[0], int(A[1]), int(A[2]), int(A[3]), int(A[4]), int(A[5]); HAIRD = float(A[6]) if len(A) > 6 else 1.
rnd = random.Random(5); bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; C = S.collection; d = rig.d; CAM = Vector(act.CAM0)
# ---------- materials
def nodes(name): m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes['Principled BSDF']
def flat(name, col, rough=.6, emit=0, metal=0, coat=0):
    m, n, l, b = nodes(name); I = b.inputs; I['Base Color'].default_value = (*col, 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal; I['Coat Weight'].default_value = coat
    if emit: I['Emission Color'].default_value = (*col, 1); I['Emission Strength'].default_value = emit
    return m
class G:                                   # tiny node helper
    def __init__(s, name): s.m, s.n, s.l, s.b = nodes(name)
    def math(s, op, a, b=0., c=None, clamp=False):
        q = s.n.new('ShaderNodeMath'); q.operation = op; q.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if hasattr(v, 'links'): s.l.new(v, q.inputs[i])
            else: q.inputs[i].default_value = v
        return q.outputs[0]
    def noise(s, vec, sc, det=6, rough=.55): q = s.n.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = sc; q.inputs['Detail'].default_value = det; q.inputs['Roughness'].default_value = rough; s.l.new(vec, q.inputs['Vector']); return q.outputs[0]
    def vor(s, vec, sc): q = s.n.new('ShaderNodeTexVoronoi'); q.feature = 'DISTANCE_TO_EDGE'; q.inputs['Scale'].default_value = sc; s.l.new(vec, q.inputs['Vector']); return q.outputs[0]
    def ramp(s, v, lo, hi): q = s.n.new('ShaderNodeMapRange'); q.interpolation_type = 'SMOOTHSTEP'; q.inputs[1].default_value = lo; q.inputs[2].default_value = hi; s.l.new(v, q.inputs[0]); return q.outputs[0]
    def mix(s, f, a, b):
        q = s.n.new('ShaderNodeMix'); q.data_type = 'RGBA'; s.l.new(f, q.inputs[0])
        for i, v in ((6, a), (7, b)):
            if hasattr(v, 'links'): s.l.new(v, q.inputs[i])
            else: q.inputs[i].default_value = (*v, 1)
        return q.outputs[2]
    def attr(s, name): q = s.n.new('ShaderNodeAttribute'); q.attribute_name = name; return q.outputs['Vector']
    def geo(s, o): q = s.n.new('ShaderNodeNewGeometry'); return q.outputs[o]
    def up(s): q = s.n.new('ShaderNodeSeparateXYZ'); s.l.new(s.geo('Normal'), q.inputs[0]); return q.outputs[2]
    def bump(s, h, dist, st=1.): q = s.n.new('ShaderNodeBump'); q.inputs['Distance'].default_value = dist; q.inputs['Strength'].default_value = st; s.l.new(h, q.inputs['Height']); s.l.new(q.outputs[0], s.b.inputs['Normal'])
    def col(s, c): s.l.new(c, s.b.inputs['Base Color'])
def skinmat(name):
    g = G(name); r = g.attr('rest'); n1 = g.noise(r, .30, 6, .6); n2 = g.noise(r, 1.7, 9, .62); n3 = g.noise(r, 7, 8, .65); pores = g.vor(r, 11); veins = g.ramp(g.noise(r, 1.1, 3, .4), .485, .5)
    c = g.mix(g.ramp(n1, .35, .68), *CR.SKIN); c = g.mix(g.math('MULTIPLY', g.ramp(n2, .52, .70), .7), c, CR.SKIN_RED); c = g.mix(g.math('MULTIPLY', g.ramp(n3, .55, .72), .6), c, (.075, .052, .036))
    q = g.n.new('ShaderNodeSeparateXYZ'); g.l.new(g.geo('Position'), q.inputs[0]); low = g.ramp(g.math('MULTIPLY_ADD', n2, 9, q.outputs[2]), 16, 5); c = g.mix(g.math('MULTIPLY', low, .8), c, (.030, .023, .017))      # mud on the legs
    ha = g.n.new('ShaderNodeAttribute'); ha.attribute_name = 'hand'; ha = ha.outputs['Fac']; c = g.mix(g.math('MULTIPLY', ha, g.ramp(g.noise(r, 1.3, 9, .7), .38, .62)), c, (.050, .032, .021)); c = g.mix(g.math('MULTIPLY', ha, g.math('MULTIPLY', g.ramp(g.noise(r, 3.5, 6), .55, .7), .7)), c, (.20, .075, .050))
    c = g.mix(g.ramp(g.geo('Pointiness'), .40, .515), (.028, .016, .012), c); up = g.up(); snow = g.math('MULTIPLY', g.ramp(g.math('MULTIPLY_ADD', n2, .9, up), 1.18, 1.36), g.ramp(n1, .42, .5)); c = g.mix(snow, c, (.70, .75, .82)); g.col(c)
    I = g.b.inputs; I['Subsurface Weight'].default_value = .22; I['Subsurface Radius'].default_value = (1, .35, .18); I['Subsurface Scale'].default_value = .35
    g.l.new(g.math('MULTIPLY_ADD', n3, .5, .20), I['Roughness']); g.bump(g.math('ADD', g.math('MULTIPLY', g.ramp(pores, 0, .25), .06), g.math('MULTIPLY_ADD', n2, .8, g.math('MULTIPLY', n3, .55))), .085); return g.m
def dusted(name, col, rough=.7, lo=.75, hi=1., sc=3, metal=0, bump=0):
    g = G(name); p = g.geo('Position'); n = g.noise(p, sc); g.col(g.mix(g.ramp(g.math('MULTIPLY_ADD', n, .5, g.up()), lo+.25, hi+.25), g.mix(n, tuple(c*.55 for c in col), tuple(c*1.4 for c in col)), (.75, .8, .88))); g.b.inputs['Roughness'].default_value = rough; g.b.inputs['Metallic'].default_value = metal
    if bump: g.bump(g.noise(p, sc*5, 8), bump)
    return g.m
SKIN = skinmat('skin'); BARK = dusted('bark', (.045, .03, .02), .9, .55, .85, 2.5, 0, .1); BONE = dusted('bone', (.30, .25, .17), .42, 3, 4, 2, 0, .04); HORN = dusted('horn', (.075, .062, .05), .5, .7, .95, 1.5, 0, .12)
FLESH = flat('flesh', (.045, .010, .008), .3); MOSS = flat('mossh', (.022, .028, .012), .95); NEEDLE = dusted('needle', (.03, .07, .035), .8, .45, .8)
# ---------- mesh helpers
def mesh(name, v, f, mat=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], f); me.update(); o = bpy.data.objects.new(name, me); C.objects.link(o)
    if mat: me.materials.append(mat)
    if smooth: me.shade_smooth()
    return o
def fast(name, v, t, mat):
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', np.ascontiguousarray(v, np.float32).ravel()); me.loops.add(t.size); me.loops.foreach_set('vertex_index', t.ravel()); me.polygons.add(len(t)); me.polygons.foreach_set('loop_start', np.arange(0, t.size, 3)); me.update(); me.shade_smooth(); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); C.objects.link(o); return o
def box(c, s, mat, M=None, bev=0):
    x, y, z = [q/2 for q in s]; v = [Vector(c)+Vector((i*x, j*y, k*z)) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
    o = mesh('box', v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat)
    if bev: m = o.modifiers.new('b', 'BEVEL'); m.width = bev; m.segments = 2
    if M is not None: o.matrix_world = M
    return o
def tube(pts, radii, mat, M=None, res=4, cyc=2):
    cu = bpy.data.curves.new('t', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1; cu.bevel_resolution = res; cu.use_fill_caps = True; sp = cu.splines.new('NURBS'); sp.points.add(len(pts)-1); sp.use_endpoint_u = True; sp.order_u = min(3, len(pts)); sp.resolution_u = 6
    for p, q, r in zip(sp.points, pts, radii): p.co = (*q, 1); p.radius = r
    o = bpy.data.objects.new('t', cu); C.objects.link(o); cu.materials.append(mat)
    if M is not None: o.matrix_world = M
    return o
def light(kind, loc, tgt, e, col, size=.3, spot=1., vol=1):
    L = bpy.data.lights.new('L', kind); L.energy = e; L.color = col; L.volume_factor = vol
    if kind == 'AREA': L.size = size
    else: L.shadow_soft_size = size
    if kind == 'SPOT': L.spot_size = spot; L.spot_blend = .7
    o = bpy.data.objects.new('L', L); C.objects.link(o); o.location = loc; o.visible_camera = False
    if tgt is not None: o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o
mx = lambda D: Matrix([list(map(float, r)) for r in D])
POLE_ = dusted('pole_', (.05, .055, .06), .5, 2, 3, 3, .5); BLK_ = flat('blk_', (.008, .008, .01), .4)

def quads(name, v, q, mat):
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', np.ascontiguousarray(v, np.float32).ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index', np.ascontiguousarray(q, np.int32).ravel()); k = q.shape[1]; me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(0, q.size, k)); me.update(); me.shade_smooth(); me.materials.append(mat); o = bpy.data.objects.new(name, me); C.objects.link(o); return o
def setv(o, v): o.data.vertices.foreach_set('co', np.ascontiguousarray(v, np.float32).ravel()); o.data.update()
g = G('teeth'); p = g.geo('Position'); g.col(g.mix(g.ramp(g.noise(p, 2.2), .35, .65), (.28, .19, .08), (.10, .055, .025))); g.b.inputs['Roughness'].default_value = .3; g.b.inputs['Coat Weight'].default_value = .5; TOOTH = g.m
g = G('tongue'); p = g.geo('Position'); g.col(g.mix(g.noise(p, 3), (.16, .03, .025), (.08, .015, .015))); g.b.inputs['Roughness'].default_value = .25; g.bump(g.noise(p, 8), .06); TONG = g.m
g = G('eye'); tc = g.n.new('ShaderNodeTexCoord').outputs['Object']; sx = g.n.new('ShaderNodeSeparateXYZ'); g.l.new(tc, sx.inputs[0]); rp = g.n.new('ShaderNodeValToRGB'); g.l.new(sx.outputs[2], rp.inputs[0]); e = rp.color_ramp
e.elements[0].position = .5; e.elements[0].color = (.30, .10, .07, 1); e.elements[1].position = .985; e.elements[1].color = (0, 0, 0, 1)
for p, c in ((.74, (.42, .32, .22)), (.845, (.40, .31, .20)), (.865, (.03, .02, .012)), (.90, (.13, .10, .055)), (.955, (.09, .07, .035)), (.968, (.002, .002, .002))): q = e.elements.new(p); q.color = (*c, 1)
vn = g.ramp(g.noise(tc, 4, 6, .7), .5, .56); g.col(g.mix(g.math('MULTIPLY', vn, .35), rp.outputs[0], (.25, .02, .015))); g.b.inputs['Roughness'].default_value = .06; g.b.inputs['Coat Weight'].default_value = 1; EYE = g.m
g = G('hair'); I = g.b.inputs; rn = g.n.new('ShaderNodeHairInfo').outputs['Random']; g.col(g.mix(rn, *CR.HAIR)); I['Roughness'].default_value = .5; I['Specular IOR Level'].default_value = .35; HAIR = g.m
# ---------- firs (forest, shoulders)
def fir_mesh():
    v, f = [], []; R = random.Random(2); H = 10.
    for i in range(46):
        t = i/46; z = 1.1+(H-1.2)*t; Rr = 2.5*(1-t)**.8+.1
        for j in range(int(9+9*(1-t))):
            a = R.uniform(0, 6.283); r = Rr*R.uniform(.75, 1.15); dr = Vector((math.cos(a), math.sin(a), 0)); sd = Vector((-dr.y, dr.x, 0))
            for q in range(int(r*13)+4):
                u = q/(r*13+4); p = dr*r*u+Vector((0, 0, z-.45*r*u*u-.1*r*u))
                for sg in (-1, 1): L = (.12+.42*r*(1-u)*.5)*R.uniform(.7, 1.2); e_ = p+(sd*sg*.85+dr*.6).normalized()*L+Vector((0, 0, -.25*L)); k = len(v); v += [p-dr*.05, p+dr*.05, e_]; f.append((k, k+1, k+2))
    return v, f
fo = mesh('fir', *fir_mesh(), NEEDLE); tr = tube([(0, 0, -.6), (0, 0, 5), (0, 0, 10)], [.2, .12, .02], BARK); FIR = bpy.data.collections.new('firc')
for q in (fo, tr): C.objects.unlink(q); FIR.objects.link(q)
def fir(p, s, tilt=None):
    o = bpy.data.objects.new('f', None); o.instance_type = 'COLLECTION'; o.instance_collection = FIR; C.objects.link(o); o.location = p; o.scale = (s*rnd.uniform(.85, 1.15),)*2+(s,); o.rotation_euler = (rnd.uniform(-.05, .05), rnd.uniform(-.05, .05), rnd.uniform(0, 6.28)) if tilt is None else tilt
for i in range(230):
    y = rnd.uniform(-22, 85); sd_ = rnd.choice((-1, 1)); w = (23 if sd_ > 0 else 34)+.10*(y+22); x = sd_*(w+abs(rnd.gauss(0, 14))); fir((x, y, -.3), rnd.uniform(.9, 1.75))
# ---------- club: a pine torn out with its roots, held upside down
cM = Matrix.Rotation(math.pi, 4, 'X'); CL0 = set(C.objects); pts, rad = [], []
for i in range(26): t = i/25; z = 5.5-19.4*t; pts.append((rnd.uniform(-.1, .1), rnd.uniform(-.1, .1), z)); rad.append((.85+1.05*t**1.6)*rnd.uniform(.93, 1.09))
tube(pts, rad, BARK, cM, 8)
for i in range(26):
    a = rnd.uniform(0, 6.28); z = rnd.uniform(-13.4, -9.8); L = rnd.uniform(1.6, 4.0); dr = Vector((math.cos(a), math.sin(a), rnd.uniform(-.5, .35))); p = Vector((0, 0, z)); q = [p+dr*.8]
    for k in range(5): q.append(q[-1]+(dr+Vector((rnd.uniform(-.6, .6), rnd.uniform(-.6, .6), rnd.uniform(-.6, .5)))).normalized()*L/5)
    tube(q, [.42, .32, .24, .16, .09, .02], BARK, cM, 3)
for i in range(16): a = rnd.uniform(0, 6.28); z = rnd.uniform(-6, 6.6); dr = Vector((math.cos(a), math.sin(a), .5)); p = Vector((0, 0, z))+dr*.6; tube([p, p+dr*rnd.uniform(.5, 1.6)], [.17, .05], BARK, cM, 2)
CLUB = [o for o in C.objects if o not in CL0]
# ---------- electric train
PAINT = dusted('paint', (.018, .075, .055), .38, .55, .8, 1.2, .0); RED = dusted('red', (.32, .02, .015), .4, 5, 6, 1.2); STEEL = dusted('steel', (.05, .05, .055), .5, .6, .85, 2, .6); ROOFM = dusted('roof', (.06, .065, .07), .6, .75, 1.0, .8); BLK = flat('blk', (.008, .008, .01), .4); RUB = flat('rub', (.02, .02, .022), .5)
g = G('win'); p = g.n.new('ShaderNodeTexCoord').outputs['Object']; sp = g.n.new('ShaderNodeSeparateXYZ'); g.l.new(p, sp.inputs[0]); z = sp.outputs[2]
c = g.mix(g.ramp(z, 1.9, 2.75), (.16, .05, .012), (1., .56, .20)); g.b.inputs['Base Color'].default_value = (.01, .01, .012, 1); g.l.new(c, g.b.inputs['Emission Color']); wn = g.noise(p, 1.4, 2); g.l.new(g.math('MULTIPLY', g.ramp(wn, .3, .6), 5.5), g.b.inputs['Emission Strength']); g.b.inputs['Roughness'].default_value = .08; WIN = g.m
HEADL = flat('headl', (1, .82, .55), .3, 60); TAIL = flat('tail', (1, .03, .01), .3, 25)
LC = 16.4
def car(M, grab=None, lit=True, cab=True):
    objs = []; add = objs.append; prof = [(-1.45, 1.0), (-1.5, 1.4), (-1.5, 3.0), (-1.4, 3.45), (-1.1, 3.75), (-.6, 3.92), (0, 3.97)]; prof += [(-x, z) for x, z in prof[-2::-1]]; n = len(prof); NS = 80; v, f = [], []
    for i in range(NS+1): v += [(x, -LC/2+LC*i/NS, z) for x, z in prof]
    for i in range(NS):
        for j in range(n): a = i*n+j; b = i*n+(j+1) % n; f.append((a, b, b+n, a+n))
    f += [tuple(range(n))[::-1], tuple(NS*n+j for j in range(n))]; o = mesh('hull', v, f, PAINT); o.data.materials.append(ROOFM); add(o)
    for q in o.data.polygons:
        if q.center.z > 3.4 and abs(q.normal.y) < .5: q.material_index = 1
    def strip(x, y0, y1, z0, z1, mat, k=None):
        k = k or max(2, int((y1-y0)*5)); vv, ff = [], []
        for i in range(k+1): y = y0+(y1-y0)*i/k; vv += [(x, y, z0), (x, y, z1)]
        ff = [(2*i, 2*i+2, 2*i+3, 2*i+1) for i in range(k)]; add(mesh('st', vv, ff, mat))
    for sd in (1, -1):
        X = 1.5*sd
        strip(X*1.006, -LC/2+.02, LC/2-.02, 1.42, 1.66, RED)
        for y in np.arange(-6.9, 7., 1.38):
            door = abs(abs(y)-4.14) < .1
            if door:
                strip(X*1.010, y-.72, y+.72, 1.06, 3.12, RUB); strip(X*1.016, y-.66, y-.03, 1.1, 3.06, PAINT); strip(X*1.016, y+.03, y+.66, 1.1, 3.06, PAINT)
                strip(X*1.022, y-.52, y-.16, 2.0, 2.85, WIN if lit else BLK); strip(X*1.022, y+.16, y+.52, 2.0, 2.85, WIN if lit else BLK)
            else: strip(X*1.010, y-.58, y+.58, 1.88, 2.92, RUB); strip(X*1.016, y-.51, y+.51, 1.95, 2.86, (WIN if rnd.random() < .85 else BLK) if lit else BLK); strip(X*1.022, y-.51, y+.51, 2.58, 2.62, RUB)
    for e_ in (-1, 1):
        y = e_*LC/2
        if cab:
            for x in (-.68, .68): add(box((x, y+e_*.03, 2.55), (1.15, .06, .95), RUB)); add(box((x, y+e_*.07, 2.55), (1.02, .05, .82), WIN if lit else BLK))
            add(box((0, y+e_*.03, 1.5), (2.9, .05, .35), RED)); [add(box((x, y+e_*.08, 1.35), (.34, .1, .26), (HEADL if e_ < 0 else TAIL) if lit else BLK)) for x in (-1.05, 1.05)]
        add(box((0, y+e_*.35, .85), (.35, .8, .3), STEEL)); [add(box((x, y+e_*.25, .95), (.4, .3, .4), STEEL)) for x in (-.9, .9)]
    add(box((0, 0, .86), (2.5, LC-1, .28), STEEL)); [add(box((rnd.uniform(-.4, .4), y, .6), (1.8, 1.3, .5), STEEL)) for y in (-1.8, 0, 1.9)]
    for y in (-5.6, 5.6):
        add(box((0, y, .55), (2.2, 2.9, .3), STEEL))
        for dy in (-1.1, 1.1):
            for x in (-.76, .76): bpy.ops.mesh.primitive_cylinder_add(radius=.46, depth=.14, location=(x, y+dy, .46), rotation=(0, math.pi/2, 0), vertices=32); o = bpy.context.object; o.data.transform(o.matrix_basis); o.matrix_world = Matrix(); o.data.materials.append(STEEL); add(o)
    for y in (-4.5, 0, 4.5): add(box((0, y, 4.05), (1.3, 1.7, .3), ROOFM))
    if lit: add(tube([(-.5, 2.4, 4.1), (-.5, 1.2, 4.9), (-.5, 2.4, 5.5)], [.035]*3, STEEL)); add(tube([(.5, 2.4, 4.1), (.5, 1.2, 4.9), (.5, 2.4, 5.5)], [.035]*3, STEEL)); add(tube([(-.8, 2.4, 5.5), (.8, 2.4, 5.5)], [.05]*2, STEEL))
    if grab is not None:                    # crushed where the fist holds it, slightly folded
        for o in objs:
            pts_ = o.data.splines[0].points if o.type == 'CURVE' else o.data.vertices
            for q in pts_:
                x, y, z = q.co[:3]; k = math.exp(-((y-grab)/1.9)**2); wr = noise.noise(Vector((x*1.1, y*1.4, z*1.1)))*.25*k; nx = x*(1-.20*k)+wr; nz = 2.3+(z-2.3)*(1-.17*k)+wr-.012*(y-grab)**2*.35; q.co = (nx, y, nz) if o.type != 'CURVE' else (nx, y, nz, 1)
    for o in objs: o.matrix_world = M @ o.matrix_world
    return objs

# ---------- giant
RV = d['body_v']; BODY = quads('body', RV, d['body_q'], SKIN); BODY.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', RV.astype(np.float32).ravel())
lipU, lipL = H0['oris05'], H0['oris01']; mz = (lipU[2]+lipL[2])/2; ly = lipU[1]; fq_ = d['body_q']; fcR = RV[fq_].mean(1); q3 = fcR-V(0, ly+1.4, mz); fnr = d['nrm'][fq_].mean(1); inn = ((q3*fnr).sum(1) < 0)*(np.abs(fcR[:, 0]) < 2.7)*(fcR[:, 1] > ly+.12)*(fcR[:, 1] < ly+4.6)*(fcR[:, 2]-mz < 1.05)*(fcR[:, 2]-mz > -2.3)*(d['hw'][fq_].mean(1) > .7)
C.objects.unlink(BODY); BODY = quads('body', RV, fq_[~(inn & (fcR[:, 1] > ly+.9))], SKIN); BODY.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', RV.astype(np.float32).ravel()); BODY.data.attributes.new('hand', 'FLOAT', 'POINT').data.foreach_set('value', d['hand'].astype(np.float32)); inn = inn[~(inn & (fcR[:, 1] > ly+.9))]
BODY.data.materials.append(None); g = G('flesh2'); p = g.attr('rest'); n = g.noise(p, 2.2, 8, .65); g.col(g.mix(g.ramp(n, .35, .7), (.20, .022, .020), (.055, .008, .010))); g.b.inputs['Roughness'].default_value = .16; g.b.inputs['Coat Weight'].default_value = .8; g.b.inputs['Subsurface Weight'].default_value = .2; g.b.inputs['Subsurface Radius'].default_value = (.6, .1, .08); g.bump(g.math('ADD', n, g.math('MULTIPLY', g.vor(p, 5), .6)), .14); BODY.data.materials[1] = g.m
BODY.data.polygons.foreach_set('material_index', inn.astype(np.int32)); FLESH2 = g.m
# a real mouth: palate + floor + throat as one soft tube, upper half on the skull, lower half on the jaw
nu, nw = 110, 120; uu, ww = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 2*np.pi, nw, False), indexing='ij'); cyd = .55+9.5*uu; rx = np.interp(uu, [0, .12, .35, .55, .75, 1], [1.75, 2.15, 2.1, 1.35, 1.0, .9]); rz = np.interp(uu, [0, .12, .35, .55, .75, 1], [.55, .95, 1.15, 1.05, .95, .9]); rib = 1-.07*np.sin(uu*85+1.2*np.sin(ww*2))*np.interp(uu, [0, .1, .3, 1], [.3, .6, 1, 1.6])+.10*(fx.vn(np.cos(ww)*3+9+uu*18, np.sin(ww)*3+9, 3)-.5)
def cheek(y):                                 # half width of the head at that depth, so the mouth never pokes through thin cheeks
    m = (d['hw'] > .9) & (np.abs(RV[:, 2]-mz) < .45) & (np.abs(RV[:, 1]-ly-y) < .25); return np.abs(RV[m, 0]).max() if m.sum() > 20 else 9.
fit = float(np.clip(min((cheek(y)-.15)/w for y, w in ((1.4, 2.0), (2.2, 2.15), (3.2, 2.15))), .3, 1)); print('mouth width', round(fit, 2)); rx = rx*fit
CAV = np.stack([rx*rib*np.cos(ww), ly+cyd, mz+rz*rib*np.sin(ww)-np.interp(uu, [0, .4, .7, 1], [0, .1, 1.3, 4.6])], -1).reshape(-1, 3); ci = np.arange(nu*nw).reshape(nu, nw); cq_ = np.stack([ci[:-1], np.roll(ci[:-1], -1, 1), np.roll(ci[1:], -1, 1), ci[1:]], -1).reshape(-1, 4)
jwt = (act.ez(.5-np.sin(ww)*.75)*np.interp(uu, [0, .35, .7, 1], [1, .9, .25, 0])).ravel()
tu, tv_ = np.meshgrid(np.linspace(0, np.pi, 90), np.linspace(0, 2*np.pi, 110, False), indexing='ij'); pap = .035*fx.vn(np.cos(tv_)*np.sin(tu)*26+40, np.cos(tu)*34+40, 5); prf = np.sin(tu)**.75; TNG = np.stack([1.38*min(1, fit*1.1)*prf*np.cos(tv_)*(1-.25*np.cos(tu)), ly+1.0+2.9*(1-np.cos(tu)), mz-.62+.50*prf*np.sin(tv_)-.16*np.exp(-(np.cos(tv_)*prf/.12)**2)*(np.sin(tv_) > 0)+.25*np.sin(tu)], -1)+pap[..., None]*np.stack([0*tu, 0*tu, np.sin(tv_)], -1); ti = np.arange(90*110).reshape(90, 110); tq = np.stack([ti[:-1], ti[1:], np.roll(ti[1:], -1, 1), np.roll(ti[:-1], -1, 1)], -1).reshape(-1, 4)
CAVO = quads('cavity', CAV, cq_, FLESH2); TNGO = quads('tongue2', TNG.reshape(-1, 3), tq, TONG); hom = lambda v: np.c_[v, np.ones(len(v))]
UV_ = np.stack([.22*np.sin(tu)*np.cos(tv_)*(1+.4*(1-np.cos(tu))), ly+5.0+.22*np.sin(tu)*np.sin(tv_), mz+.95-.75*(1-np.cos(tu))], -1).reshape(-1, 3); UVO = quads('uvula', UV_, tq, FLESH2)
def mouthparts(D, t):
    a, b = hom(CAV)@D['head'].T, hom(CAV)@D['jaw'].T; setv(CAVO, (a*(1-jwt[:, None])+b*jwt[:, None])[:, :3]); w = np.clip((TNG[..., 1]-ly-1)/5.8, 0, 1); T_ = TNG.copy(); T_[..., 2] += (1-w)**2*(.25+.35*np.sin(t*4.1))*np.clip(st_jaw(t)/40, 0, 1); T_[..., 0] += (1-w)**2*.35*np.sin(t*2.7); setv(TNGO, (hom(T_.reshape(-1, 3))@D['jaw'].T)[:, :3]); u = UV_.copy(); u[:, 1] += (mz+.95-u[:, 2])*.35*np.sin(t*9); setv(UVO, (hom(u)@D['head'].T)[:, :3])
st_jaw = lambda t: act.state(t)['jaw'] if False else 40
PARTS = {nm: quads(nm, d[nm+'_v'], d[nm+'_q'], m) for nm, m in (('upper-teeth', TOOTH), ('lower-teeth', TOOTH))}
EYES = {}
for s in 'lr': bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=64, ring_count=32); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(EYE); EYES[s] = o
# thick, dirty, broken nails
g = G('nail'); p = g.attr('rest'); nn = g.noise(g.geo('Position'), 6, 8, .7); g.col(g.mix(g.ramp(nn, .35, .7), (.20, .145, .070), (.035, .022, .013))); g.b.inputs['Roughness'].default_value = .38; g.bump(nn, .05); NAILM = g.m; NAILS = []
for sd in 'LR':
    a0, n0, b0, _ = rig.HAND[sd]
    for f in range(1, 6):
        bn = 'finger%d-3.%s' % (f, sd); j0, tp = H0[bn], rig.T0[bn]; u_ = unit(tp-j0); dn = -n0 if f > 1 else unit(-n0*.55+b0*.85); dn = unit(dn-u_*(u_@dn)); sn = np.cross(u_, dn); q = RV-j0; al = q@u_; Lb = np.linalg.norm(tp-j0); pr = q-np.outer(al, u_); rr = np.linalg.norm(pr, axis=1); m = (al > Lb*.35) & (al < Lb*.85) & (rr < 1.0) & (d['hand'] > .5) & ((pr@dn) > .7*rr); r_ = float(np.median(rr[m])) if m.sum() > 5 else .42; edge = al[(rr < .6) & (d['hand'] > .5) & (al < Lb*2)].max()
        S_, TH = np.meshgrid(np.linspace(0, 1, 16), np.linspace(-1.05, 1.05, 15), indexing='ij'); st_ = edge-.62; en = edge+.34+.10*np.sin(TH*5+f)+.05*np.sin(TH*13+f*2)-.16*TH**2; ln_ = st_+(en-st_)*S_; rad = r_*(1.04+.05*np.sin(S_*3))-np.maximum(ln_-edge+.12, 0)*.42; P_ = j0+ln_[..., None]*u_+rad[..., None]*(np.cos(TH)[..., None]*dn+np.sin(TH)[..., None]*sn*.98); ii = np.arange(16*15).reshape(16, 15); o = quads('nail', P_.reshape(-1, 3), np.stack([ii[:-1, :-1], ii[1:, :-1], ii[1:, 1:], ii[:-1, 1:]], -1).reshape(-1, 4), NAILM); mo = o.modifiers.new('s', 'SOLIDIFY'); mo.thickness = .07; mo.offset = 0; NAILS.append((o, bn))
# hair
hz = np.load(rig.DATA+'/hair.npz'); HR = {}
for n in map(str, hz['names']):
    P = hz[n+'_P']; m = int(len(P)*HAIRD); P = P[:m]; K = P.shape[1]; cu = bpy.data.hair_curves.new(n); cu.add_curves([K]*m); g_ = np.linspace(0, 1, K); cu.attributes.new('radius', 'FLOAT', 'POINT').data.foreach_set('value', np.tile(float(hz[n+'_r'])*(1-.8*g_**2)/math.sqrt(HAIRD), m).astype(np.float32)); cu.materials.append(HAIR); o = bpy.data.objects.new(n, cu); C.objects.link(o); HR[n] = (o, P[:, 0], np.diff(P, axis=1), hz[n+'_k'][:m], hz[n+'_w'][:m], g_)
ey, ez_ = H0['eye.L'][1], H0['eye.L'][2]; hcen = V(0, H0['head'][1]-1.0, ez_-.3)
def hair(st, prev):
    M = np.stack([st['D'][b] for b in rig.USED])[:, :3].astype(np.float32); Mp = np.stack([prev['D'][b] for b in rig.USED])[:, :3].astype(np.float32); HD = st['D']['head']; CH = st['D']['spine01']
    for n, (o, p0, sg, k, w, g_) in HR.items():
        B = np.einsum('ni,nijk->njk', w, M[k]); Bp = np.einsum('ni,nijk->njk', w, Mp[k]); h = np.c_[p0, np.ones(len(p0), np.float32)]; r = np.einsum('njk,nk->nj', B, h); lag = np.clip(r-np.einsum('njk,nk->nj', Bp, h), -2.2, 2.2)
        a = np.einsum('njk,nmk->nmj', B[:, :, :3], sg); long = n in ('scalp', 'beard', 'skirt', 'back'); gr = np.clip(g_[1:]*(2.2 if long else .7), 0, .94 if long else .4)[None, :, None]; ln = np.linalg.norm(sg, axis=2, keepdims=True); f = np.arctan2(HD[0, 1], HD[1, 1]) if n in ('scalp', 'beard') else 0; Rz = np.array([[np.cos(f), np.sin(f), 0], [-np.sin(f), np.cos(f), 0], [0, 0, 1]], np.float32); w_ = sg@Rz.T; w_[:, :, 2] -= .35*ln[:, :, 0]*long
        s_ = a*(1-gr)+w_*gr; s_ *= ln/(np.linalg.norm(s_, axis=2, keepdims=True)+1e-9); P = np.concatenate([r[:, None], r[:, None]+np.cumsum(s_, 1)], 1); L = ln.sum(1)[:, :, None] if False else ln.sum(1, keepdims=True); P -= lag[:, None]*(g_[None, :, None]**1.6)*np.minimum(1, L/6)*.9
        if long and n != 'skirt':
            for MM, c, e, on in ((HD, hcen, (3.35, 3.95, 4.3), 1), (CH, V(0, .2, 23.6), (6.3, 4.3, 5.4), 1)):
                q = (P-MM[:3, 3].astype(np.float32))@MM[:3, :3].astype(np.float32); u = (q-c)/np.array(e); l = np.linalg.norm(u, axis=2); m = (l < 1) & (l > (.0 if MM is HD else .6)) & (g_[None] > .05); q[m] = c+(q[m]-c)/np.maximum(l[m], .2)[:, None]
                if MM is HD and n == 'scalp': face = (q[:, :, 1] < ey+3.0) & (q[:, :, 2] < ez_+4.2) & (q[:, :, 2] > ez_-9); lim = 2.95+.35*np.sin(np.arange(len(q))*.21)[:, None]; m2 = face & (np.abs(q[:, :, 0]) < lim); q[:, :, 0] = np.where(m2, np.where(q[:, :, 0] >= 0, 1, -1)*(lim*.7+np.abs(q[:, :, 0])*.3), q[:, :, 0]); m = m | m2
                P[m] = (q@MM[:3, :3].T+MM[:3, 3])[m]
        o.data.attributes['position'].data.foreach_set('vector', P.astype(np.float32).ravel()); o.data.update_tag()
# junk in the beard: the torn-off signal
SGO = []; b0 = set(C.objects); I4 = Matrix(); tube([(0, .1, -2.6), (0, .1, 1.2)], [.10]*2, POLE_, None, 5); box((0, 0, .75), (.85, .35, 1.9), BLK_, None, .08); SIGM = flat('sgr', (1, .03, .01), .3, 70)
for z, m in ((1.25, SIGM), (.75, flat('sgy', (.35, .2, .02), .3)), (.25, flat('sgg', (.02, .25, .06), .3))): box((0, -.2, z), (.34, .06, .34), m, None, .1); tube([(0, -.2, z+.24), (0, -.62, z+.18)], [.25, .25], BLK_, None, 3)
SGO = [o for o in C.objects if o not in b0]; SGM = Matrix.Translation(Vector(lipL)+Vector((-1.75, -1.0, -2.3))) @ Matrix.Rotation(-.55, 4, 'Y') @ Matrix.Rotation(.25, 4, 'X') @ Matrix.Scale(.8, 4); SGL = light('POINT', (0, 0, 0), None, 160, (1, .04, .015), .2)
# ---------- train: two whole cars, one that gets eaten
WIN2 = WIN.copy(); HL2 = HEADL.copy(); keep = (WIN, HEADL); base_w = 5.5
def joined(objs, name):
    bpy.ops.object.select_all(action='DESELECT'); dg = bpy.context.evaluated_depsgraph_get(); V_, F_, MI, mats_ = [], [], [], []; off = 0
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); v = np.array([tuple(o.matrix_world @ q.co) for q in me.vertices]); V_.append(v); ms = [s_.material for s_ in o.material_slots]
        for m in ms:
            if m not in mats_: mats_.append(m)
        for q in me.polygons: F_.append([off+i for i in q.vertices]); MI.append(mats_.index(ms[q.material_index]))
        off += len(v); e.to_mesh_clear()
    for o in objs: bpy.data.objects.remove(o)
    return np.concatenate(V_), F_, np.array(MI), mats_
objs = car(Matrix()); bpy.context.view_layer.update(); CV, CF, CMI, CMT = joined(objs, 'car'); 
def carobj(name, faces, v, swap=False):
    me = bpy.data.meshes.new(name); u = np.unique(np.concatenate([CF[i] for i in faces])); mp = {a: b for b, a in enumerate(u)}; me.from_pydata(v[u].tolist(), [], [[mp[i] for i in CF[j]] for j in faces]); [me.materials.append((WIN2 if m == WIN else HL2 if m == HEADL else m) if swap else m) for m in CMT]; me.polygons.foreach_set('material_index', CMI[faces].astype(np.int32)); me.update(); o = bpy.data.objects.new(name, me); C.objects.link(o); return o, u
allf = np.arange(len(CF)); w0, _ = carobj('car0', allf, CV); w0.matrix_world = mx(act.CAR0@act.S_@np.array([[1, 0, 0, 0], [0, 1, 0, LC+1.1], [0, 0, 1, 0], [0, 0, 0, 1.]]))
o = bpy.data.objects.new('car00', w0.data); C.objects.link(o); o.matrix_world = w0.matrix_world @ Matrix.Translation((0, LC+1.1, 0))
fc = np.array([CV[f].mean(0) for f in CF]); jag = CUT+.55*np.array([noise.noise(Vector((p_[0]*1.7, 3, p_[2]*1.7))) for p_ in fc])*2; front = np.nonzero(fc[:, 1] < jag)[0]; rear = np.nonzero(fc[:, 1] >= jag)[0]
nzv = np.array([tuple(noise.noise_vector(Vector((a*1.2, b*1.2, c*1.2)))) for a, b, c in CV]); nzf = np.array([tuple(noise.noise_vector(Vector((a*2.9, b*2.9, c*2.9)))) for a, b, c in CV])
def crush(c_bite, c_fist, loose):
    v = CV.copy(); k = np.exp(-((v[:, 1]-act.GRIP)/1.7)**2)*c_fist; v[:, 0] *= 1-.14*k; v[:, 2] = 2.4+(v[:, 2]-2.4)*(1-.13*k); v += nzv*.22*k[:, None]
    y = v[:, 1]-CUT; b = np.exp(-(y/1.15)**2)*c_bite; v[:, 2] = 2.3+(v[:, 2]-2.3)*(1-.42*b); v[:, 0] *= 1+.10*b; v += (nzf*.42+nzv*.35)*b[:, None]; v += nzf*loose*np.exp(-np.abs(y)/.5)[:, None]*.7; v[:, 2] -= .010*c_fist*(v[:, 1]-act.GRIP)**2*.5; return v
REAR, ru = carobj('rear', rear, CV, True); FRONT, fu = carobj('front', front, CV, True)
cr = CV.copy(); cc = V(0, -LC/2+2.2, 2.3); cr = cc+(cr-cc)*V(.86, .62, .74)+nzv*.95+nzf*.55; SPAT, su = carobj('spat', front, cr-cc, True); SPAT.data.materials[CMT.index(WIN)] = BLK; SPAT.data.materials[CMT.index(HEADL)] = BLK
# guts of the torn end: ribs, seats, cables (in car space)
b0 = set(C.objects); SEAT = flat('seat', (.05, .06, .16), .8); INNER = flat('inner', (.20, .18, .14), .6)
for i in range(16): x = rnd.uniform(-1.3, 1.3); z = rnd.choice((rnd.uniform(.9, 1.3), rnd.uniform(3.3, 3.8))); e_ = Vector((rnd.uniform(-.7, .7), -rnd.uniform(.5, 1.7), rnd.uniform(-.7, .5))); p_ = Vector((x, CUT+.5, z)); tube([p_+Vector((0, .8, 0)), p_, p_+e_*.5+Vector((0, 0, .1)), p_+e_], [.045, .045, .04, .03], STEEL, None, 2)
for i in range(14): x = rnd.uniform(-1.2, 1.2); L_ = rnd.uniform(.9, 2.8); p_ = Vector((x, CUT+.4, rnd.uniform(1.4, 3.7))); tube([p_, p_+Vector((.1, -.5, .05)), p_+Vector((rnd.uniform(-.5, .5), -.8, -L_*.5)), p_+Vector((rnd.uniform(-.6, .6), -.7, -L_))], [.022]*4, rnd.choice((BLK_, RED, BLK_)), None, 2)
for i in range(5): x = (-.9, -.35, .4, .95, .9)[i]; y = CUT+.5+.5*(i % 2); box((x, y, 1.55), (.48, .5, .12), SEAT, None, .04); box((x, y+.25, 1.95), (.48, .10, .75), SEAT, None, .04)
box((0, CUT+4, 1.22), (2.7, 7, .06), INNER); box((0, CUT+4, 3.5), (2.5, 7, .05), INNER)
GUTS = [o for o in C.objects if o not in b0]
CL = [light('POINT', (0, 0, 0), None, 260, (1, .55, .22), .5, 1, .5) for _ in range(3)]
# ---------- swarms of rigid bits, one mesh each
CUBE = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]); CQ = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); t_ = (1+5**.5)/2; ICO = np.array([(-1, t_, 0), (1, t_, 0), (-1, -t_, 0), (1, -t_, 0), (0, -1, t_), (0, 1, t_), (0, -1, -t_), (0, 1, -t_), (t_, 0, -1), (t_, 0, 1), (-t_, 0, -1), (-t_, 0, 1)])/2; IT = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
class Swarm:
    def __init__(s, name, bits, mat, ico=False, along=False):
        s.b, s.along = bits, along; n = len(bits.p); R = np.random.default_rng(3); sh = ICO if ico else CUBE; s.v = sh[None]*(bits.size[:, None, None] if bits.size.ndim == 1 else bits.size[:, None]); s.v = s.v*R.uniform(.6, 1.35, (n, len(sh), 1)) if not along else s.v; f = IT if ico else CQ; s.o = quads(name, s.v.reshape(-1, 3), (f[None]+np.arange(n)[:, None, None]*len(sh)).reshape(-1, f.shape[1]), mat); s.o.data.shade_flat()
    def set(s, t, life=None):
        p, a, on = s.b.at(t)
        if life: on = on & (t-s.b.t0 < life)
        if s.along: q, _, _ = s.b.at(t+.02); u = q-p; u /= np.linalg.norm(u, axis=1)[:, None]+1e-9; e1 = np.cross(u, V(.3, .8, .1)); e1 /= np.linalg.norm(e1, axis=1)[:, None]+1e-9; M = np.stack([e1, np.cross(u, e1), u], 2)
        else: M = fx.rotm(s.b.ax, a)
        v = np.einsum('nij,nmj->nmi', M, s.v)+p[:, None]; v[~on] = V(0, 0, -50); setv(s.o, v.reshape(-1, 3))
SNOWM = None
# ---------- ground
SN = fx.Snow(.15 if SC > 30 else .22); g = G('snow'); p = g.geo('Position'); dg_ = g.n.new('ShaderNodeAttribute'); dg_.attribute_name = 'dug'; dv = dg_.outputs['Fac']; n1 = g.noise(p, .5, 8); n2 = g.noise(p, 2.2, 10, .65); n3 = g.noise(p, 14, 6); g.col(g.mix(g.ramp(g.math('MULTIPLY_ADD', n2, .5, dv), .52, .78), g.mix(g.ramp(n1, .58, .78), (.70, .75, .84), (.36, .37, .39)), g.mix(n3, (.016, .012, .009), (.052, .040, .030)))); g.b.inputs['Roughness'].default_value = .55; g.b.inputs['Subsurface Weight'].default_value = .08; g.bump(g.math('ADD', n2, g.math('MULTIPLY', n3, .6)), .22); SNOWM = g.m
ix = np.arange(SN.nx*SN.ny).reshape(SN.ny, SN.nx); GRD = quads('patch', np.stack([SN.x, SN.y, SN.z0], 1), np.stack([ix[:-1, :-1], ix[:-1, 1:], ix[1:, 1:], ix[1:, :-1]], -1).reshape(-1, 4), SNOWM); DUG = GRD.data.attributes.new('dug', 'FLOAT', 'POINT')
Nn = 170; xs = np.unique(np.r_[np.linspace(-90, 90, Nn), fx.Snow.LO[0], fx.Snow.HI[0]]); ys = np.unique(np.r_[np.linspace(-52, 130, Nn), fx.Snow.LO[1], fx.Snow.HI[1]]); gx, gy = np.meshgrid(xs, ys); ix = np.arange(gx.size).reshape(gx.shape); qf = np.stack([ix[:-1, :-1], ix[:-1, 1:], ix[1:, 1:], ix[1:, :-1]], -1).reshape(-1, 4); cxy = np.stack([gx.ravel(), gy.ravel()], 1)[qf].mean(1); keepf = ~((cxy[:, 0] > fx.Snow.LO[0]) & (cxy[:, 0] < fx.Snow.HI[0]) & (cxy[:, 1] > fx.Snow.LO[1]) & (cxy[:, 1] < fx.Snow.HI[1])); quads('far', np.stack([gx.ravel(), gy.ravel(), fx.base(gx.ravel(), gy.ravel())], 1), qf[keepf], SNOWM)
CLOD = Swarm('clods', fx.clods(SN), SNOWM, True); POW = Swarm('powder', fx.powder(SN), flat('pow', (.8, .85, .95), .7, .02), False); DB = fx.debris()
GLASS = flat('glass', (.25, .32, .34), .05, 0, .4, 1); DS = dict(metal=Swarm('d_metal', DB['metal'], STEEL), paint=Swarm('d_paint', DB['paint'], PAINT), glass=Swarm('d_glass', DB['glass'], GLASS), spark=Swarm('d_spark', DB['spark'], flat('spark', (1, .45, .10), .4, 160), False, True), dust=Swarm('d_dust', DB['dust'], INNER, True))
RAIL = flat('rail', (.32, .32, .34), .28, 0, 1); WOOD = dusted('wood', (.05, .04, .033), .85, .5, .75, 4)
for tx in (TX, 2.6):
    for x in (-.76, .76): box((tx+x*CS, 40, .20), (.075, 180, .16), RAIL)
    for i in range(190): box((tx, -48+i*.72, .05), (2.3, .25, .16), WOOD)
POLE = dusted('pole', (.05, .055, .06), .5, .7, .9, 3, .5); WHITE = dusted('white', (.6, .6, .6), .5, .8, 1); STR = flat('stripe', (.45, .015, .01), .45)
# crossing signal, left foreground
sx_, sy = -5.2, -29.5; tube([(sx_, sy, 0), (sx_, sy, 3.9)], [.075]*2, POLE, None, 6)
for a in (.62, -.62): box((0, 0, 0), (1.55, .04, .2), WHITE, Matrix.Translation((sx_, sy-.1, 3.65)) @ Matrix.Rotation(a, 4, 'Y')); [box((s*.62, -.03, 0), (.3, .03, .2), STR, Matrix.Translation((sx_, sy-.1, 3.65)) @ Matrix.Rotation(a, 4, 'Y')) for s in (1, -1)]
box((sx_, sy-.05, 2.75), (1.25, .08, .5), BLK, None, .05)
for s, on in ((-.36, 1), (.36, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=.17, depth=.06, location=(sx_+s, sy-.12, 2.75), rotation=(math.pi/2, 0, 0)); bpy.context.object.data.materials.append(flat('sig%d' % on, (1, .02, .01), .3, 40 if on else .15))
    tube([(sx_+s, sy-.1, 2.96), (sx_+s, sy-.42, 2.94)], [.19, .19], BLK)
light('POINT', (sx_-.36, sy-.5, 2.75), None, 55, (1, .03, .01), .15)
bM = Matrix.Translation((sx_+.5, sy+.1, 1.05)) @ Matrix.Rotation(-.05, 4, 'Y'); [box((.35+i*.7, 0, 0), (.7, .06, .13), STR if i % 2 else WHITE, bM) for i in range(9)]
def mast(x, y, lamp=True, tilt=0):
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(tilt, 4, 'Y'); s = -1 if x > 5 else 1
    for a, b in ((-.16, -.16), (.16, -.16), (-.16, .16), (.16, .16)): tube([(a, b, 0), (a*.6, b*.6, 8.6)], [.035]*2, POLE, M, 1)
    for i in range(16): z = i*.54; k = 1-.4*z/8.6; [tube([(-.16*k, q*k, z), (.16*k, q*k, z+.5)], [.02]*2, POLE, M, 1) for q in (-.16, .16)]
    tube([(0, 0, 6.9), (s*3.6, 0, 7.2)], [.045]*2, POLE, M, 2); tube([(0, 0, 8.4), (s*3.0, 0, 7.2)], [.03]*2, POLE, M, 2)
    if lamp: tube([(0, 0, 8.3), (-s*0+s*1.3, -.6, 8.9)], [.04]*2, POLE, M, 2); box((s*1.5, -.7, 8.85), (.7, .3, .1), flat('lh', (1, .6, .28), .4, 45), M); light('SPOT', M @ Vector((s*1.5, -.7, 8.7)), M @ Vector((s*2.2, -1.5, 0)), 3600, (1, .58, .26), .2, 2.5)

mast(17, -24); mast(17, 6); mast(17, 36, False); mast(-20, -14); mast(-33, 26)
# ---------- mouth: slime, drool, bits of train between the teeth
g = G('slime'); g.b.inputs['Base Color'].default_value = (.62, .58, .45, 1); g.b.inputs['Roughness'].default_value = .04; g.b.inputs['Transmission Weight'].default_value = .75; g.b.inputs['IOR'].default_value = 1.36; g.b.inputs['Coat Weight'].default_value = 1; SLIME = g.m; R_ = np.random.default_rng(6)
uv, lv = d['upper-teeth_v'], d['lower-teeth_v']; ui = R_.choice(np.nonzero(uv[:, 1] < np.quantile(uv[:, 1], .75))[0], 34); li = np.array([np.argmin(np.abs(lv[:, 0]-uv[i, 0]*R_.uniform(.7, 1.2))+np.abs(lv[:, 1]-uv[i, 1])*.6) for i in ui]); NS, KS = 34, 12; ND = 30; di = R_.choice(np.nonzero(np.abs(lv[:, 0]) < 1.7)[0], ND); dl = R_.uniform(.6, 3.6, ND)*R_.random(ND)
SD = 7; sa = np.linspace(0, 2*np.pi, SD, False); s_i = np.arange((NS+ND)*KS*SD).reshape(NS+ND, KS, SD); SLO = quads('slime', np.zeros(((NS+ND)*KS*SD, 3)), np.stack([s_i[:, :-1], np.roll(s_i[:, :-1], -1, 2), np.roll(s_i[:, 1:], -1, 2), s_i[:, 1:]], -1).reshape(-1, 4), SLIME); rs = R_.uniform(.008, .034, NS)
def slime(st, t, amt):
    U, L = rig.skin('upper-teeth', st['D'])[ui], rig.skin('lower-teeth', st['D'])[li]; u = np.linspace(0, 1, KS)[None, :, None]; P = U[:, None]*(1-u)+L[:, None]*u; ln = np.linalg.norm(U-L, axis=1)[:, None, None]; P[:, :, 2] -= (4*u*(1-u)*ln*.10)[:, :, 0]; P += (np.sin(u*3.14)*np.sin(t*5+np.arange(NS)[:, None, None]))*V(.09, .05, 0); r = rs[:, None]*(1.0-.72*np.sin(np.pi*u[:, :, 0]))*np.clip(1.6-ln[:, :, 0]*.25, .3, 1.3)*amt*(np.arange(NS)[:, None]/NS < amt+.1)
    b = rig.skin('lower-teeth', st['D'])[di]+st['fdir']*.55; Lg = dl*amt*(1+.25*np.sin(t*1.7+np.arange(ND))); Q = b[:, None]+V(0, 0, -1)*(u*Lg[:, None, None])+V(.35, .2, 0)*np.sin(t*2.4+np.arange(ND)[:, None, None]*.6)*u*u*Lg[:, None, None]*.25; rd = np.tile(.014+.045*u[:, :, 0]**6, (ND, 1))*amt*(Lg[:, None] > .1)
    A_ = np.concatenate([P, Q]); R2 = np.concatenate([r, rd])[:, :, None, None]; tn = np.gradient(A_, axis=1); tn /= np.linalg.norm(tn, axis=2, keepdims=True)+1e-9; e1 = np.cross(tn, V(.2, 1, .1)); e1 /= np.linalg.norm(e1, axis=2, keepdims=True)+1e-9; e2 = np.cross(tn, e1); setv(SLO, (A_[:, :, None]+R2*(e1[:, :, None]*np.cos(sa)[None, None, :, None]+e2[:, :, None]*np.sin(sa)[None, None, :, None])).reshape(-1, 3))
def stuck(v, n, seed, up):                   # shards wedged at the gum line, rest space
    R = np.random.default_rng(seed); i = R.integers(0, len(v), n); p_ = v[i]+R.normal(0, .10, (n, 3)); sz = np.stack([R.uniform(.05, .40, n), R.uniform(.05, .5, n), R.uniform(.015, .06, n)], 1); B = fx.Bits(np.zeros(n), p_, p_*0, sz, seed); return np.einsum('nij,nmj->nmi', fx.rotm(B.ax, B.a0), CUBE[None]*sz[:, None])+p_[:, None]
STK = []
for nm, v, b, seed in (('su', uv, 'head', 1), ('sl', lv, 'jaw', 2), ('st', TNG.reshape(-1, 3)[(np.sin(tv_) > .3).ravel()], 'jaw', 3)):
    for k, m in enumerate((STEEL, PAINT, GLASS, RED)): w = stuck(v, (22, 14, 40, 6)[k], seed*10+k, 0); STK.append((quads(nm+str(k), w.reshape(-1, 3), (CQ[None]+np.arange(len(w))[:, None, None]*8).reshape(-1, 4), m), b))
b0 = set(C.objects); tc_ = Vector((0, ly+3.6, mz-.25))
for i in range(4): p_ = tc_+Vector((rnd.uniform(-1, 1), rnd.uniform(-1.2, .8), .5)); tube([p_, p_+Vector((.3, .3, .5)), p_+Vector((rnd.uniform(-1, 1), .8, .7)), p_+Vector((rnd.uniform(-1.4, 1.4), 1.4, .3))], [.035]*4, rnd.choice((BLK_, RED)), None, 3)
MS = Matrix.Translation(tc_+Vector((.55, .5, .55))) @ Matrix.Rotation(.7, 4, 'X') @ Matrix.Rotation(.5, 4, 'Z'); box((0, 0, 0), (.55, .55, .14), SEAT, MS, .05); box((0, .27, .4), (.55, .12, .8), SEAT, MS, .05)
MW = Matrix.Translation(tc_+Vector((-.75, .3, .6))) @ Matrix.Rotation(1.0, 4, 'Y') @ Matrix.Rotation(.4, 4, 'X'); [box(c_, s_, STEEL, MW) for c_, s_ in (((0, 0, .5), (1.1, .07, .07)), ((0, 0, -.5), (1.1, .07, .07)), ((.55, 0, 0), (.07, .07, 1.07)), ((-.55, 0, 0), (.07, .07, 1.07)))]
STK += [(o, 'jaw') for o in C.objects if o not in b0]; STKR = [(o, b, o.matrix_world.copy()) for o, b in STK]; THL = light('POINT', (0, 0, 0), None, 60, (1, .55, .25), .15)
# ---------- lights
BACK = light('AREA', (-30, 300, 150), (0, 0, 20), 560000, (.36, .52, 1), 130, 1, 1); RIM = [light('AREA', (0, 0, 0), None, e, (.40, .56, 1), 9, 1, 0) for e in (30000, 24000)]; KEYL = light('SPOT', (0, 0, 0), None, 11000, (1, .66, .38), .5, .55, .04); LOW = light('SPOT', (0, 0, 0), None, 9000, (1, .62, .30), .6, .9, .06); FILL = light('AREA', (0, 0, 0), None, 1500, (.5, .65, 1), 14, 1, 0); PH = light('SPOT', (0, 0, 0), None, 500, (.95, .97, 1), .06, 1.7, 0)
light('SPOT', (-15, -6, 9), (-12, 8, 0), 5200, (1, .62, .30), .4, 1.9, .5)
for o in RIM+[KEYL, LOW, FILL, PH]: o.visible_volume_scatter = False
def aim_(o, p, q): o.location = p; o.rotation_euler = (Vector(q)-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
# ---------- snowfall, fog, world
FL = flat('flake', (.85, .9, 1), .6, .06); NF = 1500; fr0 = np.random.default_rng(9); FP = fr0.random((NF, 3))*V(60, 56, 44)+V(-34, -46, 0); FVEL = np.stack([fr0.normal(.9, .5, NF), fr0.normal(-.2, .4, NF), -fr0.uniform(1.6, 3.0, NF)], 1); fbit = fx.Bits(np.zeros(NF), FP, FVEL, fr0.uniform(.010, .030, NF), 5); FLK = Swarm('flakes', fbit, FL, True)
def flakes(t, cam):
    p = FP+FVEL*t+np.stack([np.sin(t*1.3+FP[:, 1]), np.cos(t*1.1+FP[:, 0]), 0*FP[:, 0]], 1)*.25; lo = V(-34, -46, 0); p = (p-lo) % V(60, 56, 44)+lo; m = np.linalg.norm(p-cam, axis=1) < 1.6; p[m, 2] = -50; setv(FLK.o, (FLK.v+p[:, None]).reshape(-1, 3))
def fogbox(c, s, dens): fog = box(c, s, None); m = bpy.data.materials.new('fog'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); vs = nt.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = dens; vs.inputs['Anisotropy'].default_value = .35; vs.inputs['Color'].default_value = (.8, .88, 1, 1); mo = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(vs.outputs[0], mo.inputs['Volume']); fog.data.materials.append(m); return vs
FOG = fogbox((0, 35, 34), (190, 156, 70), .0062); fogbox((0, 72, 33), (188, 80, 66), .011)
W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = (.010, .017, .034, 1); W.node_tree.nodes['Background'].inputs[1].default_value = .9
cdt = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cdt); C.objects.link(cam); S.camera = cam; cdt.sensor_fit = 'VERTICAL'; cdt.sensor_height = 36; cdt.clip_end = 600; cdt.clip_start = .03
EMW = [n for n in WIN2.node_tree.nodes if n.type == 'MATH' and n.operation == 'MULTIPLY' and abs(n.inputs[1].default_value-5.5) < 1e-3][0]; HLB = HL2.node_tree.nodes['Principled BSDF']; SGB = SIGM.node_tree.nodes['Principled BSDF']
def vis(o, on): o.hide_render = not on
def power(t):                                 # electricity in the eaten car
    f = 1.
    if t > T['grab']: f = .55+.45*(math.sin(t*31)*math.sin(t*17.3) > -.35)
    if T['bite'] < t < T['tear']+.5: f = 1.6*(math.sin(t*90) > .2)
    if t > T['tear']+.5: f = .9*(.45+.55*(math.sin(t*23)*math.sin(t*7.1) > -.2)*(math.sin(t*2.3) > -.75))
    return f
# ---------- per frame
def frame_(f):
    t = f/act.FPS; act.state.cam = None
    if t > T['take']: act.state(t)             # settle the look-at target
    prev = act.state(t-.16); act.state.cam = None; st = act.state(t); st = act.state(t); D = st['D']
    setv(BODY, rig.skin('body', D)); [setv(o, rig.skin(n, D)) for n, o in PARTS.items()]; mouthparts(D, t); [vis(o, t > 9.2) for o in (CAVO, UVO)]; [setattr(o, 'matrix_world', mx(D[b])) for o, b in NAILS]; hair(st, prev)
    tgt = ap(st['car'], V(0, -3, 2.4)) if 6.6 < t < T['bite']-.4 else st['cam']
    for s, o in EYES.items(): v = rig.skin(s+'-eye', D); c = (v.min(0)+v.max(0))/2; o.location = c; o.scale = (float(np.linalg.norm(v-c, axis=1).mean()),)*3; o.rotation_euler = (Vector(tgt)-Vector(c)).to_track_quat('Z', 'Y').to_euler()
    J_ = mx(D['jaw']); [setattr(o, 'matrix_world', J_ @ SGM) for o in SGO]; bl = 1. if (t*1.15) % 1 < .55 else .03; SGL.location = J_ @ SGM @ Vector((0, -.8, 1.25)); SGL.data.energy = 170*bl; SGB.inputs['Emission Strength'].default_value = 70*bl
    # car
    M = mx(st['car']); br = st['broken']; cb = float(ss(T['bite']-.02, T['bite']+.14, t)); v = crush(cb, float(ss(T['grab']-.05, T['grab']+.2, t)), float(ss(T['tear'], T['tear']+.25, t))); setv(REAR, v[ru]); REAR.matrix_world = M; torn = t >= T['tear']; setv(FRONT, v[fu]); vis(FRONT, not torn); FRONT.matrix_world = M
    for o in GUTS: o.matrix_world = M; vis(o, torn)
    sp = fx.spat(t); vis(SPAT, sp is not None); SPAT.matrix_world = mx(sp) if sp is not None else Matrix()
    pw = power(t); EMW.inputs[1].default_value = 5.5*pw; HLB.inputs['Emission Strength'].default_value = 60*pw
    for L, p_, e in zip(CL, ((-2.6, -5.2 if not torn else -2.4, 2.8), (2.6, -5.5 if not torn else -2.0, 2.8), (0, -LC/2-1 if not torn else CUT-.4, 2.6)), (330, 330, 420 if not torn else 300)): L.location = M @ Vector(p_); L.data.energy = e*pw
    cm = mx(st['club']) @ cM; [setattr(o, 'matrix_world', cm) for o in CLUB]
    z, dz = SN.z(t); setv(GRD, np.stack([SN.x, SN.y, z], 1)); DUG.data.foreach_set('value', np.clip(-dz/.75, 0, 1.2).astype(np.float32)); CLOD.set(t); POW.set(t, 2.4); [w.set(t, .75 if k == 'spark' else (3.5 if k == 'dust' else None)) for k, w in DS.items()]; flakes(t, st['cam'])
    am = float(.35+.65*ss(T['tear'], 11.6, t)); slime(st, t, am); vis(SLO, True)
    for o, b, r0 in STKR: o.matrix_world = mx(D[b]) @ r0; vis(o, t > T['tear'])
    THL.location = ap(D['head'], V(.5, ly+5.6, mz-.2)); THL.data.energy = (130*float(ss(T['face'], T['toss'], t))*(1-.97*float(ss(T['inside']+.3, T['shut']+.45, t)))*(.45+.55*(math.sin(t*29)*math.sin(t*13) > -.4)))
    r = Vector(st['root']); hp = Vector(ap(D['head'], H0['head']+V(0, -3, .5))); aim_(RIM[0], r+Vector((34, 16, 84)), hp); aim_(RIM[1], r+Vector((-34, 14, 82)), hp); near = float(ss(T['face']-.7, T['face'], t)); KX = -13+27*float(ss(T['take']-.12, T['take']+.45, t)); aim_(KEYL, Vector((KX, max(r.y-34, -58), 6)), hp-Vector((0, 0, 1))); KEYL.data.energy = 30000*(1-.55*near)*min(1., max(.25, (Vector((KX, max(r.y-34, -58), 6))-hp).length/40)**1.4); aim_(LOW, Vector((3, max(r.y-34, -56), 7)), r+Vector((0, 0, 15))); LOW.data.energy = 17000*(1-.6*near); aim_(FILL, Vector((-4, -58, 26)), hp)
    cp = Vector(st['cam']); cam.location = cp; q = (Vector(st['aim'])-cp).to_track_quat('-Z', 'Y'); cam.rotation_euler = q.to_euler(); cam.rotation_euler.rotate_axis('Z', math.radians(st['roll'])); cdt.lens = st['lens']; dist = max(.6, (Vector(st['mouth'])-cp).length); aim_(PH, cp+Vector((.12, 0, .12)), st['aim']); nf = near; hd_ = float(np.linalg.norm(act.unhand('R', D['wrist.R'])[0]-st['cam'])); PH.data.energy = (500+(min(620., max(95., 24*hd_**2))-500)*float(ss(T['free']+.3, T['free']+.65, t)))*(1-nf)+nf*2300*(max(dist, 1.6)/9)**1.7*(1-.62*float(ss(T['toss']+.25, T['inside'], t)))*(1-float(ss(T['inside']+.25, T['shut']+.35, t))); BACK.data.energy = 560000*(1-.88*near); FOG.inputs['Density'].default_value = .0062*(1-.75*near); KEYL.data.volume_factor = LOW.data.volume_factor = 0 if t > 20 else .05
    S.frame_set(f); bpy.context.view_layer.update(); return st
S.render.engine = 'CYCLES'; c = S.cycles; c.samples = SPP; c.use_denoising = True; c.max_bounces = 5; c.transmission_bounces = 4; c.volume_bounces = 0; c.sample_clamp_indirect = 3; c.sample_clamp_direct = 12; c.use_adaptive_sampling = True; c.adaptive_threshold = .03
try:
    pr = bpy.context.preferences.addons['cycles'].preferences
    for k in ('OPTIX', 'CUDA'):
        try: pr.compute_device_type = k; pr.get_devices(); gp = [q for q in pr.devices if q.type == k]
        except Exception: gp = []
        if gp: [setattr(q, 'use', q.type == k) for q in pr.devices]; c.device = 'GPU'; c.denoiser = 'OPTIX' if k == 'OPTIX' else 'OPENIMAGEDENOISE'; break
except Exception as e: print('CPU', e)
S.render.use_persistent_data = False; S.render.resolution_x = 1080; S.render.resolution_y = 1920; S.render.resolution_percentage = SC; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - High Contrast'; S.view_settings.exposure = .5; S.render.image_settings.file_format = 'JPEG'; S.render.image_settings.quality = 95
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    try: import ctypes; ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)      # keep Windows awake while rendering
    except Exception: pass
    for f in (range(F0, F1, FS) if FS > 0 else [*range(F0, F1, 2), *range(F0+1, F1, 2)]):      # step 0 = even frames first, then odd
        p_ = os.path.join(OUT, '%04d.jpg' % f)
        if os.path.exists(p_): continue
        frame_(f); S.render.filepath = p_; bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
