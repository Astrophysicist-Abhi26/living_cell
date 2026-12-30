# match8.py — compares the molecules around the window with the window itself, compartment by compartment, and writes colour gains
import sys, os, json; sys.path.insert(0,os.path.expanduser('~/living_cell/py')); import numpy as np, OpenEXR; from scipy import ndimage as nd
FA='/media/user/Elements/living_cell/face/'; Z=np.load(FA+'comp.npz'); comp,band=Z['comp'],Z['band']; x0,y0,h=float(Z['x0']),float(Z['y0']),4.
with OpenEXR.File(sys.argv[1]) as f: ch=f.channels(); a=np.array(ch['RGB'].pixels if 'RGB' in ch else np.stack([ch[c].pixels for c in 'RGB'],-1),np.float32)[...,:3]
H,W=a.shape[:2]; D=8600.; s=2*D*np.tan(np.radians(15))/H; X=(np.arange(W)+.5-W/2)*s; Y=250-(np.arange(H)+.5-H/2)*s; i=((X-x0)/h).astype(int); j=((Y-y0)/h).astype(int); q=comp.copy(); q[Z['chrom']]=31; q[Z['nlo']]=30; q[band]=40; ok=(nd.maximum_filter(q,3)==nd.minimum_filter(q,3))|(q==40); q=np.where(ok,q,255); m=q[np.clip(i,0,q.shape[0]-1)][:,np.clip(j,0,q.shape[1]-1)].T; C=np.load(os.path.expanduser('~/living_cell/real/crowd_in.npz')); lb=C['lab']; zc=float(C['z0'])+np.arange(lb.shape[2])*4.; k0=int(np.abs(zc+4).argmin()); w=lb[:,:,k0].astype(int); w[(w==2)&(C['chrom'][:,:,k0]>120)]=31; w[w==17]=1; ok=(nd.maximum_filter(w,3)==nd.minimum_filter(w,3)); w=np.where(ok&(w>0)&(w!=16),w,255); i2=np.clip(((X-float(C['x0']))/4).astype(int),0,w.shape[0]-1); j2=np.clip(((Y-float(C['y0']))/4).astype(int),0,w.shape[1]-1); mw=w[i2][:,j2].T
inw=(np.abs(X)[None]<1960)&(np.abs(Y)[:,None]<1350); far=(np.abs(X)[None]>2060)|(np.abs(Y)[:,None]>1450); near=(np.abs(X)[None]<4300)&(np.abs(Y)[:,None]<2600); fn=FA+'target.json'; G=json.load(open(fn)) if os.path.exists(fn) else {}; MU=json.load(open(FA+'mean.json'))
def tm(p,k=1): p=p[np.argsort(p.sum(1))]; n=len(p); return p[n//20:n*6//10].mean(0) if k==2 else p[n//12:n-n//12].mean(0)       # nucleoplasm: only the darker pixels, between the nucleosomes
for k in sorted(set(m.ravel().tolist())&{1,2,3,13,40}):
    u,v=((mw==k) if k!=40 else (m==k))&inw,(m==k)&far&near
    if u.sum()<150 or v.sum()<150: continue
    A,B=tm(a[u],k),tm(a[v],k); g=np.clip(A/np.maximum(B,1e-4),.4,2.5); old=np.array(G.get(str(k),MU[str(k)])); new=np.clip(old*g**.95,.004,1.); G[str(k)]=new.round(4).tolist(); print(k,int(u.sum()),int(v.sum()),'window',A.round(3),'around',B.round(3),'colour',new.round(3))
if '40' in G: pass
json.dump(G,open(fn,'w'))
