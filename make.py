"""night-shorts: one command line for everything.

  python make.py build                 sculpt the monster (once, and after every change to creatures/<name>.py)
  python make.py sheet 2,8,10.5,22     grey preview stills of the choreography -> sheet.jpg    (seconds)
  python make.py animatic              grey preview of the whole film          -> animatic.mp4 (about a minute)
  python make.py still 10.9            one real frame                          -> stills/
  python make.py draft                 whole film, low quality, 8 fps          -> draft.mp4
  python make.py film                  1080x1920, 24 fps with sound            -> film.mp4     (hours; safe to stop and rerun)

Add --creature stalker (or your own file from creatures/) to any command. Files land in out/<creature>/.
"""
import os, sys, glob, shutil, subprocess
ROOT = os.path.dirname(os.path.abspath(__file__)); E = os.path.join(ROOT, 'engine'); OUT = os.path.join(ROOT, 'out'); FIRST = 40        # the film starts on this frame
def blender():
    c = [os.environ.get('BLENDER', ''), shutil.which('blender') or ''] + sorted(glob.glob(r'C:\Program Files\Blender Foundation\Blender *\blender.exe'), reverse=True) + ['/Applications/Blender.app/Contents/MacOS/Blender']
    for p in c:
        if p and os.path.exists(p): return p
    sys.exit('Blender not found. Install it from blender.org (5.x), or set the BLENDER environment variable to its path.')
def bl(script, *a):
    r = subprocess.run([blender(), '-b', '--factory-startup', '--python-exit-code', '1', '-P', os.path.join(E, script), '--', *map(str, a)])
    if r.returncode: sys.exit('Blender stopped with an error, see above.')
def ffmpeg():
    p = shutil.which('ffmpeg')
    if p: return p
    try: import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError: sys.exit('ffmpeg not found. Run: pip install imageio-ffmpeg')
def py(script, *a): subprocess.run([sys.executable, os.path.join(E, script), *map(str, a)], check=True)
def last(): sys.path.insert(0, E); import act; return int(act.DUR*act.FPS)-3
def video(folder, fps, out):
    wav = os.path.join(OUT, 'sound.wav'); py('sound.py', wav, FIRST/24); lst = os.path.join(OUT, 'frames.txt')
    with open(lst, 'w') as f: f.writelines("file '%s'\nduration %f\n" % (p.replace('\\', '/').replace("'", "'\\''"), 1/fps) for p in sorted(glob.glob(os.path.join(folder, '*.jpg'))))
    subprocess.run([ffmpeg(), '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', wav, '-vf', 'scale=1080:1920:flags=lanczos,fps=24', '-c:v', 'libx264', '-crf', '17', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', out], check=True); print('saved', out)
if __name__ == '__main__':
    a = sys.argv[1:]; who = 'giant'
    if '--creature' in a: i = a.index('--creature'); who = a[i+1]; del a[i:i+2]
    os.environ['CREATURE'] = who; OUT = os.path.join(OUT, who); cmd = a[0] if a else ''; os.makedirs(OUT, exist_ok=True)
    if cmd in ('sheet', 'animatic', 'still', 'draft', 'film') and not os.path.exists(os.path.join(ROOT, 'data', who, 'hair.npz')): print('First run: building the monster'); bl('build.py')
    if cmd == 'build': bl('build.py')
    elif cmd == 'sheet': py('animatic.py', os.path.join(OUT, 'sheet.jpg'), a[1])
    elif cmd == 'animatic': py('animatic.py', os.path.join(OUT, 'animatic.mp4'), 12)
    elif cmd == 'still':
        for t in a[1].split(','): f = int(float(t)*24); bl('film.py', os.path.join(OUT, 'stills'), f, f+1, 1, 50, 32)
    elif cmd == 'draft': bl('film.py', os.path.join(OUT, 'draft'), FIRST, last(), 3, 34, 16, .6); video(os.path.join(OUT, 'draft'), 8, os.path.join(OUT, 'draft.mp4'))
    elif cmd == 'film': bl('film.py', os.path.join(OUT, 'film'), FIRST, last(), 0, 100, 40); video(os.path.join(OUT, 'film'), 24, os.path.join(OUT, 'film.mp4'))
    else: print(__doc__)
