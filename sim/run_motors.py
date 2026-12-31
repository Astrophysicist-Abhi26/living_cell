
import sys, time, json; sys.path.insert(0,'/home/claude/living_cell/sim')
import numpy as np, pandas as pd, motors as m
t0=time.time(); R=[]
for N in (1,2,3,4):
    n={1:40000,2:20000,3:8000,4:2000}[N]; x,t=m.runs(N,n,N); ex=m.V/(N*m.PI)*((1+m.PI/m.EPS)**N-1); R.append(dict(N=N,run=x.mean(),se=x.std()/n**.5,exact=ex,rel=x.mean()/ex-1,speed=x.sum()/t.sum())); print(R[-1],round(time.time()-t0),flush=True)
pd.DataFrame(R).to_csv('/home/claude/results/step3_runs.csv',index=False)
nmt=int(round(6.181163558086483e-06*1731.39e9/1e3/(8.9))); print('microtubules',nmt)   # total length in um over one cell radius
dirs=m.fib(nmt)
for D,h in ((1.0,.2),(1.0,.1)):
    o,_=m.travel(D,.02,0,dirs,5.,4.5,8.9,20000,5,1e9,h); print('diffusion check',D,h,o.mean(),o.std()/141.4,m.exact(D,5.,4.5,8.9),round(time.time()-t0),flush=True)
KT=4.2821; eta=.69
def lsdv(d): r=d/2; q=(4.6/20)**2+(4.6/r)**2; return KT/(6*np.pi*eta*r)*1e3/(1.3*np.exp(q**(-.57/2)))
ves=lambda d: .22*36/d
S=[]
for law,f in (('probe',lsdv),('vesicle',ves)):
    for d in (5,10,20,36,60,100,200,300,500,1000):
        if law=='vesicle' and d<20: continue
        D=f(d); a=d/2000; ex=m.exact(D,5.,4.5,8.9)
        for N in (1,3):
            o,w=m.travel(D,a,N,dirs,5.,4.5,8.9,300,7+N,1e5,.1); S.append(dict(law=law,d=d,D=D,N=N,motor=o.mean(),se=o.std()/300**.5,diffusion=ex,walk=w.mean())); print(S[-1],round(time.time()-t0),flush=True)
        pd.DataFrame(S).to_csv('/home/claude/results/step3_travel.csv',index=False)
