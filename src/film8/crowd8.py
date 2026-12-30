# crowd8.py — fills every compartment of the slab with the measured mix of proteins at the measured concentration, without overlaps
import numpy as np, json, os, sys, time, torch; sys.path.insert(0,os.path.expanduser('~/living_cell/real')); from balls import load; from phys import *
R=os.path.expanduser('~/living_cell/real/'); T0=time.time(); log=lambda *a: print(f'{time.time()-T0:6.1f}s',*a,flush=True); rg=np.random.default_rng(12)
Z=dict(np.load(R+'crowd_in.npz')); J=json.load(open(R+'crowd.json')); S=np.load(R+'film_scene.npz'); T=np.load(R+'film_tubes.npz'); KEYS=[str(k) for k in S['keys']]; KI={k:i for i,k in enumerate(KEYS)}; FAM=J['fam']; MIX=J['mix']; h=float(Z['h']); lab,dist,ch=Z['lab'],Z['dist'],Z['chrom']; x0,y0,z0=float(Z['x0']),float(Z['y0']),float(Z['z0']); nz=lab.shape[2]; zc=z0+np.arange(nz)*h
ZB,ZT=-80.,0.; KDA=1e-15/1.6605e-24/1e3                                   # kDa per um3 at 1 g/L
def qrot(q,v): u=q[:,:3]; t=2*np.cross(u,v); return v+q[:,3:]*t+np.cross(u,t)
def fixed_balls():
    """everything that is already in place, as balls"""
    sid,P,Q,Sc=S['sid'].astype(int),S['P'],S['Q'],S['S']; use=sorted(set(sid)); B=load([KEYS[i] for i in use if KEYS[i]!='dot']); X,Rr=[],[]
    for i in use:
        k=KEYS[i]; m=sid==i; c,r,_=B[k]; n=m.sum(); 
        if n>3000 and len(c)>4: pass
        q=np.repeat(Q[m],len(c),0); X.append(np.repeat(P[m],len(c),0)+qrot(q,np.tile(c,(n,1))*np.repeat(Sc[m],len(c))[:,None])); Rr.append(np.tile(r,n)*np.repeat(Sc[m],len(c)))
    a,b,ra=T['A'],T['B'],T['ra']; L=np.linalg.norm(b-a,axis=1); m=np.maximum(1,np.ceil(L/np.maximum(1.6*ra,1.4)).astype(int)); i=np.repeat(np.arange(len(a)),m); f=(np.arange(len(i))-np.repeat(np.cumsum(m)-m,m)+.5)/m[i]; X.append(a[i]*(1-f[:,None])+b[i]*f[:,None]); Rr.append(ra[i]+.15); X=np.concatenate(X); Rr=np.concatenate(Rr); k=(X[:,2]>ZB-12)&(X[:,2]<12); return X[k].astype(np.float32),Rr[k].astype(np.float32)
LV=J['cislev']
SHN={}
def shade(k,f):                                                                # every kind of protein keeps one shade of its family's hue
    L=SHN.setdefault(f,[]); 
    if k not in L: L.append(k)
    return FAM[f][L.index(k)%len(FAM[f])]
G4=['galt','man2','alb','aat','hexa','gba']; COMP=[(1,200.,MIX['cyt'],0),(17,125.,[['gtusc',5,'pcm'],['bcat',4,'pcm'],['csn',2,'pcm'],['cam',2,'pcm'],['p1433',3,'pcm'],['h_hspa8',2,'fold'],['gapdh',2,'sugar'],['tub',2.5,'skel'],['prot',1.2,'degr'],['hsp90',1.5,'fold']],0),(2,165.,MIX['nuc'],1),(3,340.,MIX['mat'],2),(4,120.,[['cytc',5,'mat'],['ak2',2,'mat']],2),(5,110.,MIX['erl'],2)]+[(6+l,120.,[[a,w,'cis%d'%l] for a,w in zip(G4,(3,2,4,3,1,1))],2) for l in range(7)]+[(13,240.,[['ctsd',5,'lys'],['gba',4,'lys'],['hexa',3,'lys']],2),(14,70.,[['tf',3,'mvb'],['alb',4,'mvb'],['igg',1.5,'orng'],['ctsd',2,'mvb']],2),(15,9.,[['alb',3,'orng'],['tf',2,'orng'],['igg',1,'mvb']],2)]
FAM.update({f'cis{l}':LV[l] for l in range(7)}); FAM.update(lys=J['lys'],mvb=J['mvb'],orng=J['orng'],pcm=J['pcm'])
if __name__=='__main__':
    FX,FR=fixed_balls(); log('fixed balls',len(FX)); need=sorted({k for _,_,m,_ in COMP for k,*_ in m}); B=load(need); log('ball models',len(need)); kz=np.where((zc>ZB)&(zc<ZT))[0]; SID,PP,CC,CA,CO=[],[],[],[],[]
    for c,gl,mix,cat in COMP:
        sub=lab[:,:,kz]==c; dz=dist[:,:,kz]; vox=np.flatnonzero(sub&(dz>4.2)); V=sub.sum()*h**3*1e-9
        if not len(vox): continue
        g=gl; 
        if c==1: rb=(S['sid']==KI['ribo']); q=S['P'][rb]; g=gl-min(40.,(rb.sum()*1400/KDA/V))                      # the ribosomes and filaments already there count too
        W=np.array([m[1] for m in mix],float); W/=W.sum(); d=dz.ravel()[vox]; [shade(k,f) for k,_,f in sorted(mix,key=lambda m:-m[1])]; order=np.argsort(-np.array([B[m[0]][2] for m in mix])); tot=0; mass=0
        for i in order:
            k,_,f=mix[i]; m=B[k][2]; sh=shade(k,f); want=g*KDA*V*W[i]/m; n=int(want)+(rg.random()<want%1)
            if not n: continue
            rin=min(B[k][1].min()+.4*np.linalg.norm(B[k][0],axis=1).max(),16.); ok=vox[d>3.4+rin] if rin>2 else vox
            if len(ok)<n*2: ok=vox[np.argsort(-d)[:max(50,n*3)]]
            if c==2 and f!='n_rna': wch=1-.55*ch[:,:,kz].ravel()[ok]/255.; v=ok[rg.random(len(ok))<wch]; ok=v if len(v)>n else ok
            v=ok[rg.integers(0,len(ok),n)]; a=np.stack(np.unravel_index(v,sub.shape),1); P=np.c_[x0+(a[:,0]+rg.random(n))*h,y0+(a[:,1]+rg.random(n))*h,zc[kz[a[:,2]]]+(rg.random(n)-.5)*h]; SID.append(np.full(n,KI[k])); PP.append(P); CC.append(np.full(n,sh)); CA.append(np.full(n,cat)); CO.append(np.full(n,c)); tot+=n; mass+=n*m
        log('compartment',c,f'{V:.4f} um3',tot,'molecules',f'{mass/KDA/V:.0f} g/L')
    sid,P,C,CA,CO=[np.concatenate(a) for a in (SID,PP,CC,CA,CO)]; n=len(sid); Q=rg.normal(size=(n,4)); Q/=np.linalg.norm(Q,axis=1)[:,None]; log('crowd',n); W=Walls(Z); X=Crowd(B:={k:B[k] for k in need},need,np.array([need.index(KEYS[i]) for i in sid]),P,Q,CO,W,(FX,FR)); log('balls',len(X.sb))
    for it in range(int(os.environ.get('IT',160))):
        o,f=X.step(gain=1.15 if it<110 else .8,maxd=2.6 if it<60 else 1.4); 
        if it%10==0 or it>155: log(it,'mean overlap %.4f nm; touching %.3f'%(o,f))
    P,Q=X.P.cpu().numpy(),X.Q.cpu().numpy(); k=np.isfinite(P).all(1); np.savez(R+'crowd.npz',sid=sid[k].astype(np.uint16),P=P[k].astype(np.float32),Q=Q[k].astype(np.float32),C=C[k].astype(np.uint8),CA=CA[k].astype(np.uint8),CO=CO[k].astype(np.uint8)); log('saved',k.sum(),'max GPU memory',torch.cuda.max_memory_allocated()/1e9)
