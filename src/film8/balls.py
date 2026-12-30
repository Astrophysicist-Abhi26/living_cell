# balls.py — each molecule as a rigid cluster of balls (about one per 12 kDa) that fill the volume of the real structure
import numpy as np, os, glob, sys
R=os.path.expanduser('~/living_cell'); CF=f'{R}/real/balls.npz'
def model(key,cap=96,per=12.):
    d=np.load(f'{R}/atoms/{key}.npz'); X=d['X'].astype(np.float32)*.004; m=len(X)*14.2e-3; K=int(np.clip(round(m/per),1,cap)); rg=np.random.default_rng(1); S=X[rg.permutation(len(X))[:min(len(X),6000)]]
    if K==1: C=X.mean(0)[None]; L=np.zeros(len(S),int)
    else:
        C=S[[0]]
        for _ in range(K-1): D=((S[:,None]-C[None])**2).sum(2).min(1) if len(C)<2 else np.minimum(D,((S-C[-1])**2).sum(1)); C=np.r_[C,S[[D.argmax()]]]      # farthest points, then k-means
        for _ in range(12): L=((S[:,None]-C[None])**2).sum(2).argmin(1); C=np.stack([S[L==k].mean(0) if (L==k).any() else C[k] for k in range(K)])
    n=np.maximum(np.bincount(L,minlength=K),1)/len(S)*m; r=np.cbrt(3*n*1.21*1.12/(4*np.pi)); return C.astype(np.float32),r.astype(np.float32),m
def load(keys):
    Z=dict(np.load(CF)) if os.path.exists(CF) else {}; new=[k for k in keys if k+'_c' not in Z]
    if new:
        from multiprocessing import Pool
        with Pool(16) as p: out=p.map(model,new)
        for k,(c,r,m) in zip(new,out): Z[k+'_c'],Z[k+'_r'],Z[k+'_m']=c,r,np.float32(m)
        np.savez(CF,**Z)
    return {k:(Z[k+'_c'],Z[k+'_r'],float(Z[k+'_m'])) for k in keys}
