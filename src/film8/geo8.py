# geo8.py — render geometry of the real membranes: solid walls, every lipid head on both leaflets, the cut edge with its lipid tails, vesicles, strands (nm)
import numpy as np, torch, os, sys, time, math; from multiprocessing import Pool; from skimage import measure
R=os.path.expanduser('~/living_cell/real/'); G=R+'geo8'; os.makedirs(G,exist_ok=True); HT=3.2; T0=time.time(); log=lambda *a: print(f'{time.time()-T0:6.1f}s',*a,flush=True); rg=np.random.default_rng(1); Z=np.load(R+'mem16.npz'); x0,y0,z0,h=[float(Z[k]) for k in ('x0','y0','z0','h')]; NAMES=['pm','ne','er','gol','om','im','body']; DEEP=float(os.environ.get('DEEP',-58))
def save(n,**k): np.savez(f'{G}/{n}.npz',**k); log(n,{a:getattr(b,'shape',b) for a,b in k.items()})
def field(n): return Z[n].astype(np.float32)/50.
class Fld:
    """smooth (cubic) reading of a distance field on the GPU"""
    def __init__(s,a): s.a=torch.tensor(a,device='cuda'); s.n=a.shape
    def at(s,P):
        g=torch.stack([(P[:,0]-x0)/h-.5,(P[:,1]-y0)/h-.5,(P[:,2]-z0)/h],1); i=g.floor(); f=g-i; i=i.long(); w=lambda t:(((1-t)**3)/6,(3*t**3-6*t**2+4)/6,(-3*t**3+3*t**2+3*t+1)/6,t**3/6); W=[w(f[:,k]) for k in range(3)]; v=0.
        for a in range(4):
            ia=(i[:,0]+a-1).clamp(0,s.n[0]-1)
            for b in range(4):
                ib=(i[:,1]+b-1).clamp(0,s.n[1]-1); wab=W[0][a]*W[1][b]
                for c in range(4): v=v+wab*W[2][c]*s.a[ia,ib,(i[:,2]+c-1).clamp(0,s.n[2]-1)]
        return v
    def grad(s,P,e=2.): E=torch.eye(3,device='cuda')*e; g=torch.stack([s.at(P+E[k])-s.at(P-E[k]) for k in range(3)],1)/(2*e); return g
    def onto(s,P,lv,it=3):
        for _ in range(it): g=s.grad(P); P=P-g*((s.at(P)-lv)/(g*g).sum(1).clamp_min(.25))[:,None].clamp(-3,3)
        return P
def mc(a):
    f,lv,i0,i1=a; sub=f; v,t,_,_=measure.marching_cubes(sub,lv); return v+[i0,0,0],t
def mesh_of(f,lv,zlo,zhi):
    """triangles of the surface f = lv between two depths, cut in slabs for speed"""
    k1=int(round((zhi-z0)/h)); 
    if f.min()>lv or f.max()<lv: return np.zeros((0,3)),np.zeros((0,3),int)
    jobs=[(f[i:min(i+121,f.shape[0])],lv,i,0) for i in range(0,f.shape[0]-1,120) if f[i:i+121].min()<lv<f[i:i+121].max()]
    with Pool(12) as p: out=p.map(mc,jobs)
    V,T,n=[],[],0
    for v,t in out: V.append(v); T.append(t+n); n+=len(v)
    v=np.concatenate(V); t=np.concatenate(T); v=np.c_[x0+(v[:,0]+.5)*h,y0+(v[:,1]+.5)*h,z0+v[:,2]*h]; return v,t
def spread(P,N,F_,lv,r0=.90,its=7):
    """even out the lipid heads: neighbours closer than r0 push each other apart along the surface"""
    P=P.clone()
    for it in range(its):
        c=r0*1.02; o=P.min(0)[0]-c; g=((P-o)/c).long(); nn=g.max(0)[0]+2; key=(g[:,0]*nn[1]+g[:,1])*nn[2]+g[:,2]; so=torch.argsort(key); ks=key[so]; Ps=P[so]; D=torch.zeros_like(Ps)
        for a in (-1,0,1):
            for b in (-1,0,1):
                for e in (-1,0,1):
                    kk=ks+(a*nn[1]+b)*nn[2]+e; s0=torch.searchsorted(ks,kk); 
                    for q in range(3):
                        j=(s0+q).clamp(max=len(ks)-1); ok=(ks[j]==kk)&(j!=torch.arange(len(ks),device='cuda')); v=Ps-Ps[j]; l=v.norm(dim=1); ok&=l<r0; D+=torch.where(ok[:,None],v/(l[:,None]+1e-4)*(r0-l[:,None]),torch.zeros_like(v))
        d=torch.zeros_like(D); d[so]=D; d-=(d*N).sum(1,keepdim=True)*N; P=P+(d*.42).clamp(-.35,.35)
    return F_.onto(P,lv,2)
def walls():
    V,T,nv,HD=[],[],0,[]
    for n in NAMES:
        a=field(n); F_=Fld(a)
        for sg in (1,-1):
            lv=sg*(HT-.95); v,t=mesh_of(a,lv,-110,0); 
            if not len(v): continue
            P=torch.tensor(v,device='cuda',dtype=torch.float32); P=torch.cat([F_.onto(q,lv,2) for q in P.split(2000000)]); 
            v=P.cpu().numpy(); c=v[t]; z=c[:,:,2]; t=t[(z.min(1)<-.6)&(z.min(1)>-112)]; v2=v.copy(); v2[:,2]=np.minimum(v2[:,2],-.8); t=t if sg<0 else t[:,::-1]; V.append(v2); T.append(t+nv); nv+=len(v2)
            q=(v[t][:,:,2].min(1)>DEEP-4)&(v[t][:,:,2].max(1)<3); tt=t[q]; A=v[tt]; ar=np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1)/2; N=int(ar.sum()*1.50); cum=np.cumsum(ar); i=np.searchsorted(cum,rg.random(N)*cum[-1]).clip(0,len(tt)-1); u=rg.random((N,2)); fl=u.sum(1)>1; u[fl]=1-u[fl]; w=np.c_[1-u.sum(1),u]; P=torch.tensor((A[i]*w[...,None]).sum(1),device='cuda',dtype=torch.float32); lh=sg*(HT-.46); out=[]
            order=torch.argsort(P[:,0]); P=P[order]
            for q in P.split(4000000): q=F_.onto(q,lh,2); g=F_.grad(q); nn=g/g.norm(dim=1,keepdim=True).clamp_min(1e-3); q=spread(q,nn,F_,lh); q=q+nn*torch.randn(len(q),1,device='cuda')*.10; out.append(q[q[:,2]<-.35].cpu().numpy().astype(np.float32))
            HD.append(np.concatenate(out)); log(n,sg,'area %.2f um2'%(ar.sum()/1e6),'heads',len(HD[-1])); torch.cuda.empty_cache()
    save('walls',v=np.concatenate(V).astype(np.float32),f=np.concatenate(T).astype(np.int32)); save('heads',p=np.concatenate(HD))
def resample(p,ds): s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; n=max(2,int(round(s[-1]/ds))+1); t=np.linspace(0,s[-1],n); return np.stack([np.interp(t,s,p[:,k]) for k in range(p.shape[1])],1),t
def rims():
    """the cut edge: a strip as wide as the slanted bilayer really is where the plane cuts it, and two acyl chains for every lipid"""
    RV,RF,RS,nr=[],[],[],0; TP,TN,TH=[],[],[]
    for n in NAMES:
        a=field(n); k=int(round((0-z0)/h)); m=(a[:,:,k-1]+a[:,:,k])/2; F_=Fld(a)
        for c in measure.find_contours(m,0.):
            if len(c)<9: continue
            p=np.c_[x0+(c[:,0]+.5)*h,y0+(c[:,1]+.5)*h]; cl=np.linalg.norm(p[0]-p[-1])<1e-6; q,_=resample(p,1.6); P=torch.tensor(np.c_[q,np.zeros(len(q))],device='cuda',dtype=torch.float32)
            for _ in range(3): g=F_.grad(P); g[:,2]=0; P=P-g*(F_.at(P)/(g*g).sum(1).clamp_min(.12))[:,None].clamp(-2,2)
            g=F_.grad(P); g2=torch.hypot(g[:,0],g[:,1]); g3=g.norm(dim=1); hf=(HT*g3/g2.clamp_min(.33*g3)).cpu().numpy(); nn=(g[:,:2]/g2[:,None].clamp_min(1e-3)).cpu().numpy(); q=P[:,:2].cpu().numpy()
            if cl: q[-1]=q[0]; nn[-1]=nn[0]; hf[-1]=hf[0]
            ss=np.array([-HT+.5,-.9,-.25,.25,.9,HT-.5]); mm=len(q); W=np.stack([q[None,:,0]+nn[None,:,0]*ss[:,None]*hf[None]/HT,q[None,:,1]+nn[None,:,1]*ss[:,None]*hf[None]/HT,np.zeros((6,mm))],-1).reshape(-1,3); i=(np.arange(5)[:,None]*mm+np.arange(mm-1)[None]).ravel(); RF.append(np.c_[i,i+mm,i+mm+1,i+1]+nr); RV.append(W); RS.append(np.repeat(ss,mm)); nr+=len(W); sl=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
            for sd in (1,-1):
                for lay in range(3): u=np.arange(rg.random()*.5,sl[-1],.80); u=np.clip(u+rg.normal(0,.10,len(u))+(lay%2)*.4,0,sl[-1]-1e-3); f=lambda y: np.interp(u,sl,y); TP.append(np.c_[f(q[:,0]),f(q[:,1]),-.25-.78*lay+rg.normal(0,.08,len(u))]); TN.append(np.c_[f(nn[:,0]),f(nn[:,1])]*sd); TH.append(f(hf))
    save('rim',v=np.concatenate(RV).astype(np.float32),f=np.concatenate(RF).astype(np.int32),s=np.concatenate(RS).astype(np.float32)); save('tails',P=np.concatenate(TP).astype(np.float32),N=np.concatenate(TN).astype(np.float32),H=np.concatenate(TH).astype(np.float32))
if __name__=='__main__':
    for f in (sys.argv[1:] or ['walls','rims']): globals()[f]()
