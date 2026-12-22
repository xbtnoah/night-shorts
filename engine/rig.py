"""Pose the giant: rotations down the MakeHuman bone tree + two-bone IK for arms and legs. Every bone -> 4x4 deform matrix."""
import numpy as np, os
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', os.environ.get('CREATURE', 'giant'))
d = np.load(DATA+'/giant.npz'); N = [str(b) for b in d['names']]; PAR = dict(zip(N, map(str, d['parent']))); H0 = dict(zip(N, d['head'].astype(float))); T0 = dict(zip(N, d['tail'].astype(float))); USED = [str(b) for b in d['bones']]
V = lambda *a: np.array(a, float); unit = lambda a: np.asarray(a, float)/np.linalg.norm(a); X, Y, Z = np.eye(3)
order = []
while len(order) < len(N): order += [b for b in N if b not in order and (PAR[b] == '' or PAR[b] in order)]
def rot(ax, deg):
    a = unit(ax); t = np.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def about(p, R, off=0): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = p-R@p+off; return M
ap = lambda M, p: M[:3, :3]@p+M[:3, 3]
def frame(u, ref): y = unit(u); z = unit(ref-y*np.dot(ref, y)); return np.stack([np.cross(y, z), y, z], 1)
def move(p0, u0, r0, p1, u1, r1): R = frame(u1, r1)@frame(u0, r0).T; M = np.eye(4); M[:3, :3] = R; M[:3, 3] = p1-R@p0; return M
def ik(S, W, l1, l2, pole):
    q = W-S; L = min(np.linalg.norm(q), (l1+l2)*.995); u = unit(q); x = (l1*l1-l2*l2+L*L)/(2*L); h = np.sqrt(max(l1*l1-x*x, 0)); p = unit(pole-u*np.dot(pole, u)); return S+u*x+p*h, S+u*L
def halfrot(R):                    # half of a rotation (keeps the forearm from candy-wrapping)
    t = np.arccos(np.clip((np.trace(R)-1)/2, -1, 1)); return np.eye(3) if t < 1e-4 else rot(V(R[2, 1]-R[1, 2], R[0, 2]-R[2, 0], R[1, 0]-R[0, 1]), np.degrees(t)/2)
HAND = {}
for s, g in (('L', 1), ('R', -1)):
    w, m = H0['wrist.'+s], H0['finger3-1.'+s]; a = unit(m-w); b = H0['finger2-1.'+s]-H0['finger5-1.'+s]; b = unit(b-a*np.dot(a, b)); n = np.cross(a, b); n = n if np.dot(n, V(-g, 0, -1)) > 0 else -n
    HAND[s] = (a, n, b, np.linalg.norm(m-w)*.62)      # finger direction, palm normal, thumb side, wrist->palm centre
def pose(root=(0, 0, 0), R={}, hands={}, feet={}, curl={}, thumb={}, wrist={}):
    """R: bone -> 3x3 world-axis rotation at its joint. hands[s]=(palm centre, finger dir, palm normal, elbow pole). feet[s]=(offset, yaw, pitch)"""
    D = {}
    for b in order:
        P = D[PAR[b]] if PAR[b] else about(V(0, 0, 0), np.eye(3), np.array(root, float))
        if b in D: continue
        s = b[-1]
        if b.startswith('upperarm01') and s in hands:
            K, a, n, pole = [np.array(q, float) for q in hands[s]]; a = unit(a); n = unit(n-a*np.dot(a, n)); a0, n0, _, ln = HAND[s]; S0, E0, W0 = H0['upperarm01.'+s], H0['lowerarm01.'+s], H0['wrist.'+s]; S = ap(P, S0)
            E, W = ik(S, K-a*ln, np.linalg.norm(E0-S0), np.linalg.norm(W0-E0), pole)
            if s in wrist:                     # a real wrist: the hand may only bend so far away from the forearm
                a1, n1 = a, n
                for _ in range(12):
                    u = unit(W-E); an = np.degrees(np.arccos(np.clip(np.dot(a1, u), -1, 1)))
                    Q = rot(np.cross(a1, u), an-wrist[s]) if an > wrist[s] and np.linalg.norm(np.cross(a1, u)) > 1e-4 else np.eye(3); a, n = unit(a*.4+Q@a1*.6), Q@n1; n = unit(n-a*np.dot(a, n)); E, W = ik(S, K-a*ln, np.linalg.norm(E0-S0), np.linalg.norm(W0-E0), pole)
            p0 = E0-(S0+W0)/2; p1 = E-(S+W)/2; D[b] = D['upperarm02.'+s] = move(S0, E0-S0, p0, S, E-S, p1)
            F = move(E0, W0-E0, p0, E, W-E, p1); D['lowerarm01.'+s] = F; Hn = move(W0, a0, n0, W, a, n); D['wrist.'+s] = Hn; rel = Hn[:3, :3]@F[:3, :3].T; ax = unit(W-E); tw = np.arctan2(np.dot(np.cross(frame(ax, p1)[:, 2], rel@frame(ax, p1)[:, 2]-ax*np.dot(ax, rel@frame(ax, p1)[:, 2])), ax), np.dot(frame(ax, p1)[:, 2], rel@frame(ax, p1)[:, 2]))
            q = H0['lowerarm02.'+s]; M = about(ap(F, q), rot(ax, np.degrees(tw)*.55))@F; D['lowerarm02.'+s] = M; continue
        if b.startswith('upperleg01') and s in feet:
            S0, E0, W0 = H0[b], H0['lowerleg01.'+s], H0['foot.'+s]; off, yaw, pit = feet[s]; S = ap(P, S0); pole = rot(Z, yaw)@V(0, -1, 0); E, W = ik(S, W0+np.array(off, float), np.linalg.norm(E0-S0), np.linalg.norm(W0-E0), pole)
            D[b] = D['upperleg02.'+s] = move(S0, E0-S0, V(0, -1, 0), S, E-S, pole); D['lowerleg01.'+s] = D['lowerleg02.'+s] = move(E0, W0-E0, V(0, -1, 0), E, W-E, pole); m = about(W0, rot(Z, yaw)@rot(X, pit)); m[:3, 3] += W-W0; D['foot.'+s] = m; continue
        M = P@about(H0[b], R[b]) if b in R else P
        if b.startswith('finger') and s in curl:
            a0, n0, b0, _ = HAND[s]; f, k = int(b[6]), int(b[8])
            if f > 1: M = P@about(H0[b], rot(np.cross(a0, n0), curl[s][k-1]*(1+.06*(f-3))))
            elif s in thumb: M = P@about(H0[b], rot(a0, (1 if s == 'L' else -1)*thumb[s][0]*(k == 1))@rot(np.cross(a0, n0), thumb[s][k]))
        D[b] = M
    return D
def skin(nm, D):
    v, k, w = d[nm+'_v'].astype(np.float32), d[nm+'_k'], d[nm+'_w'].astype(np.float32); M = np.stack([D[b] for b in USED]).astype(np.float32)[:, :3]; h = np.c_[v, np.ones(len(v), np.float32)]; o = np.zeros_like(v)
    for i in range(k.shape[1]): o += w[:, i:i+1]*np.einsum('nij,nj->ni', M[k[:, i]], h)
    return o
