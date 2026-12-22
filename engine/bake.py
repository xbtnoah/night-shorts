"""Subdivide rest mesh AND its bone weights with the same Catmull-Clark operator, add wrinkles, save giant.npz"""
import bpy, numpy as np, os
from body import build, BN
from skin import skin
LV = 3
v, G, B, w = build(); bpy.ops.wm.read_factory_settings(use_empty=True); C = bpy.context.scene.collection
used = [j for j in range(len(BN)) if w[:, j].max() > .02]; out = dict(bones=np.array([BN[j] for j in used]), head=np.array([B[BN[j]][0] for j in range(len(BN))]), tail=np.array([B[BN[j]][1] for j in range(len(BN))]), names=np.array(BN), parent=np.array([B[b][2] or '' for b in BN]))
def sub(name, lv):
    f = G[name]; ids = np.unique(np.concatenate(f)); mp = {i: k for k, i in enumerate(ids)}; me = bpy.data.meshes.new(name); me.from_pydata(v[ids].tolist(), [], [[mp[i] for i in q] for q in f]); o = bpy.data.objects.new(name, me); C.objects.link(o); m = o.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = lv; m.use_limit_surface = False
    def ev(co):
        me.vertices.foreach_set('co', np.ascontiguousarray(co, np.float32).ravel()); me.update(); dg = bpy.context.evaluated_depsgraph_get(); dg.update(); e = o.evaluated_get(dg).to_mesh(); a = np.empty(len(e.vertices)*3, np.float32); e.vertices.foreach_get('co', a); t = None
        if co is V0: t = np.empty(len(e.loops), np.int32); e.loops.foreach_get('vertex_index', t); t = t.reshape(-1, 4)
        o.evaluated_get(dg).to_mesh_clear(); return a.reshape(-1, 3), t
    V0 = v[ids]; r, q = ev(V0); ws = []
    for i in range(0, len(used), 3):
        c = np.zeros((len(ids), 3)); k = used[i:i+3]; c[:, :len(k)] = w[ids][:, k]; ws.append(ev(c)[0][:, :len(k)])
    ws = np.clip(np.concatenate(ws, 1), 0, 1); k = np.argsort(-ws, 1)[:, :6]; ww = np.take_along_axis(ws, k, 1); ww /= ww.sum(1, keepdims=True); return r, q, k, ww, ws
lo = sub('body', 0); out.update(low_v=lo[0], low_q=lo[1], low_k=lo[2].astype(np.int32), low_w=lo[3])
hb = [i for i, j in enumerate(used) if BN[j] in ('head', 'jaw') or any(s in BN[j] for s in ('oris', 'risorius', 'levator', 'oculi', 'temporalis', 'orbicularis', 'special', 'tongue'))]
def hands(r, N, ds, ws):
    # ---- hands: knuckles, tendons, creases, calluses
    hs = np.zeros(len(r), np.float32); un = [BN[j] for j in used]; unit = lambda a: a/np.linalg.norm(a); vn_ = lambda q, f, s: np.sin(q[:, 0]*f+s)*np.sin(q[:, 1]*f*1.13+s*2)*np.sin(q[:, 2]*f*.91+s*3)
    for sd, g in (('L', 1), ('R', -1)):
        col = [i for i, b in enumerate(un) if b.endswith('.'+sd) and b.split('.')[0].startswith(('wrist', 'metacarpal', 'finger'))]; h = ws[:, col].sum(1); hs = np.maximum(hs, h); w0, m0 = B['wrist.'+sd][0], B['finger3-1.'+sd][0]; a = unit(m0-w0); b = B['finger2-1.'+sd][0]-B['finger5-1.'+sd][0]; b = unit(b-a*(a@b)); pn_ = np.cross(a, b); pn_ = pn_ if pn_@np.array([-g, 0, -1]) > 0 else -pn_
        dors = np.clip(-(N@pn_)*1.4, 0, 1); palm = np.clip((N@pn_)*1.4, 0, 1); q = r-w0; pa, pb = q@a, q@b; La = np.linalg.norm(m0-w0)
        for f in range(1, 6):
            fw = ws[:, [i for i, x in enumerate(un) if x.startswith('finger%d-' % f) and x.endswith(sd)]].sum(1); k0 = B['finger%d-1.%s' % (f, sd)][0]
            for kk in (1, 2, 3):
                jn, tl = B['finger%d-%d.%s' % (f, kk, sd)][:2]; ax = unit(tl-jn); dd = r-jn; al = dd@ax; ds += h*(.13 if kk > 1 else .10)*np.exp(-(dd**2).sum(1)/.30)*(.35+.65*dors)
                if kk > 1: ds -= .055*fw*sum(np.exp(-((al-c+.03*np.sin(pb*9+f))/.055)**2) for c in (-.17, 0, .15))
            if f > 1: s_ = np.clip(((r-w0)@(k0-w0))/((k0-w0)@(k0-w0)), .12, 1); dl = np.linalg.norm(r-w0-s_[:, None]*(k0-w0), axis=1); ds += .16*h*dors*np.exp(-(np.maximum(dl-.32, 0)/.22)**2)*(1-fw)
        for c0, c1, c2 in ((.84, .06, .10), (.62, -.10, .16), (.42, .22, -.12)): ds -= .13*h*palm*np.exp(-((pa/La-c0-c1*pb/1.3-c2*(pb/1.3)**2+.02*np.sin(pb*7))/.035)**2)*(pa < La*1.05)
        ds += h*(.05*vn_(r, 3.1, 1.)+.035*vn_(r, 6.3, 2.)+.028*vn_(r, 11., 4.))
    return ds, hs

for n, lv in (('body', LV), ('helper-upper-teeth', 2), ('helper-lower-teeth', 2), ('helper-tongue', 1), ('helper-l-eye', 2), ('helper-r-eye', 2)):
    r, q, k, ww, ws = sub(n, lv)
    if n == 'body':
        hw = np.ascontiguousarray(ws[:, hb].sum(1), np.float32); e = B['eye.L'][0]; ds = skin(r, e[1], e[2], hw)
        a, b, c, d = [r[q[:, i]] for i in range(4)]; fn = np.cross(c-a, d-b); N = np.zeros_like(r); [np.add.at(N, q[:, i], fn) for i in range(4)]; N /= np.linalg.norm(N, axis=1)[:, None]+1e-9
        mz = (B['oris01'][0][2]+B['oris05'][0][2])/2; my = B['oris01'][0][1]; inside = (np.abs(r[:, 2]-mz) < .75) & (np.abs(r[:, 0]) < 2.2) & (hw > .9); ds[inside] *= .25; ds[(np.linalg.norm((r-e)*[1, 1, 1.2], axis=1) < .75) | (np.linalg.norm((r-e*[-1, 1, 1])*[1, 1, 1.2], axis=1) < .75)] *= .3
        ds, out['hand'] = hands(r, N, ds, ws)
        r = r+N*ds[:, None]; out['hw'] = hw; out['nrm'] = N; print('body', len(r), 'mouth', my, mz, 'eye', e)
    n = n.replace('helper-', ''); out.update({n+'_v': r, n+'_q': q, n+'_k': k.astype(np.int32), n+'_w': ww})
np.savez(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', os.environ.get('CREATURE', 'giant'), 'giant.npz'), **out)
