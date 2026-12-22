"""Physics layer, numpy only: furrow + footprints in the snow, flying clods, debris, sparks, all ballistic with bounce."""
import numpy as np, act, rig
from rig import V, unit, H0, X, Y, Z
from act import T, CUT, LC, CS, ap
G = 9.81
def h3(i, j, s=0):
    h = (i.astype(np.int64)*374761393+j.astype(np.int64)*668265263+s*974711) & 0xffffffff; h = ((h ^ (h >> 13))*1274126177) & 0xffffffff; return ((h ^ (h >> 16)) & 0xffff)/65535.
def vn(x, y, s=0):
    i, j = np.floor(x), np.floor(y); f, g = x-i, y-j; f = f*f*(3-2*f); g = g*g*(3-2*g); a = h3(i, j, s)*(1-f)+h3(i+1, j, s)*f; b = h3(i, j+1, s)*(1-f)+h3(i+1, j+1, s)*f; return a*(1-g)+b*g
def fbm(x, y, o=4, s=0): return sum((vn(x*2**k, y*2**k, s+k)-.5)*.5**k for k in range(o))
def base(x, y):
    z = .34*(vn(x*.16, y*.16, 1)*2-1)+.24*fbm(x*.7, y*.7, 4, 5); track = act.ss(-1.5, 1, x)*(1-act.ss(11, 14, x)); road = act.ss(-41.5, -40, y)*(1-act.ss(-36, -34.5, y)); z = z*(1-.7*np.maximum(track, road)); return z+np.minimum(3, np.maximum(0, np.abs(x)-20)*.07)
class Snow:
    LO, HI, STEP = (-36., -45.), (17.5, 52.), .15
    def __init__(s, step=None):
        st = step or s.STEP; s.nx, s.ny = int((s.HI[0]-s.LO[0])/st)+1, int((s.HI[1]-s.LO[1])/st)+1; x, y = np.meshgrid(np.linspace(s.LO[0], s.HI[0], s.nx), np.linspace(s.LO[1], s.HI[1], s.ny)); s.x, s.y = x.ravel(), y.ravel(); s.z0 = base(s.x, s.y)
        ts = np.arange(-.6, T['free']+.05, 1/16); tip = []
        for t in ts: q = act.state(t); tip.append(ap(q['club'], V(0, 0, 13.2)))
        s.tt, s.tip = ts, np.array(tip); d = np.full(len(s.x), 1e9); tm = np.zeros(len(s.x)); sd = np.zeros(len(s.x))
        for k in range(len(ts)-1):
            a, b = s.tip[k, :2], s.tip[k+1, :2]; u = b-a; l = u@u+1e-9; px, py = s.x-a[0], s.y-a[1]; q = np.clip((px*u[0]+py*u[1])/l, 0, 1); dx, dy = px-u[0]*q, py-u[1]*q; dd = np.hypot(dx, dy); m = dd < d-1e-4; d[m] = dd[m]; tm[m] = ts[k]+(ts[k+1]-ts[k])*q[m]; sd[m] = np.sign(u[0]*py-u[1]*px)[m]
        wob = .35*fbm(s.x*.6, s.y*.6, 3, 9); w = 2.35+wob; r = d/w; n = fbm(s.x*1.6, s.y*1.6, 4, 21); st_ = vn(sd*d*4.5+30, s.y*.12, 33)-.5
        groove = -(1.15*np.sqrt(np.clip(1-r*r, 0, 1))+.0)*(1+.35*n)+.20*st_*(r < .95)-.10*(r < 1); berm = 1.35*np.exp(-((r-1.36)/.27)**2)*(.75+1.5*n+.35*(sd > 0)); s.fur = np.where(r < 1, groove, 0)+berm*(r > .9); s.ftime = tm+(r > 1)*.10; s.near = d < 5.5
        s.feet = []
        for t0, side, y1 in [(-9, 'L', 43.6), (-9, 'R', 38.1)]+act.land():
            cx = H0['foot.'+side][0]+act.FX[side]+float(act.rx(y1)); cy = H0['foot.'+side][1]+y1-1.6; px, py = s.x-cx, s.y-cy; e = np.sqrt((px/1.9)**2+(py/3.9)**2); m = np.nonzero(e < 2)[0]; e = e[m]; nn = fbm(s.x[m]*1.5, s.y[m]*1.5, 3, 7); s.feet.append((t0, m, np.where(e < 1, -.52*(1-e**6)*(1+.4*nn), 0)+.34*np.exp(-((e-1.22)/.16)**2)*(.8+1.4*nn)))
        s.hole = [(cx, cy) for cx, cy in ()]
    def z(s, t):
        z = s.fur*act.ss(-.04, .16, t-s.ftime)*s.near
        for t0, m, d in s.feet:
            if t > t0-.03: z[m] = np.minimum(z[m], 0)*.4+z[m]*.6*(z[m] > 0)+d*act.ss(t0-.03, t0+.08, t)
        c = T['spit']+2.05
        if t > c: r = np.hypot(s.x-1.2, s.y+17); z = z+act.ss(c, c+.1, t)*(-.5*(r < 2.2)*(1-(r/2.2)**4)+.45*np.exp(-((r-2.7)/.4)**2)*(.6+fbm(s.x*2, s.y*2, 2, 3)))
        return s.z0+z, z
class Bits:                                   # n rigid pieces: analytic flight, two damped bounces, then rest
    def __init__(s, t0, p, v, size, seed, spin=6., floor=.1, e=.32, drag=0.):
        R = np.random.default_rng(seed); n = len(p); s.t0, s.p, s.v, s.size, s.floor, s.e, s.drag = np.broadcast_to(t0, n).copy(), p, v, size, floor, e, drag; a = R.normal(size=(n, 3)); s.ax = a/np.linalg.norm(a, axis=1)[:, None]; s.w = R.uniform(-spin, spin, n); s.a0 = R.uniform(0, 6.28, n)
    def at(s, t):
        dt = np.maximum(t-s.t0, 0); alive = t >= s.t0; p, v = s.p.copy(), s.v.copy(); rem = dt.copy(); spun = np.zeros(len(dt))
        if s.drag: k = s.drag; f = (1-np.exp(-k*dt))/k; vt = -G/k; q = p+v*f[:, None]; q[:, 2] = p[:, 2]+(v[:, 2]-vt)*f+vt*dt; q[:, 2] = np.maximum(q[:, 2], s.floor); return q, s.a0+s.w*np.minimum(dt, 1), alive
        for b in range(3):
            h = np.maximum(p[:, 2]-s.floor, 0); tf = (v[:, 2]+np.sqrt(np.maximum(v[:, 2]**2+2*G*h, 0)))/G; u = np.minimum(rem, tf); p = p+v*u[:, None]; p[:, 2] -= .5*G*u*u; spun += u*.6**b; v = v.copy(); v[:, 2] -= G*u; hit = rem > tf; rem = np.where(hit, rem-tf, 0); v = np.where(hit[:, None], v*np.array([.55, .55, -s.e]), v); p[:, 2] = np.maximum(p[:, 2], s.floor)
            if not hit.any(): break
        return p, s.a0+s.w*spun, alive
def rotm(ax, a):
    c, s = np.cos(a), np.sin(a); x, y, z = ax.T; C = 1-c; return np.stack([np.stack([c+x*x*C, x*y*C-z*s, x*z*C+y*s], 1), np.stack([y*x*C+z*s, c+y*y*C, y*z*C-x*s], 1), np.stack([z*x*C-y*s, z*y*C+x*s, c+z*z*C], 1)], 1)
def clods(snow):
    R = np.random.default_rng(4); t0, p, v, sz = [], [], [], []
    vel = np.gradient(snow.tip, snow.tt, axis=0)
    for k in range(len(snow.tt)):
        sp = np.linalg.norm(vel[k]); n = int(min(26, sp*4.2)); 
        if sp < .4: continue
        for _ in range(n): sd = R.choice((-1, 1)); q = snow.tip[k]+V(sd*R.uniform(.5, 1.8), R.uniform(-1.8, .4), 0); q[2] = R.uniform(.1, .7); t0.append(snow.tt[k]+R.uniform(0, .06)); p.append(q); v.append(V(sd*R.uniform(.4, 3), vel[k][1]*R.uniform(.1, .7), R.uniform(.8, 4.2))); sz.append(np.exp(R.normal(-2.45, .55)))
    for tl, side, y1 in act.land():
        for _ in range(150): a = R.uniform(0, 6.28); d = V(np.cos(a), np.sin(a), 0); t0.append(tl); p.append(V(H0['foot.'+side][0]+act.FX[side]+float(act.rx(y1)), y1-1.7, .1)+d*V(1.9, 3.8, 0)); v.append(d*R.uniform(1, 6)+V(0, 0, R.uniform(1, 5))); sz.append(np.exp(R.normal(-2.7, .5)))
    for _ in range(420): a = R.uniform(0, 6.28); d = V(np.cos(a), np.sin(a), 0); t0.append(T['spit']+2.05); p.append(V(1.2, -17, .1)+d*2); v.append(d*R.uniform(1, 7)+V(0, -1, R.uniform(1, 7))); sz.append(np.exp(R.normal(-2.5, .55)))
    return Bits(np.array(t0), np.array(p), np.array(v), np.minimum(np.array(sz), .42), 1, 8, .10, .1)
def powder(snow):
    R = np.random.default_rng(8); t0, p, v = [], [], []
    vel = np.gradient(snow.tip, snow.tt, axis=0)
    for k in range(len(snow.tt)):
        for _ in range(int(min(60, np.linalg.norm(vel[k])*11))): t0.append(snow.tt[k]); p.append(snow.tip[k]+V(R.normal(0, 1.3), R.normal(0, 1.2), .3)); v.append(V(R.normal(0, 2.4), R.normal(-1, 2), abs(R.normal(0, 4))))
    for tl, side, y1 in act.land():
        for _ in range(700): a = R.uniform(0, 6.28); d = V(np.cos(a), np.sin(a), 0); t0.append(tl); p.append(V(H0['foot.'+side][0]+act.FX[side]+float(act.rx(y1)), y1-1.7, .2)+d*V(1.8, 3.6, 0)); v.append(d*abs(R.normal(0, 8))+V(0, 0, abs(R.normal(0, 5))))
    return Bits(np.array(t0), np.array(p), np.array(v), np.random.default_rng(1).uniform(.012, .04, len(p)), 2, 1, .03, 0, 2.2)
def debris():
    """panels, glass, seats and dust thrown out by the bite, the tear, the chewing and the spit"""
    R = np.random.default_rng(12); out = {k: ([], [], [], []) for k in ('metal', 'glass', 'paint', 'spark', 'dust')}
    def emit(kind, n, t, src, dirv, spd, spread, size):
        A = out[kind]; tt = t[0]+(t[1]-t[0])*R.random(n)**1.5
        for q in tt: st = act.state(q); o = src(st); d = unit(dirv(st)+R.normal(0, spread, 3)); A[0].append(q); A[1].append(o+R.normal(0, .45, 3)); A[2].append(d*spd*R.uniform(.3, 1.3)); A[3].append(size(R))
    m = lambda s: s['mouth']+s['fdir']*.9; tear = lambda s: ap(s['car'], V(R.uniform(-1.3, 1.3), CUT+.1, R.uniform(.7, 3.8))); fd = lambda s: s['fdir']+V(0, 0, .1); dn = lambda s: s['fdir']*.4-Z*.3
    box = lambda R: np.array([R.uniform(.05, .55), R.uniform(.05, .7), R.uniform(.015, .10)]); gl = lambda R: np.array([R.uniform(.03, .16), R.uniform(.03, .16), .012]); du = lambda R: np.full(3, R.uniform(.012, .045)); sp = lambda R: np.array([.011, .011, R.uniform(.12, .35)])
    for t, k in (((T['bite'], T['bite']+.15), 1), ((T['tear'], T['tear']+.35), 1.6)):
        for src in (m, tear): emit('metal', int(34*k), t, src, dn, 5, .8, box); emit('paint', int(26*k), t, src, dn, 5, .8, box); emit('glass', int(260*k), t, src, dn, 5, .9, gl); emit('spark', int(150*k), t, src, dn, 10, .9, sp); emit('dust', int(700*k), t, src, dn, 5, 1.0, du)
    for c in (11.15, 11.6, 12.05): emit('metal', 9, (c, c+.12), m, dn, 2.5, .6, box); emit('glass', 70, (c, c+.15), m, dn, 2.5, .6, gl); emit('dust', 160, (c, c+.2), m, dn, 2.5, .7, du)
    s_ = (T['spit'], T['spit']+.22); emit('metal', 60, s_, m, fd, 10, .28, box); emit('paint', 50, s_, m, fd, 10, .28, box); emit('glass', 420, s_, m, fd, 11, .32, gl); emit('dust', 900, s_, m, fd, 10, .35, du)
    emit('glass', 150, (13.2, 19.8), tear, lambda s: -Z, .8, .4, gl); emit('dust', 420, (13.2, 20.5), tear, lambda s: -Z, .8, .5, du); emit('spark', 120, (12.9, 13.3), tear, lambda s: -Z, 4, .8, sp); emit('spark', 110, (15.6, 15.9), tear, lambda s: -Z, 4, .8, sp); emit('spark', 100, (17.8, 18.1), tear, lambda s: -Z, 4, .8, sp); emit('metal', 9, (13.6, 19), tear, lambda s: -Z, .5, .5, box)
    return {k: Bits(np.array(a[0]), np.array(a[1]), np.array(a[2]), np.array(a[3]), 30+i, 9, .06, .28) for i, (k, a) in enumerate(out.items())}
_SP = {}
def spat(t):                                  # the chewed front end of the car, in its own flight
    if not _SP: s = act.state(T['spit']); p0 = s['mouth']+s['fdir']*1.0; tl = 2.05; _SP['p'] = p0; _SP['v'] = np.array([(1.2-p0[0])/tl, (-17-p0[1])/tl, (1.15-p0[2]+.5*G*tl*tl)/tl])
    u = t-T['spit']
    if u < 0: return None
    p, v, tl = _SP['p'], _SP['v'], 2.05
    if u < tl: q = p+v*u; q[2] -= .5*G*u*u; a = u*130
    else: w = min(u-tl, .55); q = V(1.2, -17, 1.15)+V(0, -2.6, 2.7)*w-Z*.5*G*w*w; q[2] = max(q[2], .95); a = tl*130+w*60
    R = act.rot(V(1, .25, .3), a); M = np.eye(4); M[:3, :3] = R*CS; M[:3, 3] = q; return M
