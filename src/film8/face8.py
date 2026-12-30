# face8.py em|labels|points — the whole cut face of the cell, 33 um wide: the microscope image, the labels, and one ball per molecule where the detailed window ends
import sys, os, time; HOME=os.path.expanduser('~/living_cell'); sys.path.insert(0,HOME); os.chdir(HOME); import numpy as np, struct, gzip, json, math; from hela import *; from obl3 import pframe; from obl import points as grid, sample; from s3 import get; from concurrent.futures import ThreadPoolExecutor as TP; from scipy import ndimage as nd
T0=time.time(); log=lambda *a: print(f'{time.time()-T0:6.1f}s',*a,flush=True); F=pframe(32,48,.10); X=(-20600.,14600.); Y=(-1700.,7200.); UU=(X[0]/1e3-.67,X[1]/1e3-.67); VV=(Y[0]/1e3-.40,Y[1]/1e3-.40); UM=VOX/1e3; OUT='/media/user/Elements/living_cell/face/'; os.makedirs(OUT,exist_ok=True)
def em():
    P=grid(F,UU,VV,(-.008,.0159),.008); log('samples',P.shape); S=UM*2; I=np.floor(P/S).astype(np.int32); sh=I.shape[:-1]; I=I.reshape(-1,3); ok=((I>=0)&(I<np.array(DIM[1]))).all(1); q=I//64; k=q[:,0]*1000000+q[:,1]*1000+q[:,2]; k[~ok]=-1; o=np.argsort(k,kind='stable'); ks,st=np.unique(k[o],return_index=True); st=np.r_[st,len(o)]; out=np.zeros(len(I),np.uint16); log('blocks',len(ks)); os.makedirs(OUT+'em',exist_ok=True)
    def f(j):
        if ks[j]<0: return 0
        g=(ks[j]//1000000,ks[j]//1000%1000,ks[j]%1000); fn=f'{OUT}em/{g[0]}_{g[1]}_{g[2]}'
        if os.path.exists(fn): b=open(fn,'rb').read()
        else:
            b=get(f'jrc_hela-2/jrc_hela-2.n5/em/fibsem-uint16/s1/{g[0]}/{g[1]}/{g[2]}',90,5)
            if b is None: return 0
            open(fn,'wb').write(b)
        d=struct.unpack('>III',b[4:16]); a=np.frombuffer(gzip.decompress(b[16:]),'>u2').reshape(d[::-1]).transpose(2,1,0); ix=o[st[j]:st[j+1]]; L=I[ix]-np.array(g)*64; w=(L<np.array(a.shape)).all(1); out[ix[w]]=a[L[w,0],L[w,1],L[w,2]]; return len(b)
    with TP(40) as ex: n=sum(ex.map(f,range(len(ks))))
    a=out.reshape(sh); np.save(OUT+'em8.npy',a); log('MB',n/1e6,a.shape); m=a.astype(float); c=(m>0).sum(2); m=m.sum(2)/np.maximum(c,1); lo,hi=np.percentile(m[c>0],[.5,99.5]); im=255*(1-np.clip((m-lo)/(hi-lo),0,1)); im[c==0]=255; from PIL import Image; Image.fromarray(im.T[::-1].astype(np.uint8)).save(OUT+'em8.png'); log(lo,hi)
N='ecs_seg pm_seg nucleus_seg chrom_seg nhchrom_seg nucleolus_seg ne_seg np_seg er_seg eres_seg golgi_seg vesicle_seg endo_seg lyso_seg ld_seg mito_seg mito-mem_seg mt-out_seg cent_seg ribo_seg'.split()
def labels():
    c4=np.load('real/cell_s4.npy'); out={}; h=.004; us=np.arange(UU[0],UU[1]-1e-9,h); step=1100; parts=[]
    for a in range(0,len(us),step):
        P=grid(F,(us[a],us[min(a+step,len(us))-1]+h*.5),VV,(-.004,-.0001),h)[:,:,0]; L=sample(N,P,0,14); I=np.floor(P/(UM*16)).astype(int); ok=((I>=0)&(I<np.array(c4.shape))).all(-1); I=np.where(ok[...,None],I,0); L['cell']=(c4[I[...,0],I[...,1],I[...,2]]&ok).astype(np.uint8); parts.append(L); log('columns',a,P.shape[:2])
    Z={k:np.packbits(np.concatenate([p[k]>0 for p in parts]),axis=1) for k in parts[0]}; sh=sum(p['cell'].shape[0] for p in parts),parts[0]['cell'].shape[1]; np.savez_compressed(OUT+'lab4.npz',shape=np.array(sh),x0=X[0],y0=Y[0],h=4.,**Z); log('saved',sh)
if __name__=='__main__': [globals()[k]() for k in sys.argv[1:]]
