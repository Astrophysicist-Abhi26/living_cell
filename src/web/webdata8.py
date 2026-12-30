# webdata8.py — what the live page needs from the real cell: the upper layer of the crowd, and light meshes of every molecule that shows
import numpy as np, json, os, sys; from multiprocessing import Pool; import fast_simplification as fs; from scipy.spatial import cKDTree
H=os.path.expanduser('~/living_cell/'); R=H+'real/'; O=R+'web/'; os.makedirs(O,exist_ok=True)
DEEP,NSP=20.,112                                                                                        # how deep the drawn layer of the crowd is (nm); how many kinds of protein it uses
LIVE='kinesin kin dyn dynact tub ribo rib trna tnf clath ap2 dnm hsc70 tfr tf ran impab crm1 mrnp mrnp2 ejc splice pol2 atps rotor atpm copi gturc actin pabp hsp60 serca ca glut nuc hnrnp eno'.split()
S=np.load(R+'film_scene.npz'); W=np.load(R+'crowd_r.npz'); rl=np.load(R+'relief.npz'); keys=[str(k) for k in S['keys']]; rad=S['rad']; v5=set(json.load(open(O+'v5keys.json')))
P=W['P']; zt=rl['zt']; h=float(rl['h']); x0,y0=float(rl['x0']),float(rl['y0']); i=np.clip(((P[:,0]-x0)/h-.5).round().astype(int),0,zt.shape[0]-1); j=np.clip(((P[:,1]-y0)/h-.5).round().astype(int),0,zt.shape[1]-1); d=zt[i,j]-P[:,2]; m=(d<DEEP)&(np.abs(P[:,0])<2006)&(np.abs(P[:,1])<1396); sid=W['sid'][m].astype(int); CO=W['CO'][m]; n=np.bincount(sid,minlength=len(keys)); top=np.argsort(-n)[:NSP]; use=np.zeros(len(keys),bool); use[top]=n[top]>0
fixed=np.unique(S['sid']); use[fixed]=True; new=sid.copy()
for c in np.unique(CO):                                                                                 # rare kinds are drawn as the most similar frequent one of the same compartment
    q=np.where(CO==c)[0]; k=np.unique(sid[q]); good=np.array([a for a in k if use[a]]); bad=[a for a in k if not use[a]]
    if not len(good): good=np.where(use)[0]
    for a in bad: new[q[sid[q]==a]]=good[np.argmin(np.abs(np.log(rad[good]/rad[a])))]
print('crowd',m.sum(),'kinds',len(np.unique(sid)),'->',len(np.unique(new)),'molecules drawn as a similar kind',int((new!=sid).sum())); need=sorted(set(keys[a] for a in np.unique(np.r_[new,fixed]))); print('kinds in all',len(need))
np.savez(O+'web_crowd.npz',P=np.round(P[m]*4).astype(np.int16),sid=new.astype(np.uint16),C=W['C'][m],CO=CO,CA=W['CA'][m],keys=np.array(keys)); json.dump(need,open(O+'need.json','w'))
PAL9=['#CFC4B2','#EFE8DA','#E3D8C6','#E2937C','#B9A795','#A8968A','#D98C76','#F2C9A6','#C7B79C']
def lin(h_): return np.array([int(h_[i:i+2],16)/255 for i in (1,3,5)])
def simp(v,f,nf): r=max(0.,1-nf/len(f)); a,b=fs.simplify(v.astype(np.float32),f.astype(np.int32),target_reduction=r,agg=4) if r>0 else (v,f); return np.asarray(a,np.float32),np.asarray(b,np.int32)
def one(k):
    d=np.load(H+f'mesh/{k}.npz'); v,f=d['v'].astype(np.float32),d['f'].astype(np.int32); r=float(np.linalg.norm(v,axis=1).max()); big=k.startswith('npc'); nf=44000 if big else int(np.clip(620*r**.95,1500,9000)); out={}; T=cKDTree(v); lv=[]
    for t in ([nf] if nf<=2600 else [nf,int(nf*.30)]): a,b=simp(v,f,t); q=T.query(a)[1]; lv.append((a,b,q))
    for n_,(a,b,q) in enumerate(lv): out[f'v{n_}'],out[f'f{n_}'],out[f'a{n_}']=a,b,d['a'][q]; out[f'c{n_}']=d['c'][q].astype(np.float32)
    np.savez(O+f'm_{k}.npz',r=r,**out); return k,r,[len(b) for a,b,q in lv]
if __name__=='__main__':
    todo=[k for k in sorted(set(need)|{k for k in LIVE if os.path.exists(H+f'mesh/{k}.npz')}) if k not in v5]; print('meshes to make',len(todo))
    with Pool(14) as p: res=p.map(one,todo,chunksize=1)
    print('triangles',sum(r[2][0] for r in res)); print([r for r in res if r[1]>12][:30]); json.dump([[k,r,n_] for k,r,n_ in res],open(O+'made.json','w')); os.system(f'cd {O} && rm -f web.tar && tar cf web.tar web_crowd.npz need.json made.json m_*.npz && ls -la web.tar')
