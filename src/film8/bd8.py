# bd8.py CLIP... — the crowd of a shot in motion: every molecule jostles, none overlaps, and all give way to the machines that move among them
import numpy as np, json, os, sys, time, math, torch; sys.path.insert(0,os.path.expanduser('~/living_cell/real')); from scipy.ndimage import gaussian_filter1d; from scipy.spatial import cKDTree; from balls import load; from phys import *
R=os.path.expanduser('~/living_cell/real/'); OUT='/media/user/Elements/living_cell/motion/'; os.makedirs(OUT,exist_ok=True); T0=time.time(); log=lambda *a: print(f'{time.time()-T0:6.1f}s',*a,flush=True); TAN=math.tan(math.radians(15)); FPS=24
def camframe(v): x,y,z,D,t,a=v; t=max(t,.0016); st,ct,sa,ca=math.sin(t),math.cos(t),math.sin(a),math.cos(a); off=np.array([st*sa,-st*ca,ct]); r=np.array([ca,sa,0.]); f=-off; return np.array([x,y,z])+off*D,r,np.cross(r,f),f
def seen(P,F,m,far=1e9):
    k=np.zeros(len(P),bool)
    for C,r,u,f in F: d=P-C; z=d@f; k|=(np.abs(d@r)<z*TAN*16/9+m)&(np.abs(d@u)<z*TAN+m)&(z>0)&(z<far)
    return k
def qrot(q,v): u=q[:,:3]; t=2*np.cross(u,v); return v+q[:,3:]*t+np.cross(u,t)
def fib(n): i=np.arange(n)+.5; ph=np.arccos(1-2*i/n); th=math.pi*(1+5**.5)*i; return np.c_[np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)]
def run(cid,FXR):
    J=json.load(open(f'{R}clips/{cid}.json')); a=np.fromfile(f'{R}clips/{cid}.bin',np.float32); nm,nt=sum(J['cm']),sum(J['ct']); M=a[:nm*12].reshape(-1,12); Tt=a[nm*12:(nm+nt)*12].reshape(-1,12); B=a[(nm+nt)*12:].reshape(-1,7); om,ot,ob=[np.r_[0,np.cumsum(J[k])] for k in ('cm','ct','cb')]; N=J['n']; keys=J['keys']; V=np.array(J['views']); Dm=float(np.median(V[:,3])); F=[camframe(V[i]) for i in np.unique(np.linspace(0,N-1,15).round().astype(int))]; W=np.load(R+'crowd_r.npz'); P=W['P']; far=Dm*4+700; vis=seen(P,F,26.,far); mv=vis&(P[:,2]>-60); st=~mv&seen(P,F,48.,far+60); log(cid,'D',round(Dm),'frames',N,'movers',int(mv.sum()),'still neighbours',int(st.sum()))
    sid=W['sid'].astype(int); use=sorted(set(sid[mv])|set(sid[st])); mk=sorted({int(i) for i in np.unique(M[:,0]) if keys[int(i)] not in('dot','atpm')}); BL=load([keys[i] for i in use]+[keys[i] for i in mk]); 
    def balls_of(ids,P_,Q_,S_=None):
        X,Rr=[],[]
        for i in np.unique(ids):
            if keys[i] in('dot','atpm'): continue
            c,r,_=BL[keys[i]]; m=ids==i; n=int(m.sum()); sc=np.ones(n) if S_ is None else S_[m]; X.append(np.repeat(P_[m],len(c),0)+qrot(np.repeat(Q_[m],len(c),0),np.tile(c,(n,1))*np.repeat(sc,len(c))[:,None])); Rr.append(np.tile(r,n)*np.repeat(sc,len(c)))
        return (np.concatenate(X),np.concatenate(Rr)) if X else (np.zeros((0,3)),np.zeros(0))
    FX,FR=FXR; k=seen(FX,F,30.,far+30); FX,FR=FX[k],FR[k]; X2,R2=balls_of(sid[st],P[st],W['Q'][st]); FX=np.r_[FX,X2].astype(np.float32); FR=np.r_[FR,R2].astype(np.float32); SPH=fib(260)
    def machine(f):
        m=M[om[f]:om[f+1]]; X,Rr=balls_of(m[:,0].astype(int),m[:,1:4],m[:,4:8],m[:,8]) if len(m) else (np.zeros((0,3)),np.zeros(0)); X,Rr=[X],[Rr]; t=Tt[ot[f]:ot[f+1]]
        if len(t): A,E,ra=t[:,:3],t[:,3:6],t[:,6]; L=np.linalg.norm(E-A,axis=1); n=np.maximum(1,np.ceil(L/1.4)).astype(int); i=np.repeat(np.arange(len(A)),n); u=(np.arange(len(i))-np.repeat(np.cumsum(n)-n,n)+.5)/n[i]; X.append(A[i]*(1-u[:,None])+E[i]*u[:,None]); Rr.append(ra[i]+.1)
        for b in B[ob[f]:ob[f+1]]: r=b[3]; X.append(b[:3]+SPH*(r-2.4)); Rr.append(np.full(len(SPH),3.0))
        p=J['pit'][f]
        if p[1]>.5 and p[0]>-22: c=np.array([p[7],p[8],p[2]])+np.array([p[4],p[5],0.])*(-.31-p[0]); X.append(c+SPH*26.6); Rr.append(np.full(len(SPH),3.0))
        return np.concatenate(X).astype(np.float32),np.concatenate(Rr).astype(np.float32)
    MX,MR=machine(0); ids=sid[mv]; Pm,Qm,CO=P[mv],W['Q'][mv],W['CO'][mv]; 
    if len(MX):                                                                                           # room for the machines where they stand at the start
        cnt=np.array([len(BL[keys[i]][0]) for i in range(len(keys)) if False]) if False else None; drop=np.zeros(len(ids),bool); tr=cKDTree(MX)
        for i in np.unique(ids): c,r,_=BL[keys[i]]; m=np.where(ids==i)[0]; n=len(m); X=np.repeat(Pm[m],len(c),0)+qrot(np.repeat(Qm[m],len(c),0),np.tile(c,(n,1))); rr=np.tile(r,n); d,j=tr.query(X,distance_upper_bound=9.); h=np.isfinite(d)&(d<rr+np.where(np.isfinite(d),MR[np.minimum(j,len(MR)-1)],0)-1.0); drop[m]=h.reshape(n,-1).any(1)
        log('making room: out',int(drop.sum())); q=np.where(mv)[0][~drop]; mv=np.zeros_like(mv); mv[q]=True; ids=sid[mv]; Pm,Qm,CO=P[mv],W['Q'][mv],W['CO'][mv]
    lib=[keys[i] for i in use]; X=Crowd(BL,lib,np.searchsorted(use,ids),Pm,Qm,CO.astype(np.int64),Walls(np.load(R+'crowd_in.npz')),(np.r_[FX,MX],np.r_[FR,MR]),zbot=-200.); n=X.n; Z=np.load(R+'relief.npz'); zt=torch.tensor(Z['zt'],device='cuda'); x0,y0,h=float(Z['x0']),float(Z['y0']),float(Z['h'])
    def top(): i=((X.P[:,0]-x0)/h-.5).round().long().clamp(0,zt.shape[0]-1); j=((X.P[:,1]-y0)/h-.5).round().long().clamp(0,zt.shape[1]-1); return zt[i,j]
    zz=(X.P[X.sb]+rot(X.Q[X.sb],X.sc))[:,2]; hi=torch.full((n,),-1e9,device='cuda').scatter_reduce_(0,X.sb,zz,'amax'); slack=(hi-top()).clamp_min(0)+.2; req=X.req; vr=min(max(.024*Dm,2.6),15.); sv=(vr*(2.6/req.clamp_min(1.2))**.7).clamp(.6,vr*1.25)[:,None]*torch.tensor([1.,1.,.6],device='cuda'); sw=(sv[:,:1]/req[:,None]*.9).clamp(.02,1.3); tau=.55; al=math.exp(-1/FPS/tau); be=math.sqrt(1-al*al); g=torch.Generator(device='cuda'); g.manual_seed(5); v=sv*torch.randn((n,3),device='cuda',generator=g); w=sw*torch.randn((n,3),device='cuda',generator=g); PO=np.zeros((N,n,3),np.float32); QO=np.zeros((N,n,4),np.float32); log('molecules in motion',n,'balls',len(X.sb),'speed',round(vr,1),'nm/s'); WARM=30; ovs=[]
    for f in range(-WARM,N):
        if f>0: MX,MR=machine(f); X.set_fixed(np.r_[FX,MX],np.r_[FR,MR])
        v=al*v+be*sv*torch.randn((n,3),device='cuda',generator=g); w=al*w+be*sw*torch.randn((n,3),device='cuda',generator=g); X.P=X.P+v/FPS; X.Q=qmul(qexp(w/FPS),X.Q); X.zt=(top()+slack)[X.sb]
        for _ in range(3 if Dm<420 else 2): o,t=X.step(gain=.75,maxd=1.3)
        if f>=0: PO[f]=X.P.cpu().numpy(); QO[f]=X.Q.cpu().numpy(); ovs.append(o)
    log('mean overlap per ball',round(float(np.mean(ovs)),4),'nm; largest step',round(float(np.abs(np.diff(PO,axis=0)).max()),2),'nm'); 
    for i in range(0,n,40000):
        s=np.s_[:,i:i+40000]; PO[s]=gaussian_filter1d(PO[s],1.5,axis=0,mode='nearest'); q=QO[s]; sg=np.sign((q[1:]*q[:-1]).sum(2)); sg[sg==0]=1; q[1:]*=np.cumprod(sg,0)[...,None]; q=gaussian_filter1d(q,1.5,axis=0,mode='nearest'); QO[s]=q/np.linalg.norm(q,axis=2)[...,None]
    c0=np.round(PO[0].mean(0)); sc=32. if np.abs(PO-c0).max()<1000 else 12.; np.save(f'{OUT}{cid}_P.npy',np.round((PO-c0)*sc).astype(np.int16)); np.save(f'{OUT}{cid}_Q.npy',np.round(QO*32000).astype(np.int16)); np.savez(f'{OUT}{cid}.npz',idx=np.where(mv)[0],still=np.where(vis&~mv&(P[:,2]<=-60))[0],c0=c0,scale=sc); st_=np.linalg.norm(np.diff(PO,axis=0),axis=2); log(cid,'saved',round(PO.nbytes/2e6+QO.nbytes/2e6),'MB; median speed',round(float(np.median(st_))*FPS,2),'nm/s; 99.9% step',round(float(np.percentile(st_,99.9)),2),'nm; GPU',round(torch.cuda.max_memory_allocated()/1e9,1)); torch.cuda.empty_cache()
if __name__=='__main__':
    from crowd8 import fixed_balls; FXR=fixed_balls(); log('fixed',len(FXR[0]))
    for c in sys.argv[1:]: run(c,FXR)
