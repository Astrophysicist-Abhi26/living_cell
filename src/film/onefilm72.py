# onefilm8.py [SHOT...] — joins the 4K shots into one film with title, captions, names with pointers and credits; with shot names it only makes those pieces
import sys, os, json, glob, subprocess; H_=os.path.expanduser('~/living_cell/'); sys.path.insert(0,H_+'py'); import numpy as np; from PIL import Image, ImageDraw, ImageFont, ImageFilter; from multiprocessing import Pool
X='/media/user/Elements/living_cell/film72/'; OUT=X+'film/'; os.makedirs(OUT,exist_ok=True); FF=glob.glob(H_+'py/imageio_ffmpeg/binaries/ffmpeg*')[0]; W,H,FPS=3840,2160,24; N='/usr/share/fonts/truetype/noto/NotoSans-'; TXT=json.load(open(H_+'f72/film_text.json')); ORDER=list(TXT); F=lambda s,b=False: ImageFont.truetype(N+('Bold.ttf' if b else 'Regular.ttf'),s); INK=(246,241,228); 
CREDITS=[('The Living Cell',None),('Molecules','Shapes from measured structures in the Protein Data Bank. The mix of proteins follows counts in HeLa cells (Itzhak et al. 2016, eLife)'),('Scale','Molecules, membranes and filaments are at true size. The layout is invented and the cell is smaller than a real one'),('Look','Inspired by iJEP Studio, Inside a Living Cell, and by Cellular Landscape, Evan Ingersoll and Gaël McGill, 2015'),('Slowed down','Motors step about a hundred times slower than in life, and molecules drift far more slowly than real diffusion'),('Made by','Abhishek Choudhary, with Claude. Rendered in Blender Cycles')]
sm=lambda x,a,b: (lambda t: t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def wrap(d,t,f,w):
    L,c=[],''
    for x in t.split():
        if d.textlength((c+' '+x).strip(),font=f)>w: L.append(c); c=x
        else: c=(c+' '+x).strip()
    return L+[c]
def glow(box,r=90,a=175,bl=90): s=Image.new('L',(W//4,H//4),0); ImageDraw.Draw(s).rounded_rectangle([v/4 for v in box],r/4,fill=a); s=s.filter(ImageFilter.GaussianBlur(bl/4)).resize((W,H),Image.BICUBIC); return Image.merge('RGBA',(*[Image.new('L',(W,H),v) for v in (6,7,12)],s))
def card(title,text):
    big,small=F(76,True),F(50); d=ImageDraw.Draw(Image.new('L',(8,8))); L=wrap(d,text,small,1900); y=H-140-66*len(L)-104; im=glow((W/2-1140,y-46,W/2+1140,H-90)); d=ImageDraw.Draw(im); d.text((W/2,y),title,font=big,fill=(*INK,255),anchor='ma',stroke_width=2,stroke_fill=(6,7,12,255)); y+=106
    for l in L: d.text((W/2,y),l,font=small,fill=(236,230,214,255),anchor='ma',stroke_width=1,stroke_fill=(6,7,12,255)); y+=66
    return im
def title():
    im=glow((60,150,2050,760),120,150,110); d=ImageDraw.Draw(im); d.text((190,300),'The Living Cell',font=F(168,True),fill=(*INK,255),anchor='lm',stroke_width=2,stroke_fill=(6,7,12,200)); 
    for k,l in enumerate(('A human cell, cut open,','down to its single molecules')): d.text((198,460+k*84),l,font=F(62),fill=(226,220,204,255),anchor='lm',stroke_width=1,stroke_fill=(6,7,12,200))
    return im
def credits():
    im=Image.new('RGBA',(W,H),(6,7,12,226)); d=ImageDraw.Draw(im); y=430; d.text((W/2,y),CREDITS[0][0],font=F(120,True),fill=(*INK,255),anchor='mm'); y+=230
    for a,b in CREDITS[1:]:
        L=wrap(d,b,F(50),2050); d.text((1010,y),a,font=F(50,True),fill=(242,193,78,255),anchor='rm')
        for l in L: d.text((1070,y),l,font=F(50),fill=(232,226,210,255),anchor='lm'); y+=68
        y+=44
    return im
def scaled(im,a):
    if a>=.999: return im
    x=np.asarray(im).copy(); x[...,3]=(x[...,3]*a).astype(np.uint8); return Image.fromarray(x,'RGBA')
def labels(rec,n):
    """for every name: smooth path of its anchor, place of its pill, and how visible it is in each frame"""
    f=F(42,True); d=ImageDraw.Draw(Image.new('L',(8,8))); out=[]; used=[]; t0=int(n*.30)
    for k,l in enumerate(rec['lab']):
        P=np.array([q if q else [np.nan]*2 for q in l['p']],float)[:n]; ok=~np.isnan(P[:,0])&(P[:,0]>.02)&(P[:,0]<.98)&(P[:,1]>.03)&(P[:,1]<.80); 
        if not ok.any(): continue
        i=np.arange(len(P)); P=np.stack([np.interp(i,i[ok],P[ok,c]) for c in (0,1)],1)*[W,H]; vis=np.zeros(n); lim=np.where(ok&(i>=(10 if l.get('e') else t0))&(i<n-14),1.,0.); v=0.
        for j in i: v=min(1,v+1/12) if lim[j] else max(0,v-1/9); vis[j]=v
        if vis.max()<.9: continue
        j=int(np.argmax(vis>.05)); w=d.textlength(l['t'],font=f)+108; h=84; s=-1 if P[j,0]<W/2 else 1; best=None
        for sx in (s,-s):
            for dy in (-150,150,-260,260,-370,370):
                x=P[j,0]+(170 if sx>0 else -170-w); y=P[j,1]+dy-h/2
                if x<70 or x+w>W-70 or y<90 or y+h>H-470: continue
                if any(x<u[0]+u[2]+30 and u[0]<x+w+30 and abs(y-u[1])<h+34 for u in used): continue
                best=(x,y); break
            if best: break
        if not best: best=(np.clip(P[j,0]+170*s-(w if s<0 else 0),70,W-70-w),np.clip(P[j,1]-190,90,H-560))
        used.append((*best,w)); off=np.array(best)-P[j]; Q=P+off; Q[:,0]=np.clip(Q[:,0],60,W-60-w); Q[:,1]=np.clip(Q[:,1],80,H-560); out.append(dict(t=l['t'],c=tuple(int(l['c'][a:a+2],16) for a in (1,3,5)),P=P,Q=Q,v=sm(vis,0,1),w=w,h=h))
    return out
def draw(im,L,j):
    f=F(42,True); S=2; ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    for l in L:
        a=float(l['v'][j]); 
        if a<.01: continue
        A=int(255*a); (px,py),(x,y),w,h=l['P'][j],l['Q'][j],l['w'],l['h']; ex=x if px<x+w/2 else x+w; ey=y+h/2; mx=ex+(-36 if px<x+w/2 else 36); 
        if x<px<x+w: ex=mx=np.clip(px,x+60,x+w-60); ey=y+h if py>y else y
        for wd,c in ((13,(6,7,12,int(120*a))),(7,(*l['c'],A))): d.line([(ex,ey),(mx,ey if ex!=mx else (ey+py)/2),(px,py)],fill=c,width=wd,joint='curve')
        d.ellipse((px-17,py-17,px+17,py+17),fill=(255,255,255,A)); d.ellipse((px-12,py-12,px+12,py+12),fill=(*l['c'],A)); d.rounded_rectangle((x,y,x+w,y+h),h/2,fill=(15,18,28,int(214*a)),outline=(255,255,255,int(110*a)),width=3); d.ellipse((x+32,y+h/2-11,x+54,y+h/2+11),fill=(*l['c'],A)); d.text((x+72,y+h/2-2),l['t'],font=f,fill=(255,255,255,A),anchor='lm')
    return Image.alpha_composite(im,ov) if im else ov
def piece(id_):
    rec=TXT[id_]; k=ORDER.index(id_); src=X+id_+'.mp4'; r=subprocess.run([FF,'-i',src],capture_output=True,text=True).stderr; dur=r.split('Duration: ')[1].split(',')[0].split(':'); n=int(round((int(dur[1])*60+float(dur[2]))*FPS)); first,last=k==0,k==len(ORDER)-1; hold=int(8.0*FPS) if last else 0; T0=4.9 if first else .5; C=card(rec['ch'],rec['x']); L=labels(rec,n); TI=title() if first else None; CR=credits() if last else None; total=n+hold; end=n-15
    out=OUT+f'{k:02d}_{id_}.mp4'; fo=.9 if last else .22; vf=f"[0:v]tpad=stop_mode=clone:stop_duration={hold/FPS:.3f}[b];[b][1:v]overlay=0:0:format=auto,fade=t=in:st=0:d={1.2 if first else .22},fade=t=out:st={total/FPS-fo:.3f}:d={fo},format=yuv420p[v]"
    p=subprocess.Popen([FF,'-loglevel','error','-y','-i',src,'-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-filter_complex',vf,'-map','[v]','-frames:v',str(total),'-r',str(FPS),'-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','medium','-crf','15','-maxrate','110M','-bufsize','220M','-profile:v','high','-g','48','-bf','3','-x264-params','aq-mode=3',out],stdin=subprocess.PIPE); blank=bytes(W*H*4); still=None; key=None
    for j in range(total):
        t=j/FPS; a=float(sm(t,T0,T0+.5)*(1-sm(t,end/FPS-.45,end/FPS))) if j<n else 0.; im=None
        if TI is not None and t<4.6: im=scaled(TI,float(sm(t,.9,1.9)*(1-sm(t,3.8,4.6))))
        if a>.004: im=scaled(C,a) if a<.999 else C
        if any(l['v'][j]>.01 for l in L) if j<n else False: im=draw(im,L,j)
        if CR is not None and j>=n-12: im=scaled(CR,float(sm(j,n-12,n+14)))
        p.stdin.write(im.tobytes() if im is not None else blank)
    p.stdin.close(); p.wait(); print(id_,n,'frames',os.path.getsize(out)//10**6,'MB',flush=True); return out
def join(P):
    open(OUT+'list.txt','w').write(''.join(f"file '{p}'\n" for p in P)); f=OUT+'The Living Cell 4K.mp4'; subprocess.run([FF,'-loglevel','error','-y','-f','concat','-safe','0','-i',OUT+'list.txt','-c','copy','-movflags','+faststart',f],check=True); g=OUT+'The Living Cell 1080p.mp4'; subprocess.run([FF,'-loglevel','error','-y','-i',f,'-vf','scale=1920:1080:flags=lanczos','-c:v','libx264','-preset','slow','-crf','23','-maxrate','9M','-bufsize','18M','-profile:v','high','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',g],check=True); print('film',os.path.getsize(f)/1e6,'MB; 1080p',os.path.getsize(g)/1e6,'MB')
if __name__=='__main__':
    want=sys.argv[1:] or ORDER
    with Pool(4) as p: P=p.map(piece,want,chunksize=1)
    if not sys.argv[1:]: join(P)
