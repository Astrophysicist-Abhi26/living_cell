
"""Collects the runs of bd.c: D/D0 per size class, extrapolated to zero time step."""
import numpy as np, glob, re, pandas as pd
fit=lambda p:1-2*p+1.272*p**2-1.951*p**3
def ratio(rows,cl,nb=10):
    s=[r[np.isin(r[:,0],cl)] for r in rows]; s=np.vstack(s)
    if len(s)<nb: return np.nan,np.nan,len(s)
    A,B=s[:,3],s[:,4]; R=A.sum()/B.sum(); k=np.arange(len(s))%nb; j=np.array([(A.sum()-A[k==i].sum())/(B.sum()-B[k==i].sum()) for i in range(nb)]); return R,np.sqrt((nb-1)/nb*((j-j.mean())**2).sum()),len(s)
def load(d,pat):
    out=[]
    for f in sorted(glob.glob(f'{d}/{pat}')):
        h=open(f).readline(); assert 'overlaps 0' in h,(f,h); out.append(np.loadtxt(f))
    return out
def ext(fine,coarse): return 2*fine[0]-coarse[0],np.hypot(2*fine[1],coarse[1])
def mono(d):
    T=[]
    for p in ('0.05','0.10','0.20','0.30'):
        a=ratio(load(d,f'mono_{p}_0.025_*.out'),[0]); b=ratio(load(d,f'mono_{p}_0.0125_*.out'),[0]); v,e=ext(b,a); T.append((float(p),a[0],b[0],v,e,fit(float(p)),v-fit(float(p))))
    return pd.DataFrame(T,columns='phi step025 step0125 D err published diff'.split())
CL={1:'GFP x1',2:'GFP x2',3:'GFP x3',4:'GFP x4',5:'GFP x5',10:'<20 kDa',11:'20-40',12:'40-80',13:'80-160',14:'>160',20:'ribosome'}
def hela(d):
    T=[]
    for v in 'AB':
        for p in ('P','PR','PRF'):
            a_=load(d,f'hela_{v}_{p}_0.05_*.out'); b_=load(d,f'hela_{v}_{p}_0.025_*.out')
            if not b_: continue
            for c,n in CL.items():
                a=ratio(a_,[c]); b=ratio(b_,[c])
                if a[2]==0: continue
                x,e=ext(b,a); T.append((v,p,c,n,a[2]+b[2],a[0],b[0],b[1],x,e,len(b_)))
    return pd.DataFrame(T,columns='variant parts cls name n step05 step025 err025 D err runs'.split())
