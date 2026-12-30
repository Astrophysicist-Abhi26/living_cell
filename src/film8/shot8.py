# shot8.py CLIP W H SPP FRAMES OUT — renders one shot of the film through the real HeLa section: still structures, the jostling crowd, and the machines recorded from the live model
import sys, os; HOME=os.path.expanduser('~/living_cell'); sys.path[:0]=[HOME,HOME+'/real']; os.environ['GEO']=HOME+'/real/geo8'
from film8 import *; import film8, shot
from shot import Jitter, strand_beads, Points, Vesicles, Pit, Clip as Clip0
MO='/media/user/Elements/living_cell/motion/'; shot.R=D8[:-1]                                                    # the clips lie beside the scene
class Clip(Clip0): pass
class Film8(Real):
    def __init__(s,cid,w,h,spp,thr=.02):
        s.C=C=Clip(cid); s.cid=cid; idx=np.unique(np.linspace(0,C.n-1,9).round().astype(int)); super().__init__([C.view(i) for i in idx],w,h,spp,thr); s.setsun(C.view(C.n-1)['a']); s.px=2*s.D*TAN15/h*(1 if s.Dmax/s.D<1.8 else (s.Dmax/s.D)**.5); s.rim.data.energy=float(os.environ.get('RIM',.9)); s.membranes(); s.backdrop(); s.strands_live(); s.molecules_live(); s.sb=Points('strands',s.M['bead']); s.ves=Vesicles(s.M); s.pit=None
        if cid=='endo': e=json.load(open(D8+'live8.json'))['endo']; s.pit=Pit(s,e[:2],e[2:4]); s.pit.take(s); s.untake()
        log('ready',cid,C.n,'frames')
    def backdrop(s):
        """beyond the detailed window the cell goes on, from the labels of the scan: whole molecules of the same mixture near the camera, one ball per molecule further away"""
        s.bd=None; FA='/media/user/Elements/living_cell/face/'; d=np.load(FA+'pts.npz'); P=d['P']; k=s.seen(P,20.,s.Dmax*6+900); n=int(k.sum())
        if n<300: return log('backdrop: none needed')
        P,c,q,r=P[k].copy(),d['c'][k].astype(np.float32)/255,d['q'][k],d['r'][k].copy(); T=json.load(open(FA+'target.json')); MU=json.load(open(FA+'mean.json'))
        for i in np.unique(q):
            if i not in (2,3,13,40) or str(int(i)) not in T: continue
            m=q==i; c[m]=np.clip(c[m]*np.clip(np.array(T[str(int(i))],np.float32)/np.maximum(np.array(MU[str(int(i))],np.float32),1e-4),.08,5.),0,1)
        near=np.min([np.linalg.norm(P-f[0].astype(np.float32),axis=1) for f in s.frames],0)<1700; W=np.load(D8+'crowd_r.npz'); S=np.load(D8+'film_scene.npz'); keys=[str(a) for a in S['keys']]; pal=palette(S['pal']); B=np.load(D8+'balls.npz'); R_=np.array([float((B[a+'_r']**3).sum()**(1/3)) if a+'_c' in B else 9. for a in keys]); rg=np.random.default_rng(12); sid=np.full(n,-1); col=np.zeros((n,3),np.float32)
        for g in np.unique(q[near]):
            m=np.where(near&(q==g))[0]
            if g==31: r[m]=.01; continue                                                                 # the rim balls of a nucleosome; its middle one (32) becomes the whole particle
            if g==32: pool=np.where(S['sid']==keys.index('nuc'))[0]; j=pool[rg.integers(0,len(pool),len(m))]; sid[m]=S['sid'][j]; col[m]=pal[S['C'][j]]
            else:
                pool=np.where((W['CO']==g)&(R_[W['sid']]<4.6))[0]
                if len(pool)<200: continue
                j=pool[rg.integers(0,len(pool),len(m))]; sid[m]=W['sid'][j]; col[m]=tone(pal[W['C'][j]],W['CO'][j])
        m=sid>=0
        if m.sum()>50: h=int(m.sum()); Q=rg.normal(size=(h,4)); Q/=np.linalg.norm(Q,axis=1)[:,None]; s.bd=(sid[m],P[m].astype(np.float32),Q.astype(np.float32),np.clip(col[m]*hashcol(h,9),0,1).astype(np.float32),rg.uniform(0,6.283,(h,3)).astype(np.float32),rg.uniform(.5,1.2,(h,3)).astype(np.float32)); r[m]*=.8; P[m,2]-=4.5; c[m]*=.8
        points('backdrop',P,r,s.M['bead'],c); log('backdrop',n,'near molecules',int(m.sum()))
    def strands_live(s,m=60.):
        d=np.load(f'{G8}/beads.npz'); p=d['p']; k=s.seen(p,m); s.bp,s.br,s.bw,s.bc=p[k].astype(np.float64),d['r'][k],d['w'][k],d['c'][k].astype(np.float32); s.beads=Points('beads',s.M['bead']); s.beads.set(s.bp,s.br,s.bc); log('beads',len(s.bp))
    def molecules_live(s,m=40.):
        C=s.C; S=np.load(D8+'film_scene.npz'); keys=[str(k) for k in S['keys']]; assert keys==C.J['keys'],'species order differs'; pal=palette(S['pal']); C.pal=np.where(np.abs(C.pal-np.array(lin('#D8C8A2')))[:,:3].max(1)[:,None]<2e-3,np.array(lin(RECOL['#D8C8A2']),np.float32),C.pal).astype(np.float32); sid,P,Q,Sc,Cc,CA=S['sid'].astype(int),S['P'],S['Q'],S['S'],S['C'],S['CA'].astype(int)&15; k=s.seen(P,m+90*np.isin(sid,[i for i,q in enumerate(keys) if q.startswith('npc')])); W=np.load(D8+'crowd_r.npz'); fn=MO+s.cid; s.mo=None
        if os.path.exists(fn+'.npz'): q=np.load(fn+'.npz'); ix,s.mc,s.ms=q['idx'],q['c0'],float(q['scale']); s.mo=(np.load(fn+'_P.npy',mmap_mode='r'),np.load(fn+'_Q.npy',mmap_mode='r')); st=np.zeros(len(W['P']),bool); st[s.seen(W['P'],m)]=True; st[ix]=False; st&=W['P'][:,2]<=-55; st=np.where(st)[0]
        else: ix=np.zeros(0,int); st=np.where(s.seen(W['P'],m))[0]; log('no motion file: the crowd stands still')
        use=np.unique(np.r_[sid[k],W['sid'][ix],W['sid'][st],C.m[:,0].astype(int),s.bd[0] if s.bd else []]).astype(int); s.idx=np.zeros(len(keys),int); s.idx[use]=np.arange(len(use)); s.lib=Library([keys[i] for i in use],s.M['protein']); s.P0,s.Q0,s.S0=P[k].astype(np.float32),Q[k].astype(np.float32),Sc[k].astype(np.float32); s.sid=s.idx[sid[k]]; s.col=np.clip(pal[Cc[k]]*hashcol(k.sum()),0,1).astype(np.float32); s.J=Jitter(np.round(s.P0*16)/16,s.Q0,CA[k]); s.mols=s.lib.cloud('mols',s.sid,s.P0,s.Q0,s.S0,s.col)
        cc=tone(np.clip(pal[W['C']]*hashcol(len(W['C']),5),0,1),W['CO']).astype(np.float32); one=np.ones(len(W['P']),np.float32); 
        if len(st): s.lib.cloud('crowd_still',s.idx[W['sid'][st]],W['P'][st],W['Q'][st],one[st],cc[st])
        s.cs=s.idx[W['sid'][ix]]; s.cc=cc[ix]; s.c1=one[ix]; s.crowd=s.lib.cloud('crowd',s.cs,W['P'][ix],W['Q'][ix],s.c1,s.cc) if len(ix) else None; s.bdm=s.lib.cloud('near',s.idx[s.bd[0]],s.bd[1],s.bd[2],np.ones(len(s.bd[0]),np.float32),s.bd[3]) if s.bd else None; s.dyn=s.lib.cloud('dyn',[0],np.array([[0,0,-1e5]]),np.array([[0,0,0,1.]]),[1.],np.ones((1,3))); log('molecules: still',len(s.sid),'crowd',len(ix),'+',len(st),'kinds',len(use))
    def untake(s):
        k=s.C.J.get('taken') or {}; m,t=np.array(k.get('m') or np.zeros((0,3))),np.array(k.get('t') or np.zeros((0,6))); near=lambda A,B: np.concatenate([np.sqrt(((A[i:i+4000,None]-B[None])**2).sum(2).min(1)) for i in range(0,len(A),4000)]) if len(A) else np.zeros(0)
        if len(m): d=near(s.P0,m.astype(np.float32)); q=d<.3; s.S0=s.S0.copy(); s.S0[q]=0; log('pit: proteins taken',int(q.sum()),'of',len(m))
        if len(t) and len(s.bp): w=np.linspace(0,1,9)[:,None,None]; T=(t[None,:,:3]*(1-w)+t[None,:,3:]*w).reshape(-1,3); c_=T.mean(0); d=np.full(len(s.bp),99.); cl=np.linalg.norm(s.bp-c_,axis=1)<np.linalg.norm(T-c_,axis=1).max()+9; d[cl]=near(s.bp[cl],T); q=d>1.5; log('pit: beads taken',int((~q).sum())); s.bp,s.br,s.bw,s.bc=s.bp[q],s.br[q],s.bw[q],s.bc[q]; s.beads.set(s.bp,s.br,s.bc)
    def frame(s,f):
        C=s.C; t=C.J['time'][f]; s.look(C.view(f)); P,Q=s.J.at(t); s.lib.fill(s.mols.data,s.sid,P,Q,s.S0,s.col)
        if s.mo: q=s.mo[1][f].astype(np.float32)/32000; s.lib.fill(s.crowd.data,s.cs,s.mo[0][f].astype(np.float32)/s.ms+s.mc.astype(np.float32),q,s.c1,s.cc)
        if s.bdm: b=s.bd; s.lib.fill(s.bdm.data,s.idx[b[0]],b[1]+1.7*np.sin(b[4]+b[5]*t),b[2],np.ones(len(b[0]),np.float32),b[3])
        m=C.mol(f)
        if len(m):
            sid=s.idx[m[:,0].astype(int)]; P,Q,sc,c,ca=m[:,1:4].copy(),m[:,4:8].copy(),m[:,8],m[:,9].astype(int),m[:,10].astype(int); jt=ca<16
            if jt.any(): P[jt],Q[jt]=Jitter(np.round(P[jt]*16)/16,Q[jt],ca[jt]&15).at(t)
            s.lib.fill(s.dyn.data,sid,P,Q,sc,np.clip(C.pal[c],0,1))
        s.sb.set(*strand_beads(C.seg(f),C.pal)); s.ves.set(C.bow(f)); s.pit and s.pit.set(C.J['pit'][f],C.bow(f))
        if s.D<760 and len(s.bp): q=s.bp@np.array([.031,.027,.037]); s.beads.set(s.bp+s.bw[:,None]*np.stack([np.sin(t*1.3+q*9),np.sin(t*1.1+q*7+1),np.sin(t*.9+q*8+2)],1),s.br)
if __name__=='__main__':
    A=sys.argv[sys.argv.index('--')+1:]; cid,W,H,SPP,spec,out=A[0],int(A[1]),int(A[2]),int(A[3]),A[4],A[5]; F=Film8(cid,W,H,SPP); N=F.C.n; fs=range(N) if spec=='all' else range(*[int(x) if x else d for x,d in zip(spec.split(':'),(0,N,1))]) if ':' in spec else [min(N-1,int(float(x)*(N-1)) if '.' in x else int(x)) for x in spec.split(',')]; os.makedirs(out,exist_ok=True)
    for f in fs:
        p=f'{out}/{cid}_{f:04d}'
        if any(os.path.exists(p+e) for e in ('.exr','.jpg','.png')): continue
        t=time.time(); F.frame(f); t1=time.time(); F.save(p+'.tmp.exr'); os.rename(p+'.tmp.exr',p+'.exr'); log('frame',f,'update',round(t1-t,2),'s')
