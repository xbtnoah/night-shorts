"""Giant built from the CC0 MakeHuman base mesh: morph targets + our own exaggeration. Units: metres, faces -Y, Z up."""
import numpy as np, json, os
import creature as CR
B = os.environ.get('MH_DATA', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'makehuman'))+'/'; T = B+'targets/'
def load():
    v, g, cur = [], {}, None
    for l in open(B+'3dobjs/base.obj'):
        if l[:2] == 'v ': v.append([float(x) for x in l.split()[1:4]])
        elif l[:2] == 'g ': cur = l.split()[1]
        elif l[:2] == 'f ': g.setdefault(cur, []).append([int(q.split('/')[0])-1 for q in l.split()[1:]])
    return np.array(v), g
v0, G = load()
def tgt(name, w):
    for l in open(T+name+'.target'):
        if l[0] in '#\n': continue
        a = l.split(); v0[int(a[0])] += np.array([float(x) for x in a[1:4]])*w
def both(p, w): tgt(p % 'l', w); tgt(p % 'r', w)
def morph():
    for n, w in CR.BASE.items(): tgt(n, w)
    for n, w in CR.MORPHS.items(): tgt(n, w)
    for n, w in CR.BOTH_SIDES.items(): both(n, w)
SK = json.load(open(B+'rigs/default.mhskel')); WT = json.load(open(B+'rigs/default_weights.mhw'))['weights']; BN = list(SK['bones'])
jt = lambda n: v0[SK['joints'][n]].mean(0)
def W(names):
    w = np.zeros(len(v0))
    for b in names:
        for i, x in WT.get(b, []): w[i] += x
    return np.clip(w, 0, 1)
def desc(root):
    out = [root]
    for b in BN:
        p = b
        while p and p != root: p = SK['bones'][p]['parent']
        if p == root and b != root: out.append(b)
    return out
def scale_part(root, s):
    global v0
    c = jt(SK['bones'][root]['head']); w = np.zeros(len(v0)); m = desc(root); w = W(m); jids = []
    for b in m:
        for e in ('head', 'tail'):
            n = SK['bones'][b][e]
            if not (b == root and e == 'head'): jids += SK['joints'][n]
    w[jids] = 1; v0 = v0+(v0-c)*(np.array(s)-1)*w[:, None]
def fatten(names, a, b, f, bias=(0, 0, 0)):          # push a limb away from its bone line
    global v0
    A, C_ = jt(a), jt(b); u = (C_-A)/np.linalg.norm(C_-A); w = W(names); d = v0-A; t = np.outer(d@u, u); v0 = v0+(d-t)*(np.array(f)-1)*w[:, None]+np.outer(w, bias)
def shorten(k):                                    # shorter legs, joints included
    global v0
    hip = jt(SK['bones']['upperleg01.L']['head'])[1]; v0[:, 1] = np.where(v0[:, 1] < hip, hip+(v0[:, 1]-hip)*k, v0[:, 1])
def build(height=CR.HEIGHT):
    morph()
    t_ = CR.THICK; shorten(CR.SCALE['legs']); h = lambda n: SK['bones'][n]['head']
    tor = ['spine01', 'spine02', 'spine03', 'spine04', 'spine05', 'root', 'pelvis.L', 'pelvis.R', 'breast.L', 'breast.R']
    fatten(tor, h('spine05'), h('neck01'), t_['torso'], (0, 0, .15)); fatten(['spine03', 'spine04', 'spine05'], h('spine05'), h('neck01'), t_['belly'], (0, 0, .35)); fatten(['neck01', 'neck02', 'neck03'], h('neck01'), h('head'), t_['neck'])
    for s in 'LR':
        s = '.'+s; fatten(['clavicle'+s, 'shoulder01'+s], h('clavicle'+s), h('upperarm01'+s), t_['shoulder'], (0, .3, 0)); fatten(['upperarm01'+s, 'upperarm02'+s], h('upperarm01'+s), h('lowerarm01'+s), t_['upperarm']); fatten(['lowerarm01'+s, 'lowerarm02'+s], h('lowerarm01'+s), h('wrist'+s), t_['forearm'])
        fatten(['upperleg01'+s, 'upperleg02'+s], h('upperleg01'+s), h('lowerleg01'+s), t_['thigh']); fatten(['lowerleg01'+s, 'lowerleg02'+s], h('lowerleg01'+s), h('foot'+s), t_['shin'])
    scale_part('head', CR.SCALE['head'])
    for s in 'LR': scale_part('wrist.'+s, CR.SCALE['hand']); scale_part('foot.'+s, CR.SCALE['foot'])
    ids = np.unique(np.concatenate([np.ravel(f) for f in G['body']])); lo, hi = v0[ids, 1].min(), v0[ids, 1].max(); k = height/(hi-lo)
    v = np.stack([v0[:, 0], -v0[:, 2], v0[:, 1]-lo], 1)*k; J = {n: v[i].mean(0) for n, i in SK['joints'].items()}
    bones = {b: (J[q['head']], J[q['tail']], q['parent']) for b, q in SK['bones'].items()}
    w = np.zeros((len(v), len(BN)), np.float32)
    for j, b in enumerate(BN):
        for i, x in WT.get(b, []): w[i, j] += x
    s = w.sum(1); w[s > 0] /= s[s > 0][:, None]; return v, G, bones, w
