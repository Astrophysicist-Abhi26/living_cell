# obl.py — samples the HeLa labels on any plane or slab, reading only the blocks it crosses. frame: origin O (um), u along the picture, v up (cell height), w towards the viewer
import numpy as np, sys, time; from PIL import Image; from hela import *; from sec0 import C
from concurrent.futures import ThreadPoolExecutor as TP
UM=VOX/1e3
def frame(O,th): u=np.array([np.cos(th),0,np.sin(th)]); v=np.array([0,1.,0]); return np.array(O,float),u,v,np.cross(u,v)
def points(F,U,V,W,h): O,u,v,w=F; a=[np.arange(r[0],r[1]-1e-9,h) for r in (U,V,W)]; return O+a[0][:,None,None,None]*u+a[1][None,:,None,None]*v+a[2][None,None,:,None]*w
def sample(names,P,s=0,threads=6):
    """nearest label values at world points P (um, any shape x3); dict name -> uint8"""
    S=UM*2**s; I=np.floor(P/S).astype(np.int32); sh=I.shape[:-1]; I=I.reshape(-1,3); ok=((I>=0)&(I<np.array(DIM[s]))).all(1); B=BS[s]; q=np.where(ok[:,None],I//B,0); key=q[:,0]*1000000+q[:,1]*1000+q[:,2]; key[~ok]=-1; order=np.argsort(key,kind='stable'); ks,st=np.unique(key[order],return_index=True); st=np.r_[st,len(order)]; out={n:np.zeros(len(I),np.uint8) for n in names}; jobs=[(n,k,order[a:b]) for n in names for k,a,b in zip(ks,st[:-1],st[1:]) if k>=0]
    def f(j):
        n,k,ix=j; g=(k//1000000,k//1000%1000,k%1000); b=block(f'{D}{n}/s{s}/{g[0]}/{g[1]}/{g[2]}')
        if b is None: return
        L=I[ix]-np.array(g)*B; m=(L<np.array(b.shape)).all(1); r=b[L[m,0],L[m,1],L[m,2]]; out[n][ix[m]]=r if 'class' in n else r>0
    with TP(threads) as ex: list(ex.map(f,jobs))
    return {n:v.reshape(sh) for n,v in out.items()}
def picture(F,U,V,h=.004,s=0,z=0.):
    P=points(F,U,V,(z,z+h),h)[:,:,0]; L=sample(['ecs_seg']+[n for n,_ in C],P,s); im=np.zeros(P.shape,np.uint8); im[:]=(46,43,32); im[L['ecs_seg']>0]=(8,8,12)
    for n,c in C: im[L[n]>0]=c
    return Image.fromarray(im.transpose(1,0,2)[::-1])
if __name__=='__main__':
    O=(24.76,1.43,14.94)
    for d in sys.argv[1:]: t=time.time(); picture(frame(O,np.radians(float(d))),(-3.2,2.8),(-1.3,2.1)).save(f'out/hela/o{d}.png'); print(d,time.time()-t,flush=True)
