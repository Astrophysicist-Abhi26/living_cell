# skin8.py — the outer surface of the lower half of the cell as a light mesh for the live page, with a number per corner that says how much it bulges
import sys, os, re, types; HOME=os.path.expanduser('~/living_cell/'); sys.path[:0]=[HOME+'py',HOME+'real']; import numpy as np, fast_simplification as fs; from scipy.spatial import cKDTree
src=open(HOME+'real/wide8.py').read(); g={'np':np}; exec(src[src.index('def clip(v,f,sg):'):src.index('def skin():')],g); clip=g['clip']
d=np.load(HOME+'real/cell_mesh9.npz'); v,f=d['v'],d['f']; q=f[::97]; vol=np.einsum('ij,ij->i',v[q[:,0]],np.cross(v[q[:,1]],v[q[:,2]])).sum(); f=f[:,::-1] if vol<0 else f; a,b=clip(v,f,1)
Zm=np.load(HOME+'real/mem16.npz'); hm=float(Zm['h']); kz=int(round(-float(Zm['z0'])/hm)); fm=Zm['pm'][:,:,kz-1].astype(np.float32)+Zm['pm'][:,:,kz]; xm=float(Zm['x0'])+(np.arange(fm.shape[0])+.5)*hm; ym=float(Zm['y0'])+(np.argmax(np.diff(np.sign(fm),axis=1)!=0,1)+1.)*hm; c=a[b].mean(1); q=(np.abs(c[:,0])<2010)&(c[:,1]<1410)&(c[:,1]>np.interp(c[:,0],xm,ym)-9.)&(c[:,2]>-72); b=b[~q]
def norms(v,f): n=np.zeros_like(v); t=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); [np.add.at(n,f[:,k],t) for k in range(3)]; return n/np.maximum(np.linalg.norm(n,axis=1),1e-6)[:,None]
n=norms(a,b); e=np.concatenate([b[:,[0,1]],b[:,[1,2]],b[:,[2,0]]]); cu=np.zeros(len(a)); cn=np.zeros(len(a)); w=a[e[:,1]]-a[e[:,0]]; l=np.linalg.norm(w,axis=1)+1e-6; s=-(w*n[e[:,0]]).sum(1)/l; np.add.at(cu,e[:,0],s); np.add.at(cn,e[:,0],1); cu/=np.maximum(cn,1)
for _ in range(6): m=np.zeros(len(a)); np.add.at(m,e[:,0],cu[e[:,1]]); cu=.5*cu+.5*m/np.maximum(cn,1)
print('mesh',len(b),'curvature',np.percentile(cu,[1,10,50,90,99]).round(3)); T=int(sys.argv[1]) if len(sys.argv)>1 else 170000; V,F=a.astype(np.float32),b.astype(np.int32)
for _ in range(8):
    if len(F)<T*1.05: break
    m0=len(F); V,F=fs.simplify(V,F,target_reduction=1-max(T/len(F),.35),agg=8); V,F=np.asarray(V,np.float32),np.asarray(F,np.int32); K_,ix,inv=np.unique(np.round(V*4).astype(np.int64),axis=0,return_index=True,return_inverse=True); V=V[ix]; F=inv.ravel()[F].astype(np.int32); F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])]; print('  pass',m0,'->',len(F),flush=True)
    if len(F)>m0*.97: break
i=cKDTree(a).query(V)[1]; N=norms(np.asarray(V,np.float32),np.asarray(F)); lo,hi=np.percentile(cu,[50,97]); k=np.clip((cu[i]-lo)/(hi-lo),-1,1.5); u=np.unique(F); print('light mesh',len(V),len(F)); np.savez(HOME+'real/web/skin.npz',v=np.asarray(V,np.float32),f=np.asarray(F,np.int32),n=N.astype(np.float32),k=k.astype(np.float32))
