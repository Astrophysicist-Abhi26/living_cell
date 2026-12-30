# relief8.py — the cut is not a flat plane: the crowd is lowered where something should be seen (along membranes, around microtubules, centrioles, pores, ribosomes on a message), and rolls gently elsewhere.
# writes relief.npz (height field zt, nm) and crowd_r.npz (the packed crowd below that surface)
import numpy as np, json, os, time; from scipy.ndimage import gaussian_filter, distance_transform_edt as edt
R=os.path.expanduser('~/living_cell/real/'); T0=time.time(); log=lambda *a: print(f'{time.time()-T0:6.1f}s',*a,flush=True); rg=np.random.default_rng(4)
Z=np.load(R+'crowd_in.npz'); lab,h=Z['lab'],float(Z['h']); x0,y0,z0=float(Z['x0']),float(Z['y0']),float(Z['z0']); zc=z0+np.arange(lab.shape[2])*h; k0=int(np.argmin(np.abs(zc+4))); L=lab[:,:,k0]; nx,ny=L.shape; S=np.load(R+'film_scene.npz'); T=np.load(R+'film_tubes.npz'); live=json.load(open(R+'live8.json')); keys=[str(k) for k in S['keys']]; KI={k:i for i,k in enumerate(keys)}; kinds=[str(k) for k in S['kinds']]; log('grid',L.shape,'h',h,'kinds',len(kinds))
def noise(cl,sd): n=gaussian_filter(np.random.default_rng(sd).normal(size=L.shape).astype(np.float32),cl/h/2.355); return n/n.std()
base=-7.5-4.2*noise(95,1)-2.6*noise(38,2)                                                             # gently rolling
mem=(L==0); d=edt(~mem)*h                                                                                 # distance to the nearest membrane in the plane of the cut
cyt=np.isin(L,(1,17)); nuc=L==2; mat=L==3; lum=~cyt&~nuc&~mat&(L!=16)&(L!=0)
zt=base.copy(); zt[cyt]-=(17*np.exp(-np.maximum(d-2,0)/15))[cyt]; zt[lum]-=(11*np.exp(-np.maximum(d-2,0)/20)+4)[lum]; zt[mat]-=(9*np.exp(-np.maximum(d-2,0)/16)+2)[mat]; zt[nuc]-=(13+12*np.exp(-np.maximum(d-2,0)/22))[nuc]
def stamp(P,depth,r0,r1):
    """lower the surface to depth within r0 of the points, easing back by r1"""
    global zt; m=np.ones(L.shape,bool); i=np.clip(np.round((P[:,0]-x0)/h-.5).astype(int),0,nx-1); j=np.clip(np.round((P[:,1]-y0)/h-.5).astype(int),0,ny-1); m[i,j]=False; q=edt(m)*h; w=np.clip((r1-q)/(r1-r0),0,1); w=w*w*(3-2*w); zt=np.where(q<r1,np.minimum(zt,zt*(1-w)+depth*w),zt)
P,sid,KD=S['P'],S['sid'].astype(int),S['KD']; top=P[:,2]>-34; nm=lambda *k: np.isin(sid,[KI[a] for a in k if a in KI])
trk=np.array(live['mt'][0]['trk']); stamp(np.repeat(trk[:,:2],1,0),-23,17,62); tp=np.array(live['mt'][0]['tip']); e_=tp[-1]-tp[-2]; e_/=np.linalg.norm(e_); stamp(np.r_[tp[:,:2],[(tp[-1]+e_*q)[:2] for q in (8,16,24,32)]],-23,17,62); log('main microtubule and its growing end')
c=np.array(live['cen'][0]); e=np.array(live['cen'][1]); a=np.linspace(0,2*np.pi,400); u=np.cross(e,[0,0,1.]); u/=np.linalg.norm(u); v=np.cross(e,u); s0=(0-c[2])/e[2]; ring=np.concatenate([(c+e*s0)[:2]+rr*(np.cos(a)[:,None]*u[:2]+np.sin(a)[:,None]*v[:2]) for rr in np.arange(0,132,5)]); stamp(ring,-40,14,70)
c2,e2=np.array(live['cen2'][0]),np.array(live['cen2'][1]); q=np.concatenate([c2+e2*t+np.array([-e2[1],e2[0],0])*w for t in np.linspace(-90,90,60) for w in np.linspace(-110,110,40)[:,None]]) if False else np.array([c2[:2]+e2[:2]*t+np.array([-e2[1],e2[0]])*w for t in np.linspace(-90,90,50) for w in np.linspace(-112,112,50)]); stamp(q,-36,8,64); log('centrioles')
tub=nm('tub')&top; far=np.ones(len(P),bool); pt=P[tub]; stamp(pt[:,:2],-17,13,46); log('other microtubules',len(pt))
rib=nm('ribo','rib','r80')&(P[:,2]>-30)
if rib.any(): stamp(P[rib][:,:2],-17,14,34)
BK=[]                                                                                                  # around the nuclear baskets: a hollow free of chromatin, deep enough to see the eight filaments run down to their ring
for p in live['pores']:
    cc,nn=np.array(p['c']),-np.array(p['n']); sd=np.array([-nn[1],nn[0]])/np.hypot(nn[0],nn[1])
    for q in np.arange(20,122,5.): e=cc+nn*q; w_=48-30*min(1,max(0,(q-22)/95))**1.5; BK.append((np.array([e[:2]+sd*w for w in np.linspace(-w_,w_,16)]),float(np.clip(e[2]-w_*.62-3,-74,-24))))
    for a_,b_ in BK[-21:]: stamp(a_,max(b_,-46.),8,30)
for p in live['pores']: cc=np.array(p['c']); stamp(np.array([[cc[0]+dx,cc[1]+dy] for dx in np.linspace(-58,58,14) for dy in np.linspace(-58,58,14) if dx*dx+dy*dy<58**2]),-27,12,66)
coat=nm('clath','copi','ap2')&(P[:,2]>-60)
if coat.any(): stamp(P[coat][:,:2],-20,10,40)
c3=live['ccv']; stamp(np.array([[c3[0]+rr*np.cos(q),c3[1]+rr*np.sin(q)] for rr in np.arange(0,50,5) for q in np.linspace(0,6.283,60)]),-34,10,62)                # around the whole clathrin cage
E_=live['endo']; stamp(np.array([[E_[0]+a_,E_[1]+b_] for a_ in np.linspace(-60,60,16) for b_ in np.linspace(0,110,14)]),-24,10,60)
zt=np.maximum(zt,-46)
for a_,b_ in BK: stamp(a_,b_,5,26)
zt=gaussian_filter(zt,7/h/2.355*1.); zt=np.minimum(zt,1.); np.savez(R+'relief.npz',zt=zt.astype(np.float32),x0=x0,y0=y0,h=h); log('relief: percentiles',np.percentile(zt,[1,10,50,90,99]).round(1))
W=np.load(R+'crowd.npz'); B=np.load(R+'balls.npz'); rad=np.array([float((np.linalg.norm(B[k+'_c'],axis=1)+B[k+'_r']).max()) if k+'_c' in B else 1. for k in keys]); p=W['P']; i=np.clip(((p[:,0]-x0)/h-.5).round().astype(int),0,nx-1); j=np.clip(((p[:,1]-y0)/h-.5).round().astype(int),0,ny-1); keep=p[:,2]+.45*rad[W['sid']]<zt[i,j]; np.savez(R+'crowd_r.npz',**{k:W[k][keep] for k in W.files}); log('crowd',len(keep),'->',int(keep.sum()))
from PIL import Image; im=np.clip((zt.T[::-1]+46)/47*255,0,255).astype(np.uint8); Image.fromarray(im).save(R+'out/relief.png')
