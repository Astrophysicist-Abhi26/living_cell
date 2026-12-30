# webbig8.py — light meshes of the very large assemblies, from their atoms on a coarse grid
import numpy as np, os, json; from scipy import ndimage as nd; from skimage import measure; from scipy.spatial import cKDTree; import fast_simplification as fs; from multiprocessing import Pool
H=os.path.expanduser('~/living_cell/'); O=H+'real/web/'
def one(a):
    k,h,sg,nf=a; d=np.load(H+f'atoms/{k}.npz'); X=d['X'].astype(np.float32)*.004; g=d['g'] if 'g' in d.files else np.zeros(len(X),int); lo=X.min(0)-3*h; n=np.ceil((X.max(0)-lo)/h).astype(int)+4; i=np.round((X-lo)/h).astype(int); f=np.zeros(n,np.float32); np.add.at(f,(i[:,0],i[:,1],i[:,2]),1.); f=nd.gaussian_filter(f,sg/h); lv=np.percentile(f[i[:,0],i[:,1],i[:,2]],12)*.62; v,t,_,_=measure.marching_cubes(f,lv); v=v*h+lo; n0=len(t); T=cKDTree(X[::3]); out={}
    for q,m in enumerate((nf,int(nf*.3))): a_,b_=fs.simplify(v.astype(np.float32),t.astype(np.int32),target_reduction=max(0.,1-m/len(t)),agg=7); c=T.query(a_)[1]; out[f'v{q}'],out[f'f{q}'],out[f'g{q}']=np.asarray(a_,np.float32),np.asarray(b_,np.int32),np.asarray(g)[::3][c].astype(np.uint8)
    for q in (0,1):                                                                                       # shade of the hollows: share of the neighbourhood that is filled
        ff=nd.gaussian_filter((f>lv).astype(np.float32),2.2/h); j=np.clip(np.round((out[f'v{q}']-lo)/h).astype(int),0,n-1); s=ff[j[:,0],j[:,1],j[:,2]]; out[f'a{q}']=np.clip(255*(1.12-1.05*np.clip((s-.30)/.5,0,1)),70,255).astype(np.uint8)
    r=float(np.linalg.norm(X,axis=1).max())+.3; np.savez(O+f'm_{k}.npz',r=r,**out); return k,r,n0,len(out['f0']),len(out['f1'])
if __name__=='__main__':
    J=[(f'npc{i}',.9,.55,42000) for i in range(5)]+[('dynact',.55,.42,9000)]
    with Pool(6) as p: print(*p.map(one,J,chunksize=1),sep='\n')
    os.system(f'cd {O} && rm -f web.tar && tar cf web.tar web_crowd.npz need.json made.json m_*.npz && ls -la web.tar')
