"""Choreography only (numpy, no Blender). state(t) -> bones, props, camera. Edit the times and keys here."""
import numpy as np, rig
from rig import V, unit, X, Y, Z, rot, H0, HAND, ap, about
FPS = 24; CAM0 = V(-8.5, -42.5, 12.5); TX = 8.6; CS = .86; LC = 16.4; DUR = 27.3
T = dict(stop=6.9, bend=7.0, grab=8.3, mouth=10.0, bite=10.55, tear=10.75, spit=12.55, down=13.9, go=13.5, stop2=19.0, lay=20.3, free=20.55, reach=21.55, take=21.9, face=24.35, toss=25.35, inside=25.95, shut=26.5)
CUT = -LC/2+4.6                                # where the car tears (local y, mouth end is -LC/2)
ez = lambda x: np.clip(x, 0, 1)**3*(np.clip(x, 0, 1)*(np.clip(x, 0, 1)*6-15)+10); ss = lambda a, b, t: ez((t-a)/(b-a))
def key(t, ks):                                 # smooth Hermite through keys, flat where neighbours repeat
    ts = [k[0] for k in ks]; vs = [np.asarray(k[1], float) for k in ks]
    if t <= ts[0]: return vs[0]
    if t >= ts[-1]: return vs[-1]
    i = np.searchsorted(ts, t, 'right')-1; h = ts[i+1]-ts[i]; u = (t-ts[i])/h
    def m(j):
        if j in (0, len(ts)-1): return vs[0]*0
        a, b = (vs[j]-vs[j-1])/(ts[j]-ts[j-1]), (vs[j+1]-vs[j])/(ts[j+1]-ts[j]); return np.where(a*b > 0, 2*a*b/np.where(a+b == 0, 1, a+b), 0)
    return (2*u**3-3*u*u+1)*vs[i]+(u**3-2*u*u+u)*h*m(i)+(3*u*u-2*u**3)*vs[i+1]+(u**3-u*u)*h*m(i+1)
def qf(M):
    w = np.sqrt(max(0, 1+M[0, 0]+M[1, 1]+M[2, 2]))/2; x = np.sqrt(max(0, 1+M[0, 0]-M[1, 1]-M[2, 2]))/2; y = np.sqrt(max(0, 1-M[0, 0]+M[1, 1]-M[2, 2]))/2; z = np.sqrt(max(0, 1-M[0, 0]-M[1, 1]+M[2, 2]))/2
    q = np.array([w, np.copysign(x, M[2, 1]-M[1, 2]), np.copysign(y, M[0, 2]-M[2, 0]), np.copysign(z, M[1, 0]-M[0, 1])]); return q/np.linalg.norm(q)
def fq(q): w, x, y, z = q/np.linalg.norm(q); return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def slerpM(A, B, u): a, b = qf(A), qf(B); b = b if a@b > 0 else -b; return fq(a*(1-u)+b*u)
def okey(t, ks):
    ts = [k[0] for k in ks]
    if t <= ts[0]: return ks[0][1]
    if t >= ts[-1]: return ks[-1][1]
    i = np.searchsorted(ts, t, 'right')-1; return slerpM(ks[i][1], ks[i+1][1], ez((t-ts[i])/(ts[i+1]-ts[i])))
def fr(a, n): a = unit(a); n = unit(np.asarray(n, float)-a*np.dot(a, n)); return np.stack([a, n, np.cross(a, n)], 1)
# ---------- footsteps: (side, start, end, y from, y to)
STEPS = []; fy = dict(L=43.6, R=38.1); tt = -.35
def add(sd, y1, dur, x=None):
    global tt; STEPS.append((sd, tt, tt+dur*.62, fy[sd], y1)); fy[sd] = y1; tt += dur
sd = 'L'; 
for i in range(6): add(sd, min(fy.values())+(-0 if 0 else 0) if False else (fy['R' if sd == 'L' else 'L']-5.5), 1.12); sd = 'R' if sd == 'L' else 'L'
add(sd, fy['R' if sd == 'L' else 'L']+1.8, 1.1); tt = T['go']; sd = 'R' if sd == 'L' else 'L'
for i in range(5): add(sd, fy['R' if sd == 'L' else 'L']-5.3, 1.02); sd = 'R' if sd == 'L' else 'L'
add(sd, fy['R' if sd == 'L' else 'L']+3.2, 1.0); 
FX = dict(L=.6, R=-1.0)
rx = lambda y: -13.*np.clip((np.asarray(y, float)-5)/39, 0, 1.2)      # he comes in diagonally, so the furrow lies open beside him
HEAD = np.degrees(np.arctan2(13, 39))
def foot(s, t):
    y = [q for q in STEPS if q[0] == s][0][3]; lift = 0.; pit = 0.; 
    for q in STEPS:
        if q[0] != s or t < q[1]: continue
        u = min(1, (t-q[1])/(q[2]-q[1])); y = q[3]+(q[4]-q[3])*ez(u); lift = 2.0*np.sin(np.pi*u)**.8*(u < 1) if abs(q[4]-q[3]) > 6 else 1.1*np.sin(np.pi*u)*(u < 1); pit = (28*np.sin(np.pi*min(1, u*1.35))*(1-u) - 7*np.sin(np.pi*u)*u)*(u < 1)
    return y, lift, pit
def rooty(t): return np.mean([foot(s, t+q)[0] for s in 'LR' for q in np.linspace(-.42, .3, 9)])
def land(): return [(q[2], q[0], q[4]) for q in STEPS]
def walking(t): return ss(-1, 0, t)*(1-ss(T['stop']-1.1, T['stop'], t))+ss(T['go']-.1, T['go']+.7, t)*(1-ss(T['stop2']-.6, T['stop2']+.3, t))
CAR0 = np.eye(4); CAR0[:3, 3] = (TX, rooty(8.)-6.2+.4, .25); S_ = np.diag([CS, CS, CS, 1.]); LOCC = V(0, 0, 2.4)
GRIP = .9                                       # palm centre along the car (local y)
CARGRAB = CAR0@S_; GP = ap(CARGRAB, V(.0, GRIP, 4.05))
def handM(s, K, F): a0, n0, _, ln = HAND[s]; W0 = H0['wrist.'+s]; R = F@fr(a0, n0).T; M = np.eye(4); M[:3, :3] = R; M[:3, 3] = K-R@(W0+a0*ln); return M
def unhand(s, M): a0, n0, _, ln = HAND[s]; return ap(M, H0['wrist.'+s]+a0*ln), M[:3, :3]@fr(a0, n0)
HG = handM('L', GP, fr((1, 0, -.12), (0, 0, -1)))
CLUBAX = lambda t: 0
def torso(t):
    w = walking(t); ph = 0
    for q in STEPS:
        if q[1] <= t: ph = np.sin(np.pi*min(1, (t-q[1])/(q[2]-q[1]+.25)))*(1 if q[0] == 'R' else -1)
    ph = np.mean([_ph(t+q) for q in np.linspace(-.2, .2, 7)]); return w, ph
def _ph(t):
    p = 0
    for q in STEPS:
        if q[1] <= t: p = np.sin(np.pi*min(1, (t-q[1])/(q[2]-q[1]+.25)))*(1 if q[0] == 'R' else -1)
    return p
def look(D, p, roll=0, down=0, w=1, base=None):
    P = D['neck03']; c = ap(P, H0['head'])+V(0, -2, .6); q = p-c; yaw = np.degrees(np.arctan2(q[0], -q[1])); pit = np.degrees(np.arctan2(-q[2], np.hypot(q[0], q[1]))); return np.array([np.clip(yaw, -42, 48), np.clip(pit+down, -35, 78), roll])
def camera(t, D=None):
    sh = V(np.sin(t*1.7)+.5*np.sin(t*3.9+1), np.sin(t*1.1+2)+.4*np.sin(t*5.1), np.sin(t*2.1+1)+.5*np.sin(t*4.3))*V(.10, .08, .07)
    for q in land(): 
        if t > q[0]: k = 5.0/max(8, abs(q[2]-CAM0[1])); sh = sh+V(.25, 0, 1)*k*np.exp(-(t-q[0])*7)*np.sin((t-q[0])*42)*.55
    return CAM0+sh
def state(t):
    w, ph = torso(t); ry = rooty(t); feet = {}; T_ = T
    bend = key(t, [(T_['bend'], 0), (T_['grab'], 1), (T_['grab']+.25, 1), (T_['mouth']-.2, 0), (T_['stop2']-.2, 0), (T_['lay'], 1.12), (T_['take']+.2, 1.15), (T_['face']-.15, .2), (27.3, .2)])
    zr = -1.75+.42*np.abs(ph)*w-4.6*bend; 
    hdg = HEAD*float(1-ss(T_['stop']-1.6, T_['stop']+.1, t)); HZ = rot(Z, hdg)
    for s in 'LR':
        y, l, p = foot(s, t); back = max(0, y-ry-2.2); feet[s] = ((FX[s]+float(rx(y)), y, l+back*.30*w), hdg+(12 if s == 'L' else -12), p+back*5*w)
    root = V(-1.0+.75*ph*w+float(rx(ry)), ry, zr); lean = 13+4*w+24*bend; rl = 3.5*ph*w
    tw = key(t, [(T_['bend']-.3, 0), (T_['grab'], 24), (T_['mouth'], -6), (T_['down'], 0), (T_['stop2'], 0), (T_['lay'], -10), (T_['reach'], 30), (T_['take']+.3, 34), (T_['face'], 4), (27.3, 0)])
    breathe = 1.1*np.sin(t*1.9)
    R = {'root': HZ@rot(X, lean*.25)@rot(Y, rl), 'spine05': rot(X, lean*.25)@rot(Z, tw*.4+4*ph*w), 'spine03': rot(X, lean*.3+breathe)@rot(Z, tw*.3)@rot(Y, -rl*.8), 'spine01': rot(X, lean*.35)@rot(Z, tw*.3-7*ph*w), 'neck01': rot(X, 4), 'clavicle.L': rot(Y, key(t, [(T_['grab'], 0), (T_['mouth'], -14), (T_['down'], 0)])), 'clavicle.R': rot(Y, 4+0*t)}
    D = rig.pose(root, R, feet=feet); r3 = root
    # head: hanging while he walks, then train, car, us
    LK = look(D, ap(CARGRAB, V(0, -1, 2.4))); LC_ = look(D, CAM0, 0, 4); hang = np.array([6*np.sin(t*2.8)*w*.5, 60+3*abs(ph), 5*ph])+np.array([hdg, 0, 0])
    hang2 = np.array([0, 56+3*abs(ph), 5*ph]); eat = np.array([-6, 22, -6]); e2 = np.array([6, 27, 7]); wr = LC_+np.array([0, 0, 9*np.sin(t*1.3)])
    hd = key(t, [(5.4, hang), (6.9, LK), (T_['grab'], LK), (T_['mouth']-.35, np.array([12, 24, -8])), (T_['bite'], eat+np.array([0, 6, -6])), (T_['tear']+.25, eat+np.array([-20, -12, 6])), (11.3, e2), (11.75, eat), (12.15, e2), (T_['spit']-.18, np.array([-8, -4, 0])), (T_['spit']+.12, np.array([-6, 36, 0])), (T_['spit']+.7, LC_), (T_['go']+.8, LC_), (T_['go']+2.4, hang2), (T_['stop2']-.9, hang2), (T_['stop2']+.3, LC_), (T_['lay'], np.array([-14, 60, 0])), (T_['reach'], LC_), (27.3, LC_)])
    if t > T_['take']: hd = key(t, [(T_['take'], LC_), (T_['take']+.9, np.array([-8, 40, 4])), (T_['face'], np.array([-3, 22, 5])), (T_['toss']-.2, np.array([0, 12, -3])), (T_['inside'], np.array([0, -4, 0])), (T_['shut'], np.array([0, 8, 0])), (27.3, np.array([0, 2, 0]))])
    Rw = rot(Z, hd[0])@rot(X, hd[1])@rot(Y, hd[2]); P = D['neck01'][:3, :3]; A = slerpM(P, Rw, .28); B_ = slerpM(P, Rw, .58); R['neck02'] = P.T@A; R['neck03'] = A.T@B_; R['head'] = B_.T@Rw
    chew = sum(np.exp(-((t-c)/.13)**2) for c in (11.15, 11.6, 12.05))
    jaw = key(t, [(0, 7), (T_['grab'], 7), (T_['mouth']-.5, 12), (T_['mouth'], 44), (T_['bite']-.12, 46), (T_['bite'], 15), (T_['tear']+.1, 9), (11.0, 13), (T_['spit']-.25, 9), (T_['spit'], 42), (T_['spit']+.3, 34), (T_['spit']+1, 13), (T_['reach'], 10), (T_['face'], 18), (T_['toss'], 56), (T_['inside']+.1, 58), (T_['shut'], 27), (27.3, 24)])+7*chew
    R['jaw'] = rot(X, float(jaw)); D = rig.pose(root, R, feet=feet)
    mouth = (ap(D['head'], H0['oris05'])+ap(D['jaw'], H0['oris01']))/2; fdir = D['head'][:3, :3]@V(0, -1, -.05); upd = D['head'][:3, :3]@Z
    # left hand: hang -> car -> mouth -> hang with the rest of the car
    sw = np.sin(np.pi*0)+ph*w; hl = lambda dy=0, x=11.6: root+HZ@V(x, 1.0-3.2*sw+dy, 11.0)
    pull = key(t, [(T_['mouth']-.6, 6.), (T_['mouth'], 1.2), (T_['bite']-.1, 0), (T_['bite'], 0), (T_['tear'], .5), (T_['tear']+.4, 4.6), (12.0, 5.2)])
    cx = unit(V(.76, -.55, -.10+.04*np.sin(t*3))); zc = unit(np.cross(cx, V(.0, 0, 0)+np.cross(Z, cx))); zc = unit(np.cross(np.cross(cx, Z), cx)); zc = rot(cx, 26)@zc
    CR = np.stack([np.cross(cx, zc), cx, zc], 1)*CS; CM = np.eye(4); CM[:3, :3] = CR; CM[:3, 3] = mouth+V(.1, 0, -.1)+cx*pull-CR@V(0, -LC/2+4.3, 2.35)
    KM, FM = unhand('L', CM@np.linalg.inv(CARGRAB)@HG); KG, FG = unhand('L', HG); Fh = HZ@fr((.05, -.10, -1), (-1, 0, 0)); Fc = fr((.18, -.05, -1), (-1, .10, -.1)); kh = hl(); kc = hl(0, 13.2)+V(0, 0, 1.0)
    KL = key(t, [(T_['bend'], kh), (T_['grab']-.45, KG+V(.3, 0, 3.2)), (T_['grab'], KG), (T_['grab']+.12, KG), (9.1, root+V(10.5, -9.5, 17)), (T_['mouth'], KM), (12.0, KM), (T_['down']-.45, root+V(13.2, -6, 16)), (T_['down']+.2, kc), (27.3, kc)])
    if T_['mouth'] <= t <= 12.0: KL = KM
    FL = okey(t, [(T_['bend']+.1, Fh), (T_['grab']-.35, FG), (T_['grab']+.15, FG), (T_['mouth']-.2, FM), (12.0, FM), (T_['down']+.1, Fc), (27.3, Fc)])
    if T_['mouth']-.2 <= t <= 12.0: FL = FM
    cl = key(t, [(T_['bend'], (22, 26, 18)), (T_['grab']-.4, (4, 8, 8)), (T_['grab'], (38, 62, 38)), (27.3, (40, 64, 40))]); thL = key(t, [(T_['bend'], (10, 10, 12, 12)), (T_['grab']-.3, (25, -8, 5, 5)), (T_['grab'], (30, 30, 34, 28))])
    # right hand: drags the trunk, lays it down, takes the camera
    kr = root+HZ@V(-10.0, 1.8+2.2*sw, 9.6+.5*abs(ph)); clu = unit(V(.02, .80, -.60)); Fr = HZ@fr((.05, -.60, -.80), (.93, .32, .1)); lay = V(-11.6, rooty(T_['lay'])-9.5, 1.95); Fl = fr((.25, -.75, -.6), (1, .1, -.15)); 
    Fside = fr((.10, -1, .28), (1, .12, .10)); cam = camera(t); K = key(t, [(T_['stop2']-.2, kr), (T_['lay'], lay), (T_['free'], lay), (T_['free']+.45, lay+V(1.0, -3, 5.5)), (T_['reach'], CAM0+V(-.3, 5.2, 2.0)), (T_['take']-.16, CAM0+V(-2.9, 2.6, .3)), (T_['take'], CAM0-Fside[:, 1]*2.15+V(0, .7, -.75))])
    fh = unit(fdir*V(1, 1, 0)); Ft = fr((.50, -.62, .52), (.80, .62, .05)); Ftoss = fr(Z*.75+fh*.6, -fh); Frch = fr((.12, -.62, .72), (.05, -.80, -.62)); FRt = okey(t, [(T_['stop2']-.2, Fr), (T_['lay'], Fl), (T_['free'], Fl), (T_['reach']-.1, Frch), (T_['take']-.02, Fside), (T_['take']+.35, Fside), (T_['face']-.3, Ft), (T_['toss']-.35, Ft), (T_['toss']+.1, Ftoss)])
    cr = key(t, [(T_['lay'], (50, 66, 48)), (T_['free'], (50, 66, 48)), (T_['free']+.4, (4, 10, 10)), (T_['reach'], (2, 14, 16)), (T_['take']-.1, (6, 22, 22)), (T_['take']+.1, (44, 58, 40)), (T_['toss']-.25, (42, 56, 38)), (T_['toss']+.1, (-6, 4, 4))]); thR = key(t, [(T_['free'], (40, 30, 34, 30)), (T_['free']+.4, (15, -10, 0, 0)), (T_['reach'], (20, -12, 5, 5)), (T_['take']+.1, (18, -22, 6, 4)), (T_['toss']-.25, (18, -22, 6, 4)), (T_['toss']+.1, (10, -8, 0, 0))])
    hp_ = lambda y, z: ap(D['head'], V(0, H0['oris05'][1]+y, (H0['oris05'][2]+H0['oris01'][2])/2+z))
    tgtp = ap(D['head'], H0['head']+V(0, -2.2, .2)); fwd = None
    if t > T_['take']:                              # the camera now belongs to his hand, then to his mouth
        near = mouth+fdir*6.6-upd*.35+X*-.5; lip = mouth+fdir*3.4-upd*.1; ins = hp_(1.5, -.05); in2 = hp_(3.0, .15); in3 = hp_(5.0, -.1)
        jolt = V(.35, .2, -.25)*np.exp(-(t-T_['take'])*6)*np.sin((t-T_['take'])*26)
        cam = key(t, [(T_['take'], camera(T_['take'])), (T_['take']+.28, CAM0+V(-.1, .5, .1)), (T_['take']+1.15, CAM0*V(.55, 0, 0)+V(-2.2, mouth[1]*.55+CAM0[1]*.45, CAM0[2]*.42+mouth[2]*.58)), (T_['face']-.1, near), (T_['toss']-.3, near-fdir*.6-Z*.2), (T_['toss'], lip+fdir*2.2-Z*.2), (T_['inside'], ins), (T_['shut'], in2), (27.3, in3)])+jolt
        K = cam-FRt[:, 1]*(2.15+.35*ss(T_['take']+.6, T_['face']-.3, t))-Z*(.75-1.9*ss(T_['take']+.6, T_['face']-.3, t))+V(0, .7, 0)*(1-ss(T_['take'], T_['take']+1, t))+(cam-mouth)*0; off = ss(T_['toss'], T_['toss']+.45, t); K = K*(1-off)+(mouth+fdir*5.6-Z*1.6)*off
    state.cam = cam
    D = rig.pose(root, R, dict(L=(KL, FL[:, 0], FL[:, 1], (1, .55, -.25)), R=(K, FRt[:, 0], FRt[:, 1], key(t, [(T_['free'], (-1, .5, -.2)), (T_['reach'], (-1, .3, -.7)), (T_['take']+.6, (-.7, .1, -1)), (27.3, (-.7, .1, -1))]))), feet, dict(L=cl, R=cr), dict(L=thL, R=thR), dict(R=38) if t > T_['free']+.1 else {})
    # props
    car = CARGRAB if t < T_['grab'] else D['wrist.L']@np.linalg.inv(HG)@CARGRAB
    tr = min(t, T_['free']); 
    if t <= T_['free']:
        c, F = unhand('R', D['wrist.R']); p = c+F[:, 1]*1.15; L_ = 13.2; dz = np.clip((p[2]-1.75)/L_, -.02, .9); hx = key(t, [(0, -.40), (T_['stop'], -.42), (T_['go'], -.40), (T_['stop2'], -.34), (T_['free'], -.12)]); ax = np.array([hx*np.sqrt(1-dz*dz), np.sqrt((1-dz*dz)*(1-hx*hx)), -dz]); ax = HZ@ax; zc_ = ax; xx = unit(np.cross(Y, zc_)+V(1e-3, 0, 0)); club = np.eye(4); club[:3, :3] = np.stack([xx, np.cross(zc_, xx), zc_], 1); club[:3, 3] = p; state.club = club
    elif state.club is None: state(T_['free']); 
    club = state.club
    # aim
    headp = ap(D['head'], H0['head']+V(0, -2.5, 1.0)); 
    aim = key(t, [(0, V(-9, 20, 9.5)), (3.5, V(-6.5, 8, 10)), (6.6, V(-1.5, 0, 10.5)), (T_['grab'], V(1.0, 0, 9.5)), (T_['mouth'], V(-.8, -4, 17.8)), (12.4, V(-.8, -4, 17.8)), (T_['spit']+.35, V(1, -8, 13.5)), (14.4, V(-4.5, -4, 9.5)), (16.8, V(-4.5, -8, 14.5)), (T_['stop2'], headp*.6+V(0, 0, 6)), (T_['lay'], headp*.62+V(-6, ry-6, 3)*.38), (T_['reach'], headp-Z*.6), (T_['take'], headp-Z*.6), (T_['take']+.25, headp-Z*.6), (T_['take']+.95, V(13, ry+4, 1)), (T_['take']+1.3, V(11, ry+3, 7)), (T_['face']-.2, headp-Z*.8), (T_['toss']-.1, mouth+Z*.8), (T_['inside']-.15, hp_(6.5, -.9)), (T_['shut'], hp_(8, -1.4)), (27.3, hp_(9.5, -4))])
    lens = key(t, [(0, 25.5), (T_['grab'], 26.5), (T_['mouth'], 28), (12.4, 28), (13.6, 25), (T_['stop2'], 22), (T_['reach'], 23), (T_['take']+.4, 21), (T_['take']+1.1, 18), (T_['face'], 19), (T_['toss'], 19), (T_['inside'], 17), (27.3, 17)])
    roll = 1.4+1.2*np.sin(t*.9)+(0 if t < T_['take'] else float(key(t, [(T_['take'], 0), (T_['take']+.3, 9), (T_['take']+1.0, -13), (T_['face'], 4), (T_['toss'], 0), (T_['inside'], -10), (27.3, 16)])))
    if t < T_['take']: aim = aim+V(np.sin(t*2.3), 0, np.sin(t*1.9+1))*.18
    return dict(D=D, car=car, club=club, cam=cam, aim=aim, lens=float(lens), roll=roll, mouth=mouth, fdir=fdir, up=upd, jaw=float(jaw), root=root, broken=t >= T_['bite']+.06, w=w)
state.cam = None; state.club = None
