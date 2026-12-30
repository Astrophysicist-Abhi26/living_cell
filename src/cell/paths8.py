# paths8.py — free lanes for the COPI vesicles: routes along the rims of the real Golgi stacks that keep clear of every membrane, vesicle, microtubule and ribosome
import numpy as np, json, heapq; from scipy.ndimage import distance_transform_edt as edt, label, gaussian_filter1d
Z=np.load('crowd_in.npz'); lab,h=Z['lab'],float(Z['h']); x0,y0,z0=float(Z['x0']),float(Z['y0']),float(Z['z0']); zc=z0+np.arange(lab.shape[2])*h; ks=np.where((zc>-46)&(zc<10))[0]; S=np.load('film_scene.npz'); keys=[str(k) for k in S['keys']]; M=np.load('film_mem.npz'); L=json.load(open('live8.json'))
free=np.isin(lab[:,:,ks],(1,17)).all(2); nx,ny=free.shape; gx=x0+(np.arange(nx)+.5)*h; gy=y0+(np.arange(ny)+.5)*h
def disc(x,y,r):
    i0,i1=int((x-r-x0)/h)-1,int((x+r-x0)/h)+2; j0,j1=int((y-r-y0)/h)-1,int((y+r-y0)/h)+2; i0,j0=max(i0,0),max(j0,0); s=np.s_[i0:min(i1,nx),j0:min(j1,ny)]; X,Y=np.meshgrid(gx[s[0]],gy[s[1]],indexing='ij'); free[s]&=~((X-x)**2+(Y-y)**2<r*r)
for b in M['bowls']:
    if b[2]>-46-b[3] and b[2]<10+b[3]: disc(b[0],b[1],b[3]+2)
big={'ribo':13,'tub':4.5,'clath':9,'copi':7,'vault':20,'gturc':15,'hsp60':9}; P,sid=S['P'],S['sid'].astype(int)
for k,r in big.items():
    m=(sid==keys.index(k))&(P[:,2]>-50)&(P[:,2]<14)
    for p in P[m]: disc(p[0],p[1],r)
T=np.load('film_tubes.npz'); q=(T['ra']>2.6)&(T['A'][:,2]>-46)&(T['A'][:,2]<14); [disc(a[0],a[1],5) for a in T['A'][q][::2]]; [disc(p[0],p[1],3.5) for p in P[(sid==keys.index('actin'))&(P[:,2]>-46)]]                              # filaments
clr=edt(free)*h; gol=np.isin(lab[:,:,ks[4:]],range(6,13)).any(2); dg=edt(~gol)*h; ok=(clr>32)&(dg<88)&(np.abs(gx)[:,None]<1940)&(np.abs(gy)[None]<1330); C,n=label(ok,np.ones((3,3))); print('lanes',n)
def geo(src,mask):
    D=np.full(mask.shape,np.inf); D[src]=0; prev={}; q=[(0.,src)]
    while q:
        d,(i,j)=heapq.heappop(q)
        if d>D[i,j]: continue
        for a in (-1,0,1):
            for b in (-1,0,1):
                if not(a or b): continue
                p,r=i+a,j+b
                if 0<=p<mask.shape[0] and 0<=r<mask.shape[1] and mask[p,r]:
                    e=d+np.hypot(a,b)*(1+max(0,46-clr[p,r])/10)
                    if e<D[p,r]: D[p,r]=e; prev[(p,r)]=(i,j); heapq.heappush(q,(e,(p,r)))
    return D,prev
out=[]
for c in range(1,n+1):
    m=C==c
    if m.sum()<60: continue
    a=tuple(np.argwhere(m)[0]); D,_=geo(a,m); b=tuple(np.unravel_index(np.where(np.isfinite(D),D,-1).argmax(),D.shape)); D,pv=geo(b,m); e=tuple(np.unravel_index(np.where(np.isfinite(D),D,-1).argmax(),D.shape)); path=[e]
    while path[-1]!=b: path.append(pv[path[-1]])
    p=np.array([[gx[i],gy[j]] for i,j in path]); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    if l[-1]<150: continue
    if l[-1]>430: s=(l[-1]-430)/2; p=p[(l>s)&(l<l[-1]-s)]
    p=np.c_[gaussian_filter1d(p[:,0],3,mode='nearest'),gaussian_filter1d(p[:,1],3,mode='nearest')]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; t=np.linspace(0,l[-1],24); p=np.c_[np.interp(t,l,p[:,0]),np.interp(t,l,p[:,1])]; ii=np.clip(((p[:,0]-x0)/h).astype(int),0,nx-1); jj=np.clip(((p[:,1]-y0)/h).astype(int),0,ny-1); out.append((float(clr[ii,jj].min()),float(l[-1]),p.round(1).tolist()))
out.sort(key=lambda q:-q[1]); print([(round(a),round(b),[round(v) for v in p[12]]) for a,b,p in out]); json.dump([p for a,b,p in out if a>27][:12],open('copi8.json','w'))
from PIL import Image,ImageDraw
import os; im=Image.open('/tmp/e1.jpg') if os.path.exists('/tmp/e1.jpg') else Image.new('RGB',(1920,1080)); im=im.convert('RGB').resize((2880,1620)); d=ImageDraw.Draw(im); K=2787/1620
for i,(a,b,p) in enumerate(out): d.line([(1440+x/K,810-y/K) for x,y in p],fill=(0,255,255) if a>27 else (255,0,0),width=4); d.text((1440+p[0][0]/K,810-p[0][1]/K),str(i),fill=(255,255,255))
im.save('/tmp/plan2.jpg',quality=85)
L['copi']=json.load(open('copi8.json')); json.dump(L,open('live8.json','w'))
