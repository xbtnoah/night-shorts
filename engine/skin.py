"""Wrinkles, folds, brow furrows, eye bags and warts as one displacement value per vertex (rest pose)."""
import numpy as np
U = np.uint32
def h3(x, y, z):
    with np.errstate(over='ignore'):
        h = x.astype(np.int64).astype(U)*U(374761393)+y.astype(np.int64).astype(U)*U(668265263)+z.astype(np.int64).astype(U)*U(1274126177); h = (h ^ (h >> U(13)))*U(1274126177); return h ^ (h >> U(16))
def vn(x, y, z):
    i, j, k = np.floor(x), np.floor(y), np.floor(z); q = lambda t: t*t*t*(t*(t*6-15)+10); f, g, h = q(x-i), q(y-j), q(z-k); R = lambda a, b, c: (h3(i+a, j+b, k+c) & U(0xffff))/65535.
    m = lambda a, b, t: a+(b-a)*t; return m(m(m(R(0, 0, 0), R(1, 0, 0), f), m(R(0, 1, 0), R(1, 1, 0), f), g), m(m(R(0, 0, 1), R(1, 0, 1), f), m(R(0, 1, 1), R(1, 1, 1), f), g), h)
def ridge(x, y, z, o):
    r, a = 0., .5
    for i in range(o): n = 1-np.abs(2*vn(x+i*9.1, y+i*3.7, z)-1); r = r+a*n*n; a *= .55; x, y, z = x*2.05, y*2.05, z*2.05
    return r
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def skin(v, eye_y, eye_z, head):
    x, y, z = v.astype(float).T; wx = x+.5*vn(x, y, z*.8)-.25; wz = z+.5*vn(z*.9+5, x*.9, y)-.25
    body = -.16*(ridge(wx*.45, y*.45, wz*1.1, 4)-.45)+.10*(vn(x*.8, y*.8, z*.8)-.5)                                   # sagging folds
    face = -.075*(ridge(wx*.9, y*.9, wz*2.2, 5)-.45)+.05*(vn(x*2.1, y*2.1, z*2.1)-.5); ez = z-eye_z
    fr = ss(.55, 1., ez)*(1-ss(2.6, 3.6, ez))*(y < eye_y+1.6); face = face-.075*fr*(.5+.5*np.sin((z+.16*np.cos(x*1.3)+.22*vn(x*.8, x*0+2, z*.5))*9.5))**5      # brow furrows
    bag = ss(-1.5, -.4, ez)*(1-ss(-.4, -.1, ez))*(y < eye_y+.9)*(np.abs(x) > .7); face = face-.05*bag*(.5+.5*np.sin((z+.25*np.abs(x))*15))**4
    wart = 0.
    for s in (0, 1):
        q = 1.15 if s else .6; a, b, d = np.floor(x*q), np.floor(y*q), np.floor(z*q); k = h3(a+s*77, b, d); c = lambda o, n: (o+.3+.4*((k >> U(n)) & U(255))/255)/q; r = (.10+.13*((k >> U(5)) & U(7))/7)*(1 if s else 1.5)
        dd = ((x-c(a, 8))**2+(y-c(b, 16))**2+(z-c(d, 24))**2)/(r*r); wart = wart+((k & U(15)) < (2 if s else 3))*r*.55*np.exp(-dd*1.2)
    return (body*(1-head)+face*head+wart*(1-.35*head)).astype(np.float32)
