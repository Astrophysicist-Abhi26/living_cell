# pts8.py — the rest of the cut, around the detailed window: one ball for every molecule at the surface, coloured by the compartment the scan shows there, and lipid heads along every membrane
import numpy as np, os, time, json; from scipy import ndimage as nd; from scipy.ndimage import gaussian_filter, distance_transform_edt as edt
T0=time.time(); log=lambda *a: print(f'{time.time()-T0:6.1f}s',*a,flush=True); R=os.path.expanduser('~/living_cell/real/'); FA='/media/user/Elements/living_cell/face/'; rg=np.random.default_rng(7)
z=np.load(FA+'lab4.npz'); sh=tuple(int(a) for a in z['shape']); x0,y0,h=float(z['x0']),float(z['y0']),4.; L=lambda n: np.unpackbits(z[n],axis=1)[:,:sh[1]].astype(bool); nx,ny=sh; col=lambda *c: np.array([[int(q[i:i+2],16)/255 for i in (1,3,5)] for q in c]); lin=lambda c: np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def sd(m,s=1.0):
    m=gaussian_filter(m.astype(np.float32),s)>.5 if s else m
    return ((edt(~m)-edt(m))*h).astype(np.float32)                                                            # negative inside
nuc=L('nucleus_seg')|L('chrom_seg')|L('nhchrom_seg')|L('nucleolus_seg'); ecs,pm=L('ecs_seg'),L('pm_seg'); c4=L('cell'); inn=~ecs&~pm&nd.binary_dilation(c4,iterations=20); l,_=nd.label(inn); body=l==np.bincount(l[nuc&inn]).argmax(); body=nd.binary_fill_holes(nd.binary_closing(body,iterations=3)); body=body|(pm&nd.binary_dilation(body,iterations=24)); body=nd.binary_fill_holes(nd.binary_closing(body,iterations=2))&~ecs; l,_=nd.label(body); body=l==np.bincount(l.ravel())[1:].argmax()+1
for i_ in range(nx):                                                                                  # next to the detailed window the outer edge glides onto the membrane drawn there
    x_=x0+(i_+.5)*h
    if -2700<x_<-2000:
        w_=1-(-2000-x_)/700; k_=int(round(26*w_*w_*(3-2*w_)/h)); j_=int((-700-y0)/h)
        if k_>0: a_=body[i_,:j_].copy(); body[i_,:j_]|=np.r_[a_[k_:],np.zeros(k_,bool)]|a_
sB=sd(body,1.5)+2.; flat=nd.binary_opening(pm&body,iterations=8)&(sB<-9); log('cell on the cut',round(float((sB<0).sum()*16e-6),1),'um2')      # sB: middle of the plasma membrane
ne=nd.binary_closing(L('ne_seg')|L('np_seg'),iterations=6); nucin=nd.binary_fill_holes(nuc|ne); nucin=nd.binary_opening(nucin,iterations=4); l,_=nd.label(nucin); nucin=l==np.bincount(l.ravel())[1:].argmax()+1; sN=sd(nucin,4.); wall=46.                                           # sN 0: outer nuclear membrane; -wall: inner
mito=nd.binary_closing(L('mito_seg')|L('mito-mem_seg'),iterations=2); mm=L('mito-mem_seg'); er=(L('er_seg')|L('eres_seg'))&(sN>14); gol,ves,endo,lyso,ld=[L(k) for k in ('golgi_seg','vesicle_seg','endo_seg','lyso_seg','ld_seg')]
for m in (gol,ves,endo,lyso,ld,mito,er): m&=(sN>6)&(sB<-8)
S={'mito':sd(mito,1.5)+3,'gol':sd(gol,.8)+3,'ves':sd(ves,.8)+3,'endo':sd(endo,1.2)+3,'lyso':sd(lyso,1.2)+3,'er':sd(er,.9)+3}; ld_=sd(ld,1.2); log('distances')
memd=np.full(sh,999.,np.float32); 
for s in list(S.values())+[sB,sN+3,sN+wall-3]: memd=np.minimum(memd,np.abs(s))
im=np.abs(sd(mm&(S['mito']<-14),.6)); memd=np.where(S['mito']<-14,np.minimum(memd,im+0*memd),memd); npc=nd.binary_dilation(L('np_seg'),iterations=2)&(np.abs(sN+wall/2)<wall/2+9)
comp=np.zeros(sh,np.uint8); comp[sB<0]=1; comp[sN<0]=5; comp[sN<-wall]=2
for k,c in (('er',5),('gol',6),('ves',20),('endo',14),('lyso',13),('mito',3)): comp[(S[k]<0)&(comp==1)]=c
comp[(ld_<0)&(comp==1)]=21; band=(memd<4.6)&(sB<5)&~npc; log('compartments',np.bincount(comp.ravel()))
g=comp==6; lv=np.zeros(sh,np.float32); gl,ng=nd.label(nd.binary_dilation(g,iterations=22))                               # Golgi: cis next to the nucleus, trans away from it
for i in range(1,ng+1):
    m=g&(gl==i)
    if m.sum()>800: d=sN[m]; a,b=np.percentile(d,[4,96]); lv[m]=np.clip((d-a)/(b-a+1e-6),0,.999)
    else: lv[m]=.5
comp[g]=6+(lv[g]*7).astype(np.uint8); chrom=L('chrom_seg')&(sN<-wall-4); nlo=L('nucleolus_seg')&(sN<-wall-20)
NG=np.zeros(sh,np.float32)                                                                       # the grey of the scan inside the nucleolus: its dense parts, its granular mass and its pale centres
from PIL import Image as _I; _e=np.asarray(_I.open(FA+('em8c.png' if os.path.exists(FA+'em8c.png') else 'em8.png'))).astype(np.float32)[::-1].T; _e=np.repeat(np.repeat(_e,2,0),2,1)[:nx,:ny]; _e=np.pad(_e,((0,nx-_e.shape[0]),(0,ny-_e.shape[1])),mode='edge'); _w=gaussian_filter(nlo.astype(np.float32),38/h/2.355)+1e-3; _e=gaussian_filter(np.where(nlo,_e,0).astype(np.float32),38/h/2.355)/_w
if nlo.any(): _s=np.sort(_e[nlo]); NG[nlo]=np.searchsorted(_s,_e[nlo])/len(_s)
W=np.load(R+'crowd_r.npz'); SC=np.load(R+'film_scene.npz'); pal=np.array([lin(col(str(c))[0]) for c in SC['pal']]); B=np.load(R+'balls.npz'); keys=[str(k) for k in SC['keys']]; area=np.array([float((B[k+'_r']**2).sum()**.8) if k+'_c' in B else 1. for k in keys]); top=W['P'][:,2]>-34; TAB={}
for c in range(1,18):
    m=top&(W['CO']==c)
    if m.sum()>50: w=np.bincount(W['C'][m].astype(int),area[W['sid'][m].astype(int)],len(pal)); TAB[c]=(np.where(w>0)[0],w[w>0]/w.sum())
ni=SC['sid']==keys.index('nuc'); NUCC=pal[SC['C'][ni].astype(int)]; log('nucleosome colours',NUCC.mean(0).round(3)); log('colour tables',{k:len(v[0]) for k,v in TAB.items()})
LP=lin(col('#D9BE8E','#CFB182','#E2CB9E','#C9A978')); GOLC=lin(col('#3F8CF6','#8FD42A','#C6E22A','#F0D92A','#F6B62A','#F48C24','#F2652A')); n3=gaussian_filter(np.random.default_rng(3).normal(size=sh).astype(np.float32),46/h/2.355); n3/=n3.std()
TN={1:(.80,.80),2:(.85,.80)}
def tone(c,a,b): l=(c@np.array([.2126,.7152,.0722]))[:,None]; return np.clip((l+(c-l)*a)*b,0,1)
n1=gaussian_filter(np.random.default_rng(1).normal(size=sh).astype(np.float32),95/h/2.355); n2=gaussian_filter(np.random.default_rng(2).normal(size=sh).astype(np.float32),38/h/2.355); zt=-7.5-4.2*n1/n1.std()-2.6*n2/n2.std(); d=np.maximum(memd-2,0); lum=(comp>=5)&(comp!=20)
zt=np.where(comp==1,zt-9*np.exp(-d/12),np.where(comp==2,zt-9-6*np.exp(-d/22),np.where(comp==3,zt-2-6*np.exp(-d/16),np.where(lum,zt-4-6*np.exp(-d/20),zt-5)))); zt=np.clip(gaussian_filter(zt,1.),-46,1); log('relief')
outw=lambda P: (np.abs(P[:,0])>2004)|(np.abs(P[:,1])>1394); PP,RR,CC,QQ=[],[],[],[]
def put(P,r,c,q=40): k=outw(P); PP.append(P[k].astype(np.float32)); RR.append(np.asarray(r)[k].astype(np.float32)); CC.append(np.clip(np.asarray(c)[k]*255,0,255).astype(np.uint8)); QQ.append((np.full(len(P),q) if np.isscalar(q) else np.asarray(q))[k].astype(np.uint8))   # q: compartment, 30 nucleolus, 31 nucleosome, 40 membrane, 41 machine
def at(P,A): i=np.clip(((P[:,0]-x0)/h).astype(int),0,nx-1); j=np.clip(((P[:,1]-y0)/h).astype(int),0,ny-1); return A[i,j]
def lattice(p,jit=.42):
    a=np.arange(x0,x0+nx*h,p,dtype=np.float32); b=np.arange(y0,y0+ny*h,p*.866,dtype=np.float32); X,Y=np.meshgrid(a,b,indexing='ij'); X=X+(np.arange(len(b))%2*p/2)[None]; P=np.stack([X.ravel(),Y.ravel()],1); return P+rg.uniform(-jit*p,jit*p,P.shape).astype(np.float32)
for layer,(p,dz) in enumerate(((4.7,0.),(4.9,-5.2))):                                                                # the crowd, two layers deep
    P=lattice(p); k=(at(P,comp)>0)&~at(P,band)&~at(P,npc); P=P[k]; c=at(P,comp); n=len(P); C=np.zeros((n,3)); r=rg.choice([1.7,2.2,2.6,3.0,3.6,4.4],n,p=[.16,.26,.25,.17,.11,.05])
    for q in np.unique(c):
        m=c==q
        if q==20: lab_,_=nd.label(S['ves']<0) if layer==0 else (LV,0); LV=lab_; CG=col('#F28A2A','#F24A50','#E63C1E','#8C46EC','#2F5EEA','#C24CC0','#14B8A0'); C[m]=lin(CG[(at(P[m],LV)*7919)%len(CG)])*rg.uniform(.7,1.1,(m.sum(),1))
        elif q==21: C[m]=lin(col('#F6C93A')[0])*rg.uniform(.75,1.05,(m.sum(),1))
        else: t=TAB.get(int(q),TAB[1]); C[m]=pal[rg.choice(t[0],m.sum(),p=t[1])]
        if q in TN: C[m]=tone(C[m],*TN[q])
    ch,no=at(P,chrom),at(P,nlo); zc=at(P,zt)-rg.uniform(0,3,n)+dz; dm=at(P,memd); wall=(c>=5)&(c!=13)&(c!=21)&(dm<9.5); go=(c>=6)&(c<=12)&~wall      # the walls of the sacs slope down below the cut
    C[wall]=LP[rg.integers(0,4,wall.sum())]*(1.02-.040*dm[wall])[:,None]; zc[wall]=1.-1.7*dm[wall]+dz*.6; r[wall]=2.3; C[go]=np.where((rg.random(go.sum())<.42)[:,None],GOLC[c[go]-6],LP[2]*.42)*1.; zc[go]-=5; cl=at(P,n3)>-.15
    if no.any(): NO=lin(col('#F4701E','#F28A2A','#DC2058','#F04A28','#F6B25A','#B8306A')); g_=at(P[no],NG); C[no]=NO[rg.choice(len(NO),no.sum(),p=[.26,.22,.18,.16,.08,.10])]*.92; u=rg.random(no.sum()); f=(g_<.24)&(u<.78); C[np.where(no)[0][f]]=lin(col('#C2185B','#D81E6A','#8E24AA'))[rg.integers(0,3,f.sum())]; f=(g_>.84)&(u<.74); C[np.where(no)[0][f]]=lin(col('#FFD98A','#F6C04A','#F9E7B4'))[rg.integers(0,3,f.sum())]; r[no]*=1.12; zc[no]+=6-9*np.clip(1-np.abs(g_-.24)/.05,0,1)
    fl=at(P,flat); C[fl]=LP[rg.integers(0,4,fl.sum())]*rg.uniform(.86,1.02,(fl.sum(),1)); zc[fl]=-3-rg.uniform(0,2,fl.sum())+dz; r[fl]=2.4
    q=(at(P,comp)==1)&(at(P,sB)>-60)&(rg.random(n)<.16); C[q]=lin(col('#E8622A','#F08A3A','#D8A24A'))[rg.integers(0,3,q.sum())]; qq=c.copy(); qq[wall]=40; qq[fl]=40; qq[no]=30; put(np.c_[P,zc],r*(1. if layer==0 else 1.1),C*rg.uniform(.86,1.10,(n,1)),qq); log('crowd layer',layer,n)
nucl=(comp==2)&~nlo; A_=h*h*1e-6                                                                      # nucleosomes in short chains, as many per square micrometre as in the detailed window (dark and pale chromatin)
for reg,dens_ in ((nucl&chrom,2587.),(nucl&~chrom,742.)):
    ij_=np.argwhere(reg); N_=int(len(ij_)*A_*dens_); Lw=9; M_=N_//Lw; p_=np.c_[x0+(ij_[(t_:=rg.integers(0,len(ij_),M_)),0]+rg.random(M_))*h,y0+(ij_[t_,1]+rg.random(M_))*h]; an=rg.uniform(0,6.283,M_); z_=rg.uniform(-17,-3,M_); al=np.ones(M_,bool); nc_=rg.integers(0,len(NUCC),M_); out_=[]
    for k_ in range(Lw):
        ok_=al&at(p_,nucl); f_=rg.normal(size=(M_,3))*[1,1,.8]; f_/=np.linalg.norm(f_,axis=1)[:,None]; e1=np.cross(f_,[.31,.22,.93]); e1/=np.linalg.norm(e1,axis=1)[:,None]; e2=np.cross(f_,e1); c0=np.c_[p_,z_]
        for b_ in range(7): w_=0 if b_==6 else 3.4; g_=b_*1.0472; q_=c0+e1*(w_*np.cos(g_))+e2*(w_*np.sin(g_)); out_.append((q_[ok_],nc_[ok_],np.full(int(ok_.sum()),32 if b_==6 else 31)))
        an+=rg.normal(0,.75,M_); st_=rg.uniform(10.5,14.,M_); p_=p_+np.c_[np.cos(an),np.sin(an)]*st_[:,None]; z_=np.clip(z_+rg.normal(0,4.,M_),-20,3)
    q_=np.concatenate([a_[0] for a_ in out_]); c_=np.concatenate([a_[1] for a_ in out_]); put(q_,rg.uniform(3.0,3.4,len(q_)),NUCC[c_]*rg.uniform(.92,1.08,(len(q_),1)),np.concatenate([a_[2] for a_ in out_])); log('nucleosomes',M_*Lw,'balls',len(q_))
P=np.argwhere(band); m=len(P); LP=lin(col('#D9BE8E','#CFB182','#E2CB9E','#C9A978'))
for k_ in range(4): u=rg.random(m)<.80; q=np.c_[x0+(P[u,0]+rg.random(u.sum()))*h,y0+(P[u,1]+rg.random(u.sum()))*h,1.5-rg.uniform(0,2,u.sum())-k_*3.4]; put(q,rg.uniform(1.7,2.3,len(q)),LP[rg.integers(0,4,len(q))]*rg.uniform(.85,1.1,(len(q),1)))
log('lipid heads',sum(len(a) for a in PP[2:]))
def dots(mask,p,r,cols,z,jz=3.,key=None): Q=lattice(p); Q=Q[at(Q,mask)]; put(np.c_[Q,z+rg.uniform(-jz,jz,len(Q))],rg.uniform(.85,1.15,len(Q))*r,lin(col(*cols))[rg.integers(0,len(cols),len(Q))])
dots(npc,5.0,3.2,('#E0AE98','#D89A86','#EAC4B0','#8FC8E8'),-3.); dots(band&(sB>-30)&(sB<30)&(rg.random(sh)<.5),12.,3.1,('#2F5EEA','#3C8AF4','#5E4EE2','#2CBAEA','#F28A2A'),0.); dots((sB>3)&(sB<13),8.,2.7,('#2F5EEA','#3C8AF4','#5E4EE2','#2CBAEA','#C24CC0','#F2A23A'),-4.,5.); dots(band&(np.abs(S['er'])<6),19.,2.9,('#F0C8B0','#D8C8F0','#F2D8A0','#EAA08E'),1.); dots(band&(np.abs(S['mito'])<6),11.,2.8,('#F07858','#2FC4AE','#F2B84A'),-1.); dots(band&(np.abs(S['lyso'])<6),12.,3.2,('#F7A02C','#5B2BD0'),-1.)
for lv_,cs in enumerate((('#3F8CF6',),('#8FD42A',),('#C6E22A',),('#F0D92A',),('#F6B62A',),('#F48C24',),('#F2652A',))): dots(band&(np.abs(S['gol'])<6)&(nd.maximum_filter(np.where(g,comp,0),5)==6+lv_),9.,3.0,cs,-1.)
ri=L('ribo_seg')&(comp==1); l,n=nd.label(ri); s=np.bincount(l.ravel()); i=np.where((s[1:]>8)&(s[1:]<120))[0]+1; c=np.array(nd.center_of_mass(ri,l,i)); c=np.c_[x0+c[:,0]*h,y0+c[:,1]*h]; F=lambda n: np.array([[np.cos(2.39996*k)*np.sqrt(1-(1-2*(k+.5)/n)**2),np.sin(2.39996*k)*np.sqrt(1-(1-2*(k+.5)/n)**2),1-2*(k+.5)/n] for k in range(n)]); u=F(16)*8.2; Q=(np.c_[c,np.full(len(c),-9.)][:,None]+u[None]).reshape(-1,3); near=np.abs(at(c,S['er']))<24; cl_=0; cl=np.where(near[:,None],lin(col('#D9C6E8'))[0],lin(col('#3E9CF6'))[0]); put(Q,np.full(len(Q),5.),np.repeat(cl,16,0)*rg.uniform(.9,1.1,(len(Q),1)),41); log('ribosomes',len(c))
mt=L('mt-out_seg')&(comp==1); Q=np.argwhere(nd.binary_dilation(mt)); Q=Q[rg.random(len(Q))<.5]; put(np.c_[x0+(Q[:,0]+.5)*h,y0+(Q[:,1]+.5)*h,-rg.uniform(0,8,len(Q))],np.full(len(Q),2.6),np.tile(lin(col('#E8DCB8')),(len(Q),1)))
P,r,c,q=np.concatenate(PP),np.concatenate(RR),np.concatenate(CC),np.concatenate(QQ); np.savez(FA+'pts.npz',P=P,r=r,c=c,q=q); np.savez_compressed(FA+'comp.npz',comp=comp,band=nd.binary_dilation(band,iterations=1),chrom=chrom,nlo=nlo,x0=x0,y0=y0,h=h); log('balls',len(P),'saved')
FC=lin(col('#000000','#3A3024','#1B1C38','#16285E','#5E4628','#4A1426')); F=np.zeros(sh+(3,),np.float32); F[:]=lin(col('#2A2620')[0]); 
for k in range(1,6): F[comp==k]=FC[k]
F[(comp>=6)&(comp<=12)]=lin(col('#4A3A1C')[0]); F[comp==13]=lin(col('#5A170C')[0]); F[nlo]=lin(col('#5A2414')[0]); F[band]=lin(col('#B89C70')[0]); from PIL import Image; srgb=lambda a: np.where(a<=.0031308,a*12.92,1.055*np.maximum(a,1e-9)**(1/2.4)-.055); al=(sB<3)&~((np.abs(x0+(np.arange(nx)+.5)*h)<2000)[:,None]&(np.abs(y0+(np.arange(ny)+.5)*h)<1390)[None]); Image.fromarray(np.dstack([(srgb(F)*255).astype(np.uint8),(al*255).astype(np.uint8)]).transpose(1,0,2)[::-1]).save(FA+'floor.png')
E_=np.array(Image.open(FA+('em8c.png' if os.path.exists(FA+'em8c.png') else 'em8.png'))).astype(np.float32); e=E_[::-1].T; e=np.repeat(np.repeat(e,2,0),2,1)[:nx,:ny] if e.shape[0]*2>=nx else np.pad(np.repeat(np.repeat(e,2,0),2,1),((0,max(0,nx-2*e.shape[0])),(0,max(0,ny-2*e.shape[1]))),mode='edge')[:nx,:ny]; e=gaussian_filter(e,1.); a=np.clip((3-sB)/6+.5,0,1); Image.fromarray(np.dstack([e,a*255]).astype(np.uint8).transpose(1,0,2)[::-1],'LA').save(FA+'em_face.png'); log('floor and microscope pictures')
