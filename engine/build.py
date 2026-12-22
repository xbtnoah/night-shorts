"""Runs inside Blender: downloads the CC0 base mesh once, sculpts the monster, grows the hair -> data/*.npz"""
import os, sys, runpy, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); D = os.path.join(HERE, '..', 'data', 'makehuman')
import creature as CR
URL = 'https://raw.githubusercontent.com/makehumancommunity/makehuman/master/makehuman/data/'
files = ['3dobjs/base.obj', 'rigs/default.mhskel', 'rigs/default_weights.mhw']+['targets/%s.target' % n for n in [*CR.BASE, *CR.MORPHS, *[k % s for k in CR.BOTH_SIDES for s in 'lr']]]
for f in files:
    p = os.path.join(D, *f.split('/'))
    if os.path.exists(p): continue
    os.makedirs(os.path.dirname(p), exist_ok=True); print('get', f, flush=True)
    try: b = urllib.request.urlopen(URL+f, timeout=60).read()
    except Exception as e: sys.exit('Could not download %s (%s). Check the target name in creatures/%s.py and your connection.' % (f, e, CR.NAME))
    with open(p+'.part', 'wb') as h: h.write(b)
    os.replace(p+'.part', p)
os.makedirs(os.path.join(HERE, '..', 'data', CR.NAME), exist_ok=True); print('sculpting', flush=True); runpy.run_path(os.path.join(HERE, 'bake.py'), run_name='__main__')
print('growing hair', flush=True); runpy.run_path(os.path.join(HERE, 'hairbake.py'), run_name='__main__'); print('BUILD DONE', flush=True)
