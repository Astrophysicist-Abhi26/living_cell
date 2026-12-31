"""Packs the computed motion for the page: moves from each molecule's place in the scene, in quarter nanometres, frame by frame."""
import numpy as np, json, base64, gzip, sys
Z=np.load('out/cellmotion.npz'); G=np.load('page.npz'); P=G['P']; F=Z['F']; p=np.round(Z['P0']*16).astype(np.int64); key=lambda a: (a[:,0].astype(np.int64)+40000)*(1<<40)+(a[:,1].astype(np.int64)+40000)*(1<<20)+(a[:,2].astype(np.int64)+40000)
kp=key(P.astype(np.int64)); o=np.argsort(kp); kq=key(p); j=np.searchsorted(kp[o],kq); ok=(j<len(kp))&(kp[o][np.minimum(j,len(kp)-1)]==kq); print('found on the page',ok.sum(),'of',len(ok))
ids=o[np.minimum(j,len(kp)-1)]; q=np.round(F*4).astype(int); ok&=np.abs(q).max((0,2))<=126; free=np.isin(G['I'][ids][:,2],[0,1,2]); ok&=free
s=np.argsort(ids[ok]); ids=ids[ok][s]; q=q[:,ok][:,s]; assert len(np.unique(ids))==len(ids); nf=int(sys.argv[1]) if len(sys.argv)>1 else len(q); q=q[:nf]
u=(q+128).astype(np.uint8); d=np.concatenate([u[:1],np.diff(u.astype(np.int16),axis=0).astype(np.uint8)]); raw=d.transpose(0,2,1).tobytes(); g=np.diff(ids,prepend=-1); gb=np.r_[(g&255).astype(np.uint8),(g>>8).astype(np.uint8)].tobytes(); z=lambda b: base64.b64encode(gzip.compress(b,9)).decode()
far=float(np.linalg.norm(q/4,axis=2).max()); J=dict(n=len(ids),f=nf,far=round(far,1),frame_ns=float(Z['dt_frame'])*1000,ids=z(gb),d=z(raw)); json.dump(J,open('out/motion.json','w'),separators=(',',':')); import os; print(len(ids),'movers, frames',nf,'far',far,'MB',os.path.getsize('out/motion.json')/1e6)
