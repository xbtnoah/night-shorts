"""All sound is synthesised from the same event times as the picture. python sound.py out.wav [start_seconds]"""
import numpy as np, sys, wave, act
from act import T, DUR
SR = 48000; N = int(SR*(DUR+.4)); L = np.zeros((N, 2)); R = np.random.default_rng(2); t_ = np.arange(N)/SR
def filt(x, lo=None, hi=None, sl=1):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1/SR); g = np.ones(len(f))
    if lo: g *= 1/(1+(lo/np.maximum(f, 1))**(4*sl))
    if hi: g *= 1/(1+(f/hi)**(4*sl))
    return np.fft.irfft(X*g, len(x))
def nz(d, lo=None, hi=None): x = filt(R.normal(size=int(SR*d)+64), lo, hi); return x/(np.abs(x).max()+1e-9)
def put(x, t, g=1., pan=0.):
    i = int(t*SR); 
    if i < 0: x = x[-i:]; i = 0
    x = x[:max(0, N-i)]; L[i:i+len(x), 0] += x*g*np.sqrt((1-pan)/2)*1.41; L[i:i+len(x), 1] += x*g*np.sqrt((1+pan)/2)*1.41
env = lambda d, a, r: np.minimum(1, np.arange(int(SR*d)+64)/SR/a)*np.exp(-np.arange(int(SR*d)+64)/SR/r); tt = lambda d: np.arange(int(SR*d)+64)/SR
def boom(f, d, r, drop=.5): q = tt(d); return np.sin(2*np.pi*(f*q+f*drop*.08*(1-np.exp(-q/.08))))*env(d, .004, r)
def slow(f, seed): R2 = np.random.default_rng(seed); n = int(DUR*f)+4; return np.interp(t_, np.arange(n)/f, R2.random(n))
# wind, wires humming
put(filt(R.normal(size=N), 120, 520)*8*(.35+.65*slow(.6, 1)), 0, .055, -.2); put(filt(R.normal(size=N), 700, 1500)*14*slow(.8, 2)**2, 0, .028, .3)
# footsteps
for tl, s, y in act.land():
    if tl < 0: continue
    near = np.clip(18/max(14, y+47), .2, 1.15); p = .25 if s == 'L' else -.25; put(boom(38, 1.6, .38, 1.2), tl, 1.0*near, p*.4); put(boom(64, .7, .13), tl, .55*near, p); put(nz(.8, 60, 900)*env(.8, .003, .12), tl, .6*near, p); put(nz(1.2, 900, 5200)*env(1.2, .01, .22), tl+.02, .20*near, p); put(nz(1.8, 30, 160)*env(1.8, .02, .5), tl+.05, .5*near)
# the trunk: speed-driven scrape with stones under it
tip = []; ts = np.arange(0, T['free'], 1/30)
for q in ts: tip.append(act.ap(act.state(q)['club'], act.V(0, 0, 13.2)))
sp = np.interp(t_, ts, np.linalg.norm(np.gradient(np.array(tip), ts, axis=0), axis=1), right=0)/6; dist = np.interp(t_, ts, np.clip(20/np.maximum(14, np.array(tip)[:, 1]+47), .25, 1))
put(filt(R.normal(size=N), 70, 420)*9*sp**1.2*(.5+.5*slow(13, 3))*dist, 0, .22, -.45); put(filt(R.normal(size=N), 1500, 6500)*4*sp**1.4*(.3+.7*slow(24, 4)**2)*dist, 0, .10, -.45)
# crossing bell while the lamps blink
for k in range(int(DUR*2.2)):
    q = k/2.2
    if q > T['take']+.4: break
    d = .42; x = sum(a*np.sin(2*np.pi*f*tt(d)) for f, a in ((1244, 1), (2503, .5), (3710, .25)))*env(d, .001, .10); put(x, q, .035, .35)
# metal voices
def groan(f0, f1, d, seed):
    q = tt(d); R2 = np.random.default_rng(seed); n = int(d*9)+3; f = np.interp(q, np.linspace(0, d, n), np.linspace(f0, f1, n)*(1+R2.uniform(-.13, .13, n))); ph = 2*np.pi*np.cumsum(f)/SR; x = sum(np.sin(ph*m+R2.random()*6)/m**.8 for m in (1, 2.76, 5.4, 8.9)); x *= .55+.45*np.sign(np.sin(2*np.pi*31*q+3*np.sin(q*9))); return filt(x, 150, 4800)*np.sin(np.pi*np.clip(q/d, 0, 1))**.5/3
def clang(f, d=1.4, r=.3): q = tt(d); return sum(np.sin(2*np.pi*f*m*q+m)*np.exp(-q/(r/m**.5)) for m in (1, 1.51, 2.32, 2.94, 4.1))/5*np.minimum(1, q/.001)
def glass(t, n, spread, g, pan=0):
    for _ in range(n): f = R.uniform(2600, 8200); put(np.sin(2*np.pi*f*tt(.22))*env(.22, .0006, R.uniform(.01, .06)), t+R.random()**1.5*spread, g*R.uniform(.2, 1), pan+R.uniform(-.4, .4))
def crunch(t, g, k=1):
    for i in range(int(16*k)): put(nz(.12, 300, 5200)*env(.12, .001, .018), t+R.random()*.22, g*R.uniform(.3, 1), R.uniform(-.3, .3))
    put(boom(70, .5, .11), t, g*1.1); put(nz(.5, 120, 1700)*env(.5, .002, .10), t, g)
put(nz(.5, 200, 2500)*env(.5, .004, .07), T['grab'], .5, .4); put(boom(55, .8, .15), T['grab'], .6, .3); put(groan(210, 120, 1.7, 3), T['grab']+.05, .30, .4); put(clang(310), T['grab']+.05, .35, .4); put(clang(190, 2, .5), T['grab']+.45, .25, .5); put(groan(150, 260, 1.4, 4), T['grab']+1.0, .13, .35)
crunch(T['bite'], .75, 2); put(groan(420, 160, .7, 5), T['bite'], .5); glass(T['bite'], 130, .5, .10); put(clang(260, 2, .5), T['bite']+.02, .5); put(groan(330, 700, .9, 6), T['tear']-.05, .6, .15); crunch(T['tear'], .6, 2.4); glass(T['tear'], 170, .9, .10, .1); put(clang(170, 2.4, .6), T['tear']+.1, .45, .2)
def sparks(t, d, g, pan):
    for _ in range(int(d*150)): put(nz(.02, 2500)*env(.02, .0003, .003), t+R.random()*d, g*R.random()**2, pan)
    put(nz(d, 90, 4000)*(np.sign(np.sin(2*np.pi*50*tt(d)))*.5+.5)*env(d, .01, d*.5), t, g*.35, pan)
sparks(T['bite'], .8, .5, .1); sparks(12.9, .45, .35, .4); sparks(15.6, .35, .4, .5); sparks(17.8, .35, .45, .5)
for q in (1.1, 2.0, 3.1): glass(T['bite']+q, 45, .8, .05)
for c in (11.15, 11.6, 12.05): crunch(c, .42, 1.3); glass(c, 34, .25, .06); put(nz(.3, 200, 1300)*env(.3, .03, .08), c+.05, .35)
# voice: breath and throat, pulses through moving formants
def throat(d, f0, form, g_=1, rough=.5, seed=1, noise_=.35):
    q = tt(d); R2 = np.random.default_rng(seed); n = int(d*14)+3; f = np.interp(q, np.linspace(0, d, len(f0)), f0)*(1+rough*.18*(np.interp(q, np.linspace(0, d, n), R2.random(n))-.5)); ph = np.cumsum(f)/SR; src = ((ph % 1)**3-.25)*(1+rough*.5*np.sin(np.pi*ph))+noise_*R2.normal(size=len(q))*.5; y = np.zeros(len(q))
    for k, (c, w, a) in enumerate(form): y += filt(src, c-w, c+w, 1.6)*a
    return y/(np.abs(y).max()+1e-9)*np.sin(np.pi*np.clip(q/d, 0, 1))**.6*g_
AH, OH, MM = ((330, 110, 1), (720, 160, .8), (1500, 300, .25)), ((230, 90, 1), (520, 130, .7), (1200, 250, .15)), ((130, 60, 1), (300, 90, .5))
def breath(t, d, g, inn=False): x = filt(R.normal(size=int(SR*d)+64), 260 if inn else 170, 1500 if inn else 900); x /= np.abs(x).max(); put(x*np.sin(np.pi*np.clip(tt(d)/d, 0, 1))**1.4, t, g)
for k, q in enumerate(np.arange(.6, T['stop'], 1.9)): breath(q, .8, .10+.02*k, True); put(throat(1.0, (44, 38), MM, seed=k), q+.85, .15+.03*k)
put(throat(1.1, (52, 60, 47), OH, seed=20), 7.15, .30); put(throat(.8, (60, 46), OH, seed=21), T['grab']+.5, .32); put(throat(.55, (75, 55), AH, seed=22), T['mouth']-.25, .35)
for c in (11.3, 11.8): put(throat(.35, (50, 42), MM, seed=int(c*10)), c, .3)
put(nz(.45, 400, 5200)*env(.45, .008, .10), T['spit']-.02, .75); put(throat(.6, (85, 95, 60), AH, 1, 1, 23, .8), T['spit']-.08, .65); put(boom(48, 1.2, .24), T['spit']+2.05, .95, .05); put(clang(120, 1.6, .35), T['spit']+2.05, .5); crunch(T['spit']+2.05, .45, 1.5); glass(T['spit']+2.05, 60, .9, .06); put(clang(205, 1.2, .25), T['spit']+2.6, .25)
for k, q in enumerate(np.arange(14.4, T['stop2']+.6, 1.75)): breath(q, .7, .20+.05*k, True); put(throat(.95, (48, 38), MM, seed=40+k), q+.75, .28+.06*k)
# lays the trunk down, reaches, takes us
put(boom(42, 1.4, .3), T['lay'], .9, -.5); put(nz(.9, 80, 1500)*env(.9, .003, .16), T['lay'], .55, -.5); put(boom(40, 1.2, .25), T['free']+.35, .7, -.5); put(throat(1.5, (45, 55, 72), OH, seed=50), 20.7, .45); breath(21.0, .9, .4, True); put(filt(R.normal(size=int(SR*.8)), 90, 600)*np.sin(np.linspace(0, np.pi, int(SR*.8)))**3*5, T['reach']-.55, .22)
for k in range(26): put(nz(.05, 700, 5000)*env(.05, .001, .008), T['take']-.05+R.random()*.5, .5*R.random(), R.uniform(-.8, .8))
put(nz(.3, 60, 700)*env(.3, .002, .05), T['take'], 1.0); put(filt(R.normal(size=int(SR*1.1)), 60, 900)*np.sin(np.linspace(0, np.pi, int(SR*1.1)))**2*5, T['take']+.15, .20); breath(T['take']+.8, 1.0, .5, True)
def wet(t, n, d, g):
    for _ in range(n): f = R.uniform(260, 1500); q = tt(.09); put(np.sin(2*np.pi*(f*q+f*3.*q*q))*env(.09, .003, .016), t+R.random()*d, g*R.random(), R.uniform(-.7, .7))
wet(T['face']-.4, 45, 1.3, .22); put(throat(1.7, (50, 78, 92, 100), AH, 1, 1.3, 60, .6), T['face']-.15, .95); put(throat(1.7, (100, 157, 180, 205), AH, 1, 1.3, 61, .6), T['face']-.15, .35); wet(T['toss']+.1, 90, 1.7, .4); glass(T['inside'], 40, .9, .07)
put(nz(.35, 50, 600)*env(.35, .003, .07), T['inside'], .8); put(groan(180, 90, .8, 9), T['inside']+.1, .18); put(boom(52, .9, .16), T['shut']-.02, 1.2); put(nz(.4, 60, 420)*env(.4, .003, .09), T['shut']-.02, .9)
q = tt(.7); put(np.sin(2*np.pi*(120*q-55*q*q))*np.sin(np.pi*np.clip(q/.6, 0, 1))**2, T['shut']+.22, .75); wet(T['shut'], 40, .55, .4)
# inside the mouth everything outside turns dull
i = int((T['inside']-.1)*SR); L[i:] = L[i:]*.5+np.stack([filt(L[:, c], None, 900)[i:] for c in (0, 1)], 1)*.75
rv = np.zeros_like(L); 
for d, g in ((.067, .22), (.113, .18), (.181, .14), (.277, .10), (.41, .07)): k = int(d*SR); rv[k:, 0] += L[:-k, 1]*g; rv[k:, 1] += L[:-k, 0]*g
L += np.stack([filt(rv[:, c], 90, 2400) for c in (0, 1)], 1); L = np.tanh(L*1.35/np.quantile(np.abs(L), .9993)); s0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0; L = L[int(s0*SR):]; f = int(.06*SR); L[:f] *= np.linspace(0, 1, f)[:, None]; f = int(.25*SR); L[-f:] *= np.linspace(1, 0, f)[:, None]
w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((L*.93*32767).astype(np.int16).tobytes()); w.close()
