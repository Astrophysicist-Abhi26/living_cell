# phys.py — rigid clusters of balls on the GPU: pushes overlapping molecules apart, keeps them inside their compartment, lets them jostle
import numpy as np, torch, math
D_='cuda'; F=torch.float32
def rot(q,v): u=q[:,:3]; w=q[:,3:]; t=2*torch.linalg.cross(u,v); return v+w*t+torch.linalg.cross(u,t)
def qexp(th): a=th.norm(dim=1,keepdim=True); k=torch.where(a>1e-6,torch.sin(a/2)/a.clamp_min(1e-9),torch.full_like(a,.5)); return torch.cat([th*k,torch.cos(a/2)],1)
def qmul(a,b): v=a[:,3:]*b[:,:3]+b[:,3:]*a[:,:3]+torch.linalg.cross(a[:,:3],b[:,:3]); return torch.cat([v,a[:,3:]*b[:,3:]-(a[:,:3]*b[:,:3]).sum(1,keepdim=True)],1)
class Walls:
    """signed distance to the walls of each compartment, from the label grid and the distance to the nearest membrane"""
    def __init__(s,z): s.lab=torch.tensor(z['lab'].astype(np.int64),device=D_); s.d=torch.tensor(z['dist'].astype(np.float32),device=D_); s.o=torch.tensor([float(z['x0'])+2,float(z['y0'])+2,float(z['z0'])],device=D_); s.n=torch.tensor(s.lab.shape,device=D_); s.h=float(z['h'])
    def at(s,x,c):
        """distance and inward direction for balls x of compartment c"""
        g=((x-s.o)/s.h); i=g.floor(); f=g-i; i=i.long(); val=torch.zeros(len(x),device=D_); gr=torch.zeros_like(x)
        for a in (0,1):
            for b in (0,1):
                for e in (0,1):
                    j=torch.stack([(i[:,0]+a).clamp(0,s.n[0]-1),(i[:,1]+b).clamp(0,s.n[1]-1),(i[:,2]+e).clamp(0,s.n[2]-1)],1); v=s.d[j[:,0],j[:,1],j[:,2]]; v=torch.where(s.lab[j[:,0],j[:,1],j[:,2]]==c,v,-v)
                    wx,wy,wz=(f[:,0] if a else 1-f[:,0]),(f[:,1] if b else 1-f[:,1]),(f[:,2] if e else 1-f[:,2]); val+=v*wx*wy*wz; gr[:,0]+=v*(1 if a else -1)*wy*wz; gr[:,1]+=v*(1 if b else -1)*wx*wz; gr[:,2]+=v*(1 if e else -1)*wx*wy
        return val,gr/(gr.norm(dim=1,keepdim=True)+1e-6)
class Crowd:
    def __init__(s,balls,keys,sid,P,Q,comp,walls,fixed=None,cell=4.8,ztop=1.2,zbot=-84.):
        s.keys=keys; s.P=torch.tensor(P,device=D_,dtype=F); s.Q=torch.tensor(Q,device=D_,dtype=F); s.comp=torch.tensor(comp,device=D_).long(); s.W=walls; s.cell=cell; s.zt,s.zb=ztop,zbot; n=len(sid); C=[balls[k][0] for k in keys]; Rr=[balls[k][1] for k in keys]; cnt=np.array([len(c) for c in C]); off=np.r_[0,np.cumsum(cnt)]; Ca,Ra=np.concatenate(C),np.concatenate(Rr); m=cnt[sid]; s.sb=torch.tensor(np.repeat(np.arange(n),m),device=D_); st=np.repeat(off[sid],m); k=np.arange(m.sum())-np.repeat(np.cumsum(m)-m,m); ix=st+k; s.sc=torch.tensor(Ca[ix],device=D_,dtype=F); s.sr=torch.tensor(Ra[ix],device=D_,dtype=F); s.K=torch.tensor(m,device=D_,dtype=F); s.I=torch.zeros(n,device=D_).index_add_(0,s.sb,(s.sc**2).sum(1)+.5*s.sr**2)/s.K; s.n=n; s.sid=sid; s.req=torch.zeros(n,device=D_).index_add_(0,s.sb,s.sr**3)**(1/3)
        s.set_fixed(*(fixed if fixed is not None else (np.zeros((0,3),np.float32),np.zeros(0,np.float32))))
    def set_fixed(s,X,r): s.fx=torch.as_tensor(X,device=D_,dtype=F); s.fr=torch.as_tensor(r,device=D_,dtype=F)
    def step(s,gain=.8,wall=1.,maxd=1.5,pad=0.):
        x=s.P[s.sb]+rot(s.Q[s.sb],s.sc); nb=len(x); X=torch.cat([x,s.fx]); Rr=torch.cat([s.sr,s.fr])+pad; body=torch.cat([s.sb,torch.full((len(s.fx),),-1,device=D_)]); c=s.cell; o=X.min(0)[0]-c; g=((X-o)/c).long(); nn=g.max(0)[0]+2; key=(g[:,0]*nn[1]+g[:,1])*nn[2]+g[:,2]; so=torch.argsort(key); ks=key[so]; tot=int(nn[0]*nn[1]*nn[2]); cnt=torch.zeros(tot+1,device=D_,dtype=torch.long).index_add_(0,ks,torch.ones_like(ks)); st=torch.cat([torch.zeros(1,device=D_,dtype=torch.long),cnt.cumsum(0)]); mo=int(cnt.max()); Xs,Rs,Bs=X[so],Rr[so],body[so]; d=torch.zeros((nb,3),device=D_); hits=torch.zeros(nb,device=D_); worst=0.; wi=torch.where(Bs>=0,1/s.K[Bs.clamp_min(0)],torch.zeros_like(Rs)); inv=torch.empty_like(so); inv[so]=torch.arange(len(so),device=D_); dd=torch.zeros((len(X),3),device=D_); hh=torch.zeros(len(X),device=D_); me=torch.arange(len(X),device=D_); ov=0.
        for a in (-1,0,1):
            for b in (-1,0,1):
                for e in (-1,0,1):
                    kk=ks+(a*nn[1]+b)*nn[2]+e
                    if (a,b,e)<(0,0,0): continue
                    kk=kk.clamp(0,tot-1); s0,cn=st[kk],cnt[kk]
                    for q in range(mo):
                        i=torch.nonzero(cn>q,as_tuple=True)[0]
                        if not len(i): break
                        j=s0[i]+q
                        if (a,b,e)==(0,0,0): t=j>i; i,j=i[t],j[t]
                        t=(Bs[i]!=Bs[j]); i,j=i[t],j[t]; v=Xs[i]-Xs[j]; l2=(v*v).sum(1); rr=Rs[i]+Rs[j]; t=l2<rr*rr; i,j,v=i[t],j[t],v[t]; l=l2[t].sqrt().clamp_min(1e-3); p=(rr[t]-l); ov+=float(p.sum()); w=wi[i]+wi[j]+1e-9; u=v/l[:,None]*p[:,None]; dd.index_add_(0,i,u*(wi[i]/w)[:,None]); dd.index_add_(0,j,-u*(wi[j]/w)[:,None]); one=torch.ones_like(p); hh.index_add_(0,i,one); hh.index_add_(0,j,one)
        d=dd[inv][:nb]; hits=hh[inv][:nb]
        if s.W is not None: v,gr=s.W.at(x,s.comp[s.sb]); p=(3.2+s.sr-v).clamp(0,6); d=d+gr*p[:,None]*wall; hits=hits+(p>0).float()
        p=(x[:,2]-s.zt).clamp_min(0); d[:,2]-=p*.5; p2=(s.zb-x[:,2]).clamp_min(0); d[:,2]+=p2
        nh=torch.zeros(s.n,device=D_).index_add_(0,s.sb,(d.abs().sum(1)>1e-6).float()).clamp_min(1.); f=torch.zeros((s.n,3),device=D_).index_add_(0,s.sb,d); arm=x-s.P[s.sb]; tq=torch.zeros((s.n,3),device=D_).index_add_(0,s.sb,torch.linalg.cross(arm,d)); mv=f/nh[:,None]**.72*gain; L=mv.norm(dim=1,keepdim=True); mv=mv*(maxd/L.clamp_min(maxd)); th=tq/(nh**.72*(s.I+.3))[:,None]*gain*.6; L=th.norm(dim=1,keepdim=True); th=th*(.35/L.clamp_min(.35)); s.P=s.P+mv; s.Q=qmul(qexp(th),s.Q); s.Q=s.Q/s.Q.norm(dim=1,keepdim=True); return ov/max(nb,1),float((hits>0).float().mean())
