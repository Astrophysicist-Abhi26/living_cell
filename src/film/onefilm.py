# onefilm.py — joins the 20 shots into one film with their captions: movie/the_living_cell_film.mp4 (2560x1440) and web/the_living_cell_film_1080p.mp4
import sys, os, json, glob, subprocess, tempfile
sys.path.insert(0, os.path.expanduser('~/living_cell/py'))
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.expanduser('~/living_cell'); FF = glob.glob(f'{R}/py/imageio_ffmpeg/binaries/ffmpeg*')[0]; caps = json.load(open(f'{R}/caps.json')); W, H = 2560, 1440; T = f'{R}/frames/film'; os.makedirs(T, exist_ok=True); N = '/usr/share/fonts/truetype/noto/NotoSans-'
big, small, tiny = ImageFont.truetype(N + 'Bold.ttf', 50), ImageFont.truetype(N + 'Regular.ttf', 33), ImageFont.truetype(N + 'Regular.ttf', 22)
def wrap(d, t, f, w):
    L, c = [], ''
    for x in t.split():
        if d.textlength((c + ' ' + x).strip(), font=f) > w: L.append(c); c = x
        else: c = (c + ' ' + x).strip()
    return L + [c]
def card(i, title, text, foot=None):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); L = wrap(d, text, small, 1240); y = H - 96 - 44 * len(L) - 66; sh = Image.new('L', (W, H), 0); ImageDraw.Draw(sh).rounded_rectangle((W / 2 - 760, y - 30, W / 2 + 760, H - 60), 90, fill=170); sh = sh.filter(ImageFilter.GaussianBlur(60)); im = Image.merge('RGBA', (*[Image.new('L', (W, H), v) for v in (6, 7, 12)], sh)); d = ImageDraw.Draw(im)
    d.text((W / 2, y), title, font=big, fill=(246, 241, 228, 255), anchor='ma', stroke_width=2, stroke_fill=(6, 7, 12, 255)); y += 70
    for l in L: d.text((W / 2, y), l, font=small, fill=(232, 226, 210, 255), anchor='ma', stroke_width=1, stroke_fill=(6, 7, 12, 255)); y += 44
    if foot: d.text((W / 2, H - 52), foot, font=tiny, fill=(200, 194, 178, 255), anchor='ma', stroke_width=1, stroke_fill=(6, 7, 12, 255))
    p = f'{T}/{i}.png'; im.save(p); return p
seg = []
for n, (i, title, text, s) in enumerate(caps):
    last = n == len(caps) - 1; png = card(i, title, text, 'Proteins: Protein Data Bank. Look inspired by iJEP Studio, Inside a Living Cell.' if last else None); d = float(subprocess.run([FF, '-i', f'{R}/movie/{i}.mp4'], capture_output=True, text=True).stderr.split('Duration: ')[1].split(',')[0].split(':')[-1]); t0 = 4.4 if i == 'open' else .5; out = f'{T}/{n:02d}.mp4'; fo = 1.0 if last else .25
    fl = f"[1:v]format=rgba,fade=t=in:st={t0}:d=0.5:alpha=1,fade=t=out:st={d - .75:.2f}:d=0.45:alpha=1[c];[0:v][c]overlay=0:0:format=auto,fade=t=in:st=0:d={'0.8' if n == 0 else '0.25'},fade=t=out:st={d - fo:.2f}:d={fo},format=yuv420p[v]"
    subprocess.run([FF, '-loglevel', 'error', '-y', '-i', f'{R}/movie/{i}.mp4', '-loop', '1', '-framerate', '24', '-t', f'{d:.3f}', '-i', png, '-filter_complex', fl, '-map', '[v]', '-t', f'{d:.3f}', '-r', '24', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-profile:v', 'high', '-g', '48', '-bf', '3', '-x264-params', 'aq-mode=3', out], check=True); seg.append(out); print(i, d, os.path.getsize(out) // 1000, 'kB', flush=True)
open(f'{T}/list.txt', 'w').write(''.join(f"file '{p}'\n" for p in seg)); F = f'{R}/movie/the_living_cell_film.mp4'
subprocess.run([FF, '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{T}/list.txt', '-c', 'copy', '-movflags', '+faststart', F], check=True)
subprocess.run([FF, '-loglevel', 'error', '-y', '-i', F, '-vf', 'scale=1920:1080:flags=lanczos', '-c:v', 'libx264', '-preset', 'slow', '-crf', '25', '-maxrate', '6M', '-bufsize', '12M', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', f'{R}/web/the_living_cell_film_1080p.mp4'], check=True)
print('film', os.path.getsize(F) / 1e6, 'MB;', os.path.getsize(f'{R}/web/the_living_cell_film_1080p.mp4') / 1e6, 'MB')
