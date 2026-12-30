# cell8.py — the whole HeLa cell of the scan: takes the main cell apart from its neighbours and makes its outer surface (nm, in the frame of the cut: x along the cut, y up, z towards the viewer)
import sys, os, time; sys.path.insert(0,os.path.expanduser('~/living_cell')); os.chdir(os.path.expanduser('~/living_cell')); import numpy as np; from hela import *; from obl3 import pframe; from scipy import ndimage as nd; from skimage.segmentation import watershed; from skimage import measure; from multiprocessing import Pool
T0=time.time(); log=lambda *a: print(f'{time.time()-T0:6.1f}s',*a,flush=True); O,U_,V_,W_=pframe(32,48,.10); UM=VOX/1e3
def to_scene(P): d=P-O; return np.stack([(d@U_+.67)*1e3,(d@V_+.40)*1e3,(d@W_)*1e3],-1)
def main_cell():
    Z=np.load('out/hela/s4.npz'); ecs,pm,nuc=[Z[k].astype(bool) for k in ('ecs_seg','pm_seg','nucleus_seg')]; some=np.zeros(ecs.shape,bool)
    for k in Z.files:
        if k!='ecs_seg': some|=Z[k].astype(bool)
    log('volume',ecs.shape); inn=~ecs&~pm; L,n=nd.label(nuc|Z['chrom_seg'].astype(bool)|Z['nucleolus_seg'].astype(bool)); sz=np.bincount(L.ravel()); sz[0]=0; big=np.argsort(-sz)[:6]; um=UM*16; info=[(int(b),int(sz[b]),(np.array(nd.center_of_mass(L==b))*um).round(1).tolist()) for b in big]; print(info)
    c=np.array([24.8,3.5,15.]); d=[np.linalg.norm(np.array(i[2])-c) if i[1]>4000 else 1e9 for i in info]; me=info[int(np.argmin(d))][0]; M=np.zeros(ecs.shape,np.int32); M[L==me]=1
    for b in big:
        if b!=me and sz[b]>300: M[L==b]=2
    near=nd.binary_dilation(some|ecs,iterations=1); bg=~near; B,nb=nd.label(bg); s=np.bincount(B.ravel()); s[0]=0; M[(B>0)&(s[B]>3000)]=3; log('background blocks',int((M==3).sum()))
    D=nd.distance_transform_edt(inn,sampling=um*1e3); lab=watershed(-np.minimum(D,900),M,mask=inn|(M>0)); log('watershed',np.bincount(lab.ravel())[:5]); cell=lab==1; C,n=nd.label(cell); cell=C==np.bincount(C.ravel())[1:].argmax()+1; cell=nd.binary_dilation(cell,iterations=1)&~ecs; cell=nd.binary_fill_holes(cell); p=np.argwhere(cell); log('cell',cell.sum()*np.prod(um),'um3; box um',(p.min(0)*um).round(1),(p.max(0)*um).round(1)); np.save('real/cell_s4.npy',cell); return cell
def surface(cell):
    um4=UM*16; hi=np.argwhere(nd.binary_dilation(cell,iterations=3)); a,b=hi.min(0),hi.max(0)+1; a4,b4=np.maximum(a,0),np.minimum(b,cell.shape); lo,up=a4*4,np.minimum(b4*4,DIM[2]); log('box at 16 nm',lo,up); near=nd.binary_dilation(cell,iterations=2)[a4[0]:b4[0],a4[1]:b4[1],a4[2]:b4[2]]
    F=[]; st=256                                                                       # solid fraction of 32-nm cells, from the 16-nm labels
    for i in range(lo[0],up[0],st):
        j=min(i+st,up[0]); e=box('ecs_seg',2,(i,lo[1],lo[2]),(j,up[1],up[2]))>0; q=near[(i-lo[0])//4:(j-lo[0]+3)//4]; q=q.repeat(4,0).repeat(4,1).repeat(4,2)[:e.shape[0],:e.shape[1],:e.shape[2]]; s=(~e&q); n=[x//2*2 for x in s.shape]; s=s[:n[0],:n[1],:n[2]].reshape(n[0]//2,2,n[1]//2,2,n[2]//2,2).mean((1,3,5)).astype(np.float32); F.append(s)
    f=np.concatenate(F); log('field',f.shape); L,n=nd.label(f>.5); sz=np.bincount(L.ravel()); sz[0]=0; k=sz.argmax(); f=np.where((L==k)|(nd.binary_dilation(L==k)&(L==0)),f,0.); f=nd.gaussian_filter(np.pad(f,3),.75); np.save('real/cell_f.npy',f.astype(np.float16)); return f,lo
def tri(a): f,i=a; v,t,_,_=measure.marching_cubes(f,.5); return v+[i,0,0],t
def mesh(f,lo):
    jobs=[(f[i:min(i+65,len(f))],i) for i in range(0,len(f)-1,64) if f[i:i+65].max()>.5>f[i:i+65].min()]
    with Pool(12) as p: out=p.map(tri,jobs)
    V,T,n=[],[],0
    for v,t in out: V.append(v); T.append(t+n); n+=len(v)
    v,t=np.concatenate(V),np.concatenate(T); k=np.round(v*64).astype(np.int64); key=k[:,0]*(1<<42)+k[:,1]*(1<<21)+k[:,2]; _,ix,inv=np.unique(key,return_index=True,return_inverse=True); v,t=v[ix],inv[t]; t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])]; w=((v-3+.5)*2+lo)*(UM*4); P=to_scene(w).astype(np.float32); log('mesh',P.shape,t.shape,'x',P[:,0].min(),P[:,0].max(),'y',P[:,1].min(),P[:,1].max(),'z',P[:,2].min(),P[:,2].max()); np.savez('real/cell_mesh.npz',v=P,f=t.astype(np.int32))
if __name__=='__main__': c=main_cell(); f,lo=surface(c); np.save('real/cell_lo.npy',lo); mesh(f,lo)
