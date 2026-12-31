# fill7.py — more molecules between the ones that are there: nearer to the crowding measured in cells, with no overlaps, in the same colours
import sys, os, json, math, time; HOME=os.path.expanduser('~/living_cell'); sys.path[:0]=[HOME+'/real',HOME+'/py']
import numpy as np, torch; from scipy.spatial import cKDTree; from balls import load, model; from phys import *
T0=time.time(); log=lambda *a: print(f'{time.time()-T0:6.1f}s',*a,flush=True); rg=np.random.default_rng(72); HT=3.2
S=dict(np.load(f'{HOME}/data/geo2/film_scene.npz')); T=np.load(f'{HOME}/data/film_tubes.npz'); M=np.load(f'{HOME}/data/film_mem.npz'); FL=np.load(f'{HOME}/data/film_floor.npz'); LIVE=json.load(open(f'{HOME}/data/live.json'))['live']; KEYS=[str(k) for k in S['keys']]; KI={k:i for i,k in enumerate(KEYS)}; KD=[str(k) for k in S['kinds']]
LAB,DI=FL['lab'],FL['dist']; X0,Y0,H=float(FL['x0']),float(FL['y0']),float(FL['h']); PV=dict(zip([str(k) for k in M['profk']],M['profv'].tolist()))
def qrot(q,v): u=q[:,:3]; t=2*np.cross(u,v); return v+q[:,3:]*t+np.cross(u,t)
# ---------------------------------------------------------------- the free room: a label and a distance to the nearest wall for every point of the slab
h=2.5; nx,ny=int(LAB.shape[0]*H/h),int(LAB.shape[1]*H/h); zz=np.arange(-90.,6.,h); nz=len(zz); gx,gy=X0+np.arange(nx)*h,Y0+np.arange(ny)*h
CP,CN,CK=[],[],[]; o=0; pk=[str(k) for k in M['profk']]
for n,pr,cl in zip(M['n'],M['prof'],M['closed']):
    p=M['p'][o:o+n].astype(float); o+=n; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; u=np.linspace(0,s[-1],max(3,int(s[-1]))); q=np.stack([np.interp(u,s,p[:,k]) for k in (0,1)],1); t=np.gradient(q,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]+1e-9; CP.append(q); CN.append(np.c_[t[:,1],-t[:,0]]); CK.append(np.full(len(q),pk.index(str(pr))))
CP,CN,CK=np.concatenate(CP),np.concatenate(CN),np.concatenate(CK); G=np.stack(np.meshgrid(gx,gy,indexing='ij'),-1).reshape(-1,2); d,i=cKDTree(CP).query(G,workers=20); side=np.sign(((G-CP[i])*CN[i]).sum(1)).reshape(nx,ny); d2=d.reshape(nx,ny).astype(np.float32); K=CK[i].reshape(nx,ny); A=np.array([PV[k] for k in pk]); Do,bo,Di,bi=[A[K,j].astype(np.float32) for j in range(4)]; mv=bo<-90
ii=np.clip(np.round((gx-X0)/H).astype(int),0,LAB.shape[0]-1); jj=np.clip(np.round((gy-Y0)/H).astype(int),0,LAB.shape[1]-1); L2=LAB[np.ix_(ii,jj)]; D2=DI[np.ix_(ii,jj)]
lab=np.repeat(L2[...,None],nz,2).astype(np.uint8); dist=np.zeros((nx,ny,nz),np.float32); Rr=18.; dd=np.maximum(D2-HT,0); zf=-58.+np.where(dd<Rr,Rr-np.sqrt(np.maximum(Rr**2-(Rr-dd)**2,0)),0)*.55; lum=(L2>=5)&(L2<=18)
for k,z in enumerate(zz):
    a=abs(min(z,0.)); so=np.sin(2.2*np.minimum(a/np.maximum(Do,1),1)); si=np.sin(2.2*np.minimum(a/np.maximum(Di,1),1)); g=np.where(side>0,d2-HT-np.where(mv,0,bo*so),d2-HT+np.where(mv,-(Di-np.sqrt(np.maximum(Di**2-np.minimum(a,Di*.999)**2,0))),bi*si)); g=np.where(lum,np.minimum(g,z-zf),g); dist[...,k]=g+HT
lab[dist<HT]=255; dist=np.where(lab==255,np.abs(dist-HT)+HT*0+.1,dist); log('room',lab.shape,'cytosol',(lab==1).mean().round(3))
def cut(c,R):                                                                          # keep a ball-shaped place free
    c=np.asarray(c,float); a=[max(0,int((c[j]-R-12-[X0,Y0,zz[0]][j])/h)) for j in range(3)]; b=[min([nx,ny,nz][j],int((c[j]+R+12-[X0,Y0,zz[0]][j])/h)+2) for j in range(3)]
    if min(b[j]-a[j] for j in range(3))<=0: return
    s=np.s_[a[0]:b[0],a[1]:b[1],a[2]:b[2]]; r=np.sqrt((gx[a[0]:b[0],None,None]-c[0])**2+(gy[None,a[1]:b[1],None]-c[1])**2+(zz[None,None,a[2]:b[2]]-c[2])**2)-R; l=lab[s]; e=dist[s]; inn=r<0; dist[s]=np.where(inn,np.where(l==255,np.maximum(e,-r),np.maximum(.1,-r)),np.where(l==255,e,np.minimum(e,r+HT))); l[inn]=255
for b in M['bowls']: cut(b[:3],b[3]+1.5+(14 if KD[int(b[11])]=='ccv' else 0))
sm=lambda x: np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
for x,y,a in [p[:3] for p in LIVE['pores']]:                                            # pores and the lanes of their cargo
    e=np.array([math.cos(a),math.sin(a)])
    for z in (-10,-35,-60,-85): cut([x,y,z],64)
    for s in np.arange(-150,151,7.): k=sm((abs(s+8)-62)/78); cut([*(np.array([x,y])+e*s),1.5-118*k*k],11)
ex,ey,ax,ay=LIVE['endo'][:4]
for s in np.arange(0,125,9.): cut([ex-ax*s,ey-ay*s,-3-0*s],52)
for s in np.arange(-100,0,10.): cut([ex-ax*72,ey-ay*72,s],50)
gol=LIVE['gol']
for k in (0,1,2):                                                                       # COPI vesicles
    g=gol[k]; a,b=np.array(g[len(g)-2-(k%2)][:2]),np.array(g[k%2][:2]); m=np.array(g[len(g)//2][:2]); g2=gol[k^1]; ctr=np.array(g2[len(g2)//2][:2]); u=(m-ctr)/np.linalg.norm(m-ctr)
    for t in np.linspace(0,1,40): arc=math.sin(math.pi*t); p=a+(b-a)*sm(t)+u*(30+24*arc); cut([*p,-146+182*float(sm(arc*1.3))],33)
for m in LIVE['mt']:
    if m.get('tip'):
        for q in np.array(m['tip'],float)[::2]: cut([q[0],q[1],(q[2] if len(q)>2 else 0)],26)
CEN=np.array([430.,-95.]); DC,DA,DL=np.array([718.,-168.]),-.24434609527920614,300.                 # the two centrioles, their golden cloud, and a clear view of every microtubule
gxy=np.stack(np.meshgrid(gx,gy,indexing='ij'),-1); u=np.array([math.cos(DA),math.sin(DA)]); w=np.array([-u[1],u[0]]); r1=np.linalg.norm(gxy-CEN,axis=-1)-120; q=gxy-DC; r2=np.hypot(np.maximum(np.abs(q@u)-DL/2,0),np.maximum(np.abs(q@w)-118,0)); rc=np.minimum(r1,r2)-78
MP=np.concatenate([np.array(m['p'],float) for m in LIVE['mt']]); MP=np.concatenate([np.stack([np.interp(np.linspace(0,1,len(m['p'])*6),np.linspace(0,1,len(m['p'])),np.array(m['p'],float)[:,j]) for j in range(3)],1) for m in LIVE['mt']]); dm,im=cKDTree(MP[:,:2]).query(gxy.reshape(-1,2),workers=20); dm=dm.reshape(nx,ny)-19; zm=MP[im,2].reshape(nx,ny)
for k,z in enumerate(zz):
    a=np.where(z>zm-11,dm,99.); a=np.minimum(a,rc); inn=a<0; l=lab[...,k]; e=dist[...,k]; dist[...,k]=np.where(inn,np.where(l==255,np.maximum(e,-a),np.maximum(.1,-a)),np.where(l==255,e,np.minimum(e,a+HT))); l[inn]=255
log('places kept free')
# ---------------------------------------------------------------- what is there already
def balls_of(sid,P,Q,Sc,B):
    X,Rr,I=[],[],[]
    for i in np.unique(sid):
        k=KEYS[i]
        if k not in B: continue
        w=np.where(sid==i)[0]; c,r,_=B[k]; n=len(w); q=np.repeat(Q[w],len(c),0); X.append(np.repeat(P[w],len(c),0)+qrot(q,np.tile(c,(n,1))*np.repeat(Sc[w],len(c))[:,None])); Rr.append(np.tile(r,n)*np.repeat(Sc[w],len(c))); I.append(np.repeat(w,len(c)))
    return np.concatenate(X).astype(np.float32),np.concatenate(Rr).astype(np.float32),np.concatenate(I)
top=(S['P'][:,2]>-112)&(S['S']>0); idx=np.where(top)[0]; use=[k for k in KEYS if k not in ('dot','atpm','npc') and os.path.exists(f'{HOME}/atoms/{k}.npz')]; B=load(use); FX,FR,_=balls_of(S['sid'][idx].astype(int),S['P'][idx].astype(float),S['Q'][idx].astype(float),S['S'][idx].astype(float),B)
a,b,ra=T['A'].astype(float),T['B'].astype(float),T['ra'].astype(float); k=(a[:,2]>-100)&(a[:,2]<14); a,b,ra=a[k],b[k],ra[k]; L=np.linalg.norm(b-a,axis=1); m=np.maximum(1,np.ceil(L/np.maximum(1.6*ra,1.2)).astype(int)); i=np.repeat(np.arange(len(a)),m); f=(np.arange(len(i))-np.repeat(np.cumsum(m)-m,m)+.5)/m[i]; TX=(a[i]*(1-f[:,None])+b[i]*f[:,None]).astype(np.float32); TR=(ra[i]+.2).astype(np.float32); big=TR>2.3
if big.any():                                                                           # thick ropes as rings of small balls
    n=8; th=np.arange(n)/n*2*np.pi; dv=(b-a)/(L[:,None]+1e-9); dv=dv[i][big]; e1=np.cross(dv,[0,0,1.]); e1/=np.linalg.norm(e1,axis=1)[:,None]+1e-9; e2=np.cross(dv,e1); r=TR[big]-1.7; TX=np.r_[TX[~big],(TX[big][:,None]+e1[:,None]*(r[:,None]*np.cos(th))[...,None]+e2[:,None]*(r[:,None]*np.sin(th))[...,None]).reshape(-1,3).astype(np.float32)]; TR=np.r_[TR[~big],np.repeat(np.full(len(r),1.9),n)].astype(np.float32)
FX=np.r_[FX,TX]; FR=np.minimum(np.r_[FR,TR],2.4); log('fixed balls',len(FX))
VOL={k:4/3*np.pi*(B[k][1]**3).sum()/(1.21*1.12)*1.21 for k in use}                        # nm3 of protein
g=np.stack([np.clip(((FX[:,j]-[X0,Y0,zz[0]][j])/h).astype(int),0,[nx,ny,nz][j]-1) for j in range(3)]); vb=4/3*np.pi*FR**3/1.12; now=np.zeros((256,nz)); np.add.at(now,(lab[g[0],g[1],g[2]],g[2]),vb); room=np.stack([np.bincount(lab[...,k].ravel(),minlength=256) for k in range(nz)],1)*h**3; frac=now/np.maximum(room,1)
for l in (1,5,6,7,8,9,12,15,16,17): print(l,'vol% now, from the cut down:',(100*frac[l][::-1][2:32:4]).round(1))
# ---------------------------------------------------------------- what comes in
C=dict((k,v[1]) for k,v in json.load(open(f'{HOME}/f72/copies.json')).items()); per=dict(gapdh=4,aldo=4,pkm=4,ldh=4,eno=2,prx=10,tkt=2,fas=2,pfk=4,p1433=2,p97=6,gs=10,gpb=2,hxk=1,cam=1,tric=2,arp23=1,crm1=1,pp2a=1,csn=1,eif2b=2,prot=2,hsp90=2); W1={k:C[k]/n for k,n in per.items()}; W1.update(p1433=3.4e7,hsp90=2.6e7,ldh=1.0e7,prx=2.4e6,actin=4.6e7,tub=1.6e7,trna=5.0e7,impab=2.4e6,ran=2.4e6,hxk=6e5)
W5=dict(bip=C['bip'],pdi=C['pdi'],calr=C['calr'],erp57=C['erp57'],grp94=C['grp94']/2)
TG={1:[(-50,-17,.105),(-84,-50,.095)],5:[(-56,-24,.050)],6:[(-56,-17,.070)],7:[(-56,-17,.030)],8:[(-56,-14,.150)],15:[(-56,-17,.095)],16:[(-56,-17,.110)],17:[(-56,-17,.13)],18:[(-56,-17,.065)],**{l:[(-56,-17,.080)] for l in range(9,15)}}; TOP=-13.; GAIN=float(os.environ.get('GAIN',1))
P_=S['P'][idx]; gi=np.clip(np.round((P_[:,0]-X0)/H).astype(int),0,LAB.shape[0]-1),np.clip(np.round((P_[:,1]-Y0)/H).astype(int),0,LAB.shape[1]-1); LM=LAB[gi]; SI,PP,CC,CA,CO,KK=[],[],[],[],[],[]
for l,rows in TG.items():
    free=idx[(LM==l)&(np.isin(S['CA'][idx],[0,2]))&(S['KD'][idx]==0)]; free=free[[KEYS[s] in B for s in S['sid'][free]]]; cols=S['C'][free]; cat=0 if l==1 else 2
    if l==1: ks=list(W1); w=np.array([W1[k] for k in ks]); 
    elif l==5: ks=list(W5); w=np.array([W5[k] for k in ks])
    else: u,c=np.unique(S['sid'][free],return_counts=True); ks=[KEYS[s] for s in u]; w=c.astype(float)
    w=w/w.sum(); v=np.array([VOL[k] for k in ks]); mv_=float((w*v).sum()); tot=0
    for z0,z1,t in rows:
        kz=np.where((zz>=z0)&(zz<z1))[0]; need=max(0.,((t-frac[l][kz])*room[l][kz]).sum())*GAIN; n=int(need/mv_)
        if n<1: continue
        s=rg.choice(len(ks),n,p=w); vox=np.flatnonzero((lab[...,kz]==l)&(dist[...,kz]>HT+1.6)); dv=dist[...,kz].ravel()[vox]; rad=np.array([(3*VOL[k]/4/np.pi)**(1/3) for k in ks]); 
        for q in np.unique(s):
            m=int((s==q).sum()); ok=vox[dv>HT+min(rad[q]*.9,7)]; ok=ok if len(ok)>m*3 else vox; c=ok[rg.integers(0,len(ok),m)]; a=np.stack(np.unravel_index(c,(nx,ny,len(kz))),1); PP.append(np.c_[gx[a[:,0]],gy[a[:,1]],zz[kz[a[:,2]]]]+rg.uniform(-.5,.5,(m,3))*h); SI.append(np.full(m,KI[ks[q]])); CC.append(rg.choice(cols,m)); CA.append(np.full(m,cat)); CO.append(np.full(m,l)); tot+=m
    print('label',l,'adds',tot,'of',len(ks),'kinds, mean volume',round(mv_),'nm3')
sid,P,Cc,Ca,Co=[np.concatenate(a) for a in (SI,PP,CC,CA,CO)]; n=len(sid); P[:,2]=np.minimum(P[:,2],TOP-2); Q=rg.normal(size=(n,4)); Q/=np.linalg.norm(Q,axis=1)[:,None]; log('new molecules',n)
Z=dict(lab=lab,dist=dist,x0=X0-2,y0=Y0-2,z0=zz[0],h=h); W=Walls(Z); need=sorted({KEYS[s] for s in sid}); X=Crowd({k:B[k] for k in need},need,np.array([need.index(KEYS[s]) for s in sid]),P,Q,Co,W,(FX,FR),ztop=TOP,zbot=-86.); log('balls',len(X.sb),'GPU',round(torch.cuda.memory_allocated()/1e9,1),'GB')
N=int(os.environ.get('IT',170))
for it in range(N):
    o,f=X.step(gain=1.1 if it<N*.7 else .8,maxd=2.6 if it<60 else 1.3,pad=.10 if it<N*.8 else 0.)
    if it%20==0 or it>N-3: log(it,'mean overlap %.4f nm; touching %.3f'%(o,f))
# ---------------------------------------------------------------- leave out what found no room
P,Q=X.P.cpu().numpy(),X.Q.cpu().numpy(); x,r,I=balls_of(sid,P.astype(float),Q.astype(float),np.ones(n),B); v,_=W.at(torch.tensor(x,device='cuda'),torch.tensor(Co[I],device='cuda').long()); v=v.cpu().numpy(); bad=np.zeros(n,bool); out=np.maximum(HT+r-v,0); w=np.zeros(n); np.maximum.at(w,I,out); bad|=w>1.3; tr=cKDTree(np.r_[x,FX]); rr=np.r_[r,FR]; own=np.r_[I,np.full(len(FX),-1)]; ov=np.zeros(n); 
for a in range(0,len(x),400000):
    dd,j=tr.query(x[a:a+400000],k=7,workers=20,distance_upper_bound=5.); e=j<len(rr); q=np.where(e,rr[np.minimum(j,len(rr)-1)]+r[a:a+400000,None]-dd,0); same=own[np.minimum(j,len(rr)-1)]==I[a:a+400000,None]; q=np.where(same,0,np.maximum(q,0)).max(1); np.maximum.at(ov,I[a:a+400000],q)
print('overlap of the worst pair of balls, percentiles',np.percentile(ov,[50,80,90,95,99]).round(2)); bad|=ov>1.25; bad|=~np.isfinite(P).all(1); keep=~bad; log('kept',int(keep.sum()),'of',n)
vb=np.zeros((256,nz)); k=keep[I]; g=np.stack([np.clip(((x[k][:,j]-[X0,Y0,zz[0]][j])/h).astype(int),0,[nx,ny,nz][j]-1) for j in range(3)]); np.add.at(vb,(lab[g[0],g[1],g[2]],g[2]),4/3*np.pi*r[k]**3/1.12); f2=(now+vb)/np.maximum(room,1)
for l in (1,5,6,7,8,9,12,15,16,17): print(l,'vol% after:',(100*f2[l][::-1][2:32:4]).round(1))
out=os.environ.get('OUT',f'{HOME}/data/geo72'); os.makedirs(out,exist_ok=True); np.savez(f'{out}/fill.npz',sid=sid[keep].astype(np.int32),P=P[keep].astype(np.float32),Q=Q[keep].astype(np.float32),C=Cc[keep].astype(np.uint8),CA=Ca[keep].astype(np.uint8),CO=Co[keep].astype(np.uint8))
add=dict(sid=sid[keep],P=P[keep].astype(np.float32),Q=Q[keep].astype(np.float32),C=Cc[keep],CA=Ca[keep],KD=np.zeros(keep.sum(),int),S=np.ones(keep.sum(),np.float32)); dk=np.ones(len(S['sid'])+int(keep.sum()),np.float32); t=np.clip((-P[keep][:,2]-16)/52,0,1); dk[len(S['sid']):]=1-.46*t*t*(3-2*t); np.savez(f'{out}/film_scene.npz',DK=dk,**{k:(np.concatenate([S[k],add[k].astype(S[k].dtype)]) if k in add else S[k]) for k in S})
for fn in os.listdir(f'{HOME}/data/geo2'):
    if fn!='film_scene.npz' and not os.path.lexists(f'{out}/{fn}'): os.symlink(f'../geo2/{fn}',f'{out}/{fn}')
log('saved',out)
