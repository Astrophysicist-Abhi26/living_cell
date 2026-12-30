# grader.py SHOT N — grades the 4K frames as they come out of the renderer, then joins them into the shot's master film
import sys, os, time, glob, subprocess; HOME=os.path.expanduser('~/living_cell'); sys.path[:0]=[HOME+'/py',HOME]; from multiprocessing import Pool
S,N=sys.argv[1],int(sys.argv[2]); IN=f'/dev/shm/lc4k/{S}'; OUT=f'/media/user/Elements/living_cell/film4k/{S}'; os.makedirs(IN,exist_ok=True); os.makedirs(OUT,exist_ok=True); MA=f'/media/user/Elements/living_cell/film4k/{S}.mp4'
def one(p):
    from grade import load, grade; from PIL import Image; o=f"{OUT}/{os.path.basename(p)[:-4]}.jpg"
    try: Image.fromarray(grade(load(p))).save(o+'.tmp','JPEG',quality=95,subsampling=0); os.replace(o+'.tmp',o); os.remove(p); return o
    except Exception as e: return f'failed {p} {e}'
if __name__=='__main__':
    done=set(); t0=time.time()
    with Pool(5) as pool:
        wait=[]
        while len(glob.glob(OUT+'/*.jpg'))<N:
            for p in sorted(glob.glob(IN+'/*.exr')):
                if p.endswith('.tmp.exr') or p in done: continue
                done.add(p); wait.append(pool.apply_async(one,(p,)))
            for w in [w for w in wait if w.ready()]:
                r=w.get(); wait.remove(w)
                if r.startswith('failed'): print(r,flush=True); done.discard(r.split()[1])
            time.sleep(1.5)
    print('graded',N,round(time.time()-t0),'s',flush=True); FF=glob.glob(HOME+'/py/imageio_ffmpeg/binaries/ffmpeg*')[0]; r=subprocess.run([FF,'-loglevel','error','-y','-framerate','24','-start_number','0','-i',f'{OUT}/{S}_%04d.jpg','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','medium','-crf','11','-profile:v','high','-g','24','-bf','2',MA+'.tmp.mp4']); 
    if r.returncode==0: os.replace(MA+'.tmp.mp4',MA); print('master',os.path.getsize(MA)//10**6,'MB',flush=True)
