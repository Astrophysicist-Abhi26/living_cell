# finish.py clip dir out.mp4 — grades the rendered frames and writes the shot as H.264
import sys, os; sys.path.insert(0, os.path.expanduser('~/living_cell')); sys.path.insert(0, os.path.expanduser('~/living_cell/py'))
import glob, subprocess, numpy as np
from multiprocessing import Pool
from grade import load, grade
FF = glob.glob(os.path.expanduser('~/living_cell/py/imageio_ffmpeg/binaries/ffmpeg*'))[0]
def one(p): return grade(load(p)).tobytes()
if __name__ == '__main__':
    cid, d, out = sys.argv[1:4]; crf = sys.argv[4] if len(sys.argv) > 4 else '20'; f = sorted(p for p in glob.glob(f'{d}/{cid}_*.exr') if 'tmp' not in p); h, w = load(f[0]).shape[:2]; tmp = out + '.part.mp4'
    q = subprocess.Popen([FF, '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', '24', '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', crf, '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-g', '48', '-bf', '3', '-x264-params', 'aq-mode=3:deblock=-1,-1', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    with Pool(9) as pool:
        for b in pool.imap(one, f, chunksize=2): q.stdin.write(b)
    q.stdin.close(); assert q.wait() == 0; os.rename(tmp, out); print(cid, len(f), 'frames', w, h, round(os.path.getsize(out) / 1e6, 1), 'MB')
