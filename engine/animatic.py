"""Flat-shaded preview of the choreography: python animatic.py out.mp4 [fps] [t0] [t1]"""
import numpy as np, cv2, sys, subprocess, act, rig
from rig import V, unit
out = sys.argv[1]; fps = int(sys.argv[2]) if len(sys.argv) > 2 and out.endswith('mp4') else 12; t0 = float(sys.argv[3]) if len(sys.argv) > 3 else 0; t1 = float(sys.argv[4]) if len(sys.argv) > 4 else act.DUR
W, Hh = 360, 640; low = rig.d['low_q']
def boxq(lo, hi): 
    v = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float); return v, np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
def slab(lo, hi, n, ax=1):
    V_, Q = [], []; e = np.linspace(lo[ax], hi[ax], n+1)
    for i in range(n): l, h = list(lo), list(hi); l[ax], h[ax] = e[i], e[i+1]; v, q = boxq(l, h); Q.append(q+len(V_)*8); V_.append(v)
    return np.concatenate(V_), np.concatenate(Q)
def cyl(r0, r1, z0, z1, n=10, m=6):
    v = [[r*np.cos(a), r*np.sin(a), z] for z, r in zip(np.linspace(z0, z1, m), np.linspace(r0, r1, m)) for a in np.linspace(0, 2*np.pi, n, False)]; return np.array(v), np.array([(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(m-1) for i in range(n)])
CAR = slab((-1.5, -act.LC/2, .3), (1.5, act.LC/2, 3.95), 10); REM = slab((-1.5, act.CUT, .3), (1.5, act.LC/2, 3.95), 7); CLUB = cyl(.85, 1.9, -5, 14.5)
g = [(x, y) for y in np.arange(-46, 60, 4.) for x in np.arange(-30, 30, 4.)]; GV = np.array([p for x, y in g for p in ((x, y, 0), (x+4, y, 0), (x+4, y+4, 0), (x, y+4, 0))], float); GQ = np.arange(len(GV)).reshape(-1, 4)
ap = lambda M, v: v@M[:3, :3].T+M[:3, 3]
def draw(t):
    s = act.state(t); items = [(rig.skin('low', s['D']), low, (150, 175, 205)), (ap(s['car'], (REM if s['broken'] else CAR)[0]), CAR[1] if not s['broken'] else REM[1], (70, 140, 60)), (ap(s['club'], CLUB[0]), CLUB[1], (50, 75, 110)), (GV, GQ, (200, 190, 185))]
    for y in (act.CAR0[1, 3]+15.5, act.CAR0[1, 3]+31): M = np.eye(4); M[:3, 3] = (act.TX, y, .25); items.append((ap(M, CAR[0]), CAR[1], (60, 110, 50)))
    f = unit(s['aim']-s['cam']); r = unit(np.cross(f, V(0, 0, 1))); u = np.cross(r, f); a = np.radians(s['roll']); r, u = r*np.cos(a)+u*np.sin(a), u*np.cos(a)-r*np.sin(a); k = s['lens']/36*Hh; P, C, Z_ = [], [], []
    for v, q, c in items:
        d = v-s['cam']; x, y, z = d@r, d@u, d@f; pq = np.stack([W/2+k*x/np.maximum(z, .05), Hh/2-k*y/np.maximum(z, .05)], 1); n = np.cross(v[q[:, 2]]-v[q[:, 0]], v[q[:, 3]]-v[q[:, 1]]); n /= np.linalg.norm(n, axis=1)[:, None]+1e-9; m = (z[q].min(1) > .1); zz = z[q].mean(1); sh = (.35+.4*np.abs(n@unit(V(-.4, -.7, .5)))+.25*np.abs(n[:, 2]))*np.exp(-zz/90)
        P.append(pq[q][m]); Z_.append(zz[m]); C.append((np.array(c)*sh[:, None])[m])
    P, C, Z_ = map(np.concatenate, (P, C, Z_)); im = np.full((Hh, W, 3), (70, 52, 40), np.uint8); P = np.clip(P*16, -2e5, 2e5).astype(np.int32)
    for i in np.argsort(-Z_): cv2.fillConvexPoly(im, P[i], C[i].tolist(), cv2.LINE_8, 4)
    cv2.putText(im, '%.1f' % t, (6, 20), 0, .5, (255, 255, 255), 1); return im
if __name__ == '__main__':
    if out.endswith('.jpg'):
        ts = [float(x) for x in sys.argv[2].split(',')]; n = 8; ims = [draw(t) for t in ts]; ims += [ims[0]*0]*(-len(ims) % n); cv2.imwrite(out, cv2.vconcat([cv2.hconcat([cv2.resize(i, (240, 427), interpolation=cv2.INTER_AREA) for i in ims[j:j+n]]) for j in range(0, len(ims), n)])); sys.exit()
    p = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s {W}x{Hh} -r {fps} -i - -c:v libx264 -crf 20 -pix_fmt yuv420p {out}', shell=True, stdin=subprocess.PIPE)
    for t in np.arange(t0, t1, 1/fps): p.stdin.write(draw(t).tobytes())
    p.stdin.close(); p.wait()
