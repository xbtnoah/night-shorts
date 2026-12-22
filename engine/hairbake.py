"""Grow every strand once, in the rest pose. film.py bends them with the bones, gravity and drag."""
import bpy, numpy as np, random, math, rig
from mathutils import Vector, noise, kdtree
from creature import HAIR_COUNT
from rig import V, H0, X, Y, Z
d = rig.d; PV = RV = d['body_v']; D = {'head': np.eye(4), 'jaw': np.eye(4)}; OUT = {}; lipU, lipL = H0['oris05'], H0['oris01']
q_ = d['body_q']; hw = d['hw']; ey, ez, mx_ = H0['eye.L'][1], H0['eye.L'][2], 0; mz = (lipU[2]+lipL[2])/2
va, vb, vc, vd = [PV[q_[:, i]] for i in range(4)]; FN = np.cross(vc-va, vd-vb); FN /= np.linalg.norm(FN, axis=1)[:, None]+1e-9; AR = np.linalg.norm(np.cross(vc-va, vd-vb), axis=1); RC = RV[q_].mean(1); HW = hw[q_].mean(1)
HD = D['head']; hcen = V(0, H0['head'][1]-1.0, ez-.3); vz = np.vectorize
def nz(P, f, sd): return np.array([noise.noise_vector(Vector((p*f+sd).tolist())) for p in P])
def hair(name, w, count, L0, L1, r, grav, out, clump, seed, K=12, avoid=True, frizz=.10):
    count = HAIR_COUNT.get(name, count); R = np.random.default_rng(seed); w = np.clip(w, 0, None)*AR; w = w/w.sum(); f = R.choice(len(w), count, p=w); u = R.random((count, 1)); t = R.random((count, 1)); p = (va[f]*(1-u)+vb[f]*u)*(1-t)+(vd[f]*(1-u)+vc[f]*u)*t; n = FN[f]
    cid = R.choice(count, max(1, count//clump))
    kd = kdtree.KDTree(len(cid)); [kd.insert(q, i) for i, q in enumerate(p[cid].tolist())]; kd.balance(); own = np.array([kd.find(q)[1] for q in p.tolist()]); L = R.uniform(L0, L1, (count, 1))*(.65+.7*R.random((len(cid), 1))[own]); dr = n*out+R.normal(0, .22, (count, 3)); pts = [p-n*.05]; q = p.copy(); st = L/(K-1)
    for k in range(1, K):
        g_ = k/(K-1); v = dr*(1-g_)**1.6+np.array([0, 0, -1.])*grav*(g_+.18)+nz(q[cid], .55, seed)[own]*.75*g_+R.normal(0, frizz, (count, 3)); v /= np.linalg.norm(v, axis=1)[:, None]; q = q+v*st
        if avoid:                          # stay outside the skull
            e_ = (q-hcen)/np.array([3.75, 4.3, 4.6]); l = np.linalg.norm(e_, axis=1); m = l < 1; q[m] = hcen+(q[m]-hcen)/l[m][:, None]
            qr = (q-HD[:3, 3])@HD[:3, :3]; face = (qr[:, 1] < ey+3.0) & (qr[:, 2] < ez+4.2); lim = 3.15+.5*np.abs(np.sin(own*7.)); m = face & (np.abs(qr[:, 0]) < lim); qr[m, 0] = np.where(qr[m, 0] >= 0, 1, -1)*(lim[m]*.75+np.abs(qr[m, 0])*.25); q[m] = qr[m]@HD[:3, :3].T+HD[:3, 3]
        pts.append(q.copy())
    P = np.stack(pts, 1); g_ = np.linspace(0, 1, K)[None, :, None]; P = P+(P[cid][own]-P)*(g_**.8*.80)*(1 if clump > 1 else 0)
    c4 = q_[f, 0]; OUT[name] = (P.astype(np.float32), d['body_k'][c4], d['body_w'][c4].astype(np.float32), r)
x_, y_, z_ = np.abs(RC[:, 0]), RC[:, 1], RC[:, 2]; ss = lambda a, b, v: np.clip((v-a)/(b-a), 0, 1)
hairline = ez+3.2+.25*np.sin(RC[:, 0]*2.3)-ss(ey+1.2, ey+3.2, y_)*4.2-ss(1.6, 2.8, x_)*.5
scalp = (HW > .8)*(y_ > ey+2.0)*ss(0, .35, z_-hairline)*(FN[:, 2] > -.6)
beard = (HW > .55)*~((np.abs(RC[:, 0]) < 2.6)*(RC[:, 1] > lipU[1]+.05)*(((RC-np.array([0, lipU[1]+1.4, mz]))*FN).sum(1) < 0))*~((x_ < 1.5)*(z_ > mz-1.25))*(z_ < ez-1.7)*(z_ > ez-6.6)*(y_ < ey+3.2)*np.maximum(ss(mz-.55, mz-1.1, z_), ss(1.75, 2.35, x_)*ss(ez-1.6, ez-2.6, z_))
mous = (HW > .8)*(z_ > mz+.55)*(z_ < mz+1.0)*(x_ < 2.1)*(x_ > .9)*(y_ < ey+.6)*(FN[:, 1] < .2)
brow = (HW > .8)*(np.abs(z_-(ez+.95+.12*x_)) < .26)*(x_ > .35)*(x_ < 2.3)*(y_ < ey+.8)
hair('scalp', scalp, 22000, 3.6, 8.0, .020, 1.15, .55, 60, 11, 14); hair('beard', beard, 20000, 2.2, 6.2, .019, 1.3, .5, 55, 12, 13, False); hair('mous', mous, 1300, .7, 1.6, .017, 1.1, .8, 14, 13, 8, False, .06); hair('brow', brow, 2600, .5, 1.1, .017, .4, 1.0, 8, 14, 7, False, .06)
bz = (HW < .3)
HF = d['hand'][q_].mean(1); pn = np.where(RC[:, :1] > 0, rig.HAND['L'][1], rig.HAND['R'][1]); dors = -(FN*pn).sum(1); arm = bz*(x_ > 4.2)*(z_ < 31)*(HF < .25); hair('handh', (HF > .2)*ss(.05, .45, dors)*bz*(z_ > 15.8), 15000, .45, 1.5, .012, .55, .45, 9, 21, 7, False)
hair('armh', arm*ss(.0, .6, .6-FN[:, 1]*0)*(np.array([noise.noise(Vector((p*.5).tolist())) for p in RC[::1]]) > -.12 if len(RC) < 10 else 1), 30000, .8, 2.4, .0125, .9, .5, 13, 15, 7, False)
hair('chest', bz*(x_ < 4.2)*(y_ < -.5)*(z_ > 22)*(z_ < 27.6), 4000, .5, 1.3, .010, .9, .7, 12, 16, 7, False)
hair('back', bz*(z_ > 24.5)*(y_ > -1.2), 7000, .7, 2.0, .012, .9, .7, 20, 17, 9, False)
hair('skirt', bz*(x_ < 6)*(z_ > 14.3)*(z_ < 17.4), 26000, 3.2, 6.4, .021, 1.5, .55, 50, 18, 11, False); hair('legs', bz*(z_ > 3)*(z_ < 13), 4500, .4, 1.0, .010, .9, .6, 8, 19, 6, False)

o = {}
for n, (P, k, w, r) in OUT.items(): o.update({n+'_P': P, n+'_k': k, n+'_w': w, n+'_r': r})
np.savez(rig.DATA+'/hair.npz', names=np.array(list(OUT)), **o); print({n: len(v[0]) for n, v in OUT.items()})
