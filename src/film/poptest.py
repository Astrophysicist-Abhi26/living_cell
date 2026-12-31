# poptest8.py — looks for molecules that appear or vanish in view, or jump, in the recorded shots
import numpy as np, json, sys, glob, math; from scipy.spatial import cKDTree
ZL=float(sys.argv[1]) if len(sys.argv)>1 else -55.; TAN=math.tan(math.radians(15))
def cam(v): x,y,z,D,t,a=v; t=max(t,.0016); st,ct,sa,ca=math.sin(t),math.cos(t),math.sin(a),math.cos(a); off=np.array([st*sa,-st*ca,ct]); r=np.array([ca,sa,0.]); f=-off; return np.array([x,y,z])+off*D,r,np.cross(r,f),f
def vis(P,v,m=0.): C,r,u,f=cam(v); d=P-C; z=d@f; return (np.abs(d@r)<z*TAN*16/9+m)&(np.abs(d@u)<z*TAN+m)&(z>0)
for p in sorted(glob.glob('rec2/film/clips/*.json')):
    J=json.load(open(p)); n=J['n']; a=np.fromfile(p[:-5]+'.bin',np.float32); nm,nt=sum(J['cm']),sum(J['ct']); M=a[:nm*12].reshape(-1,12); B=a[(nm+nt)*12:].reshape(-1,7); om=np.r_[0,np.cumsum(J['cm'])]; ob=np.r_[0,np.cumsum(J['cb'])]; ap=va=0; big=0.; ex=[]
    for f in range(n-1):
        A,E=M[om[f]:om[f+1]],M[om[f+1]:om[f+2]]; v=J['views'][f]; lim=max(9.,.02*v[3])
        for X,Y,k in ((A,E,'va'),(E,A,'ap')):
            q=vis(X[:,1:4],v)&(X[:,3]>ZL)&(X[:,8]>.15)
            for s in np.unique(X[q,0]):
                x=X[q&(X[:,0]==s),1:4]; y=Y[(Y[:,0]==s)&(Y[:,8]>.05),1:4]; d=cKDTree(y).query(x)[0] if len(y) else np.full(len(x),99.); c=int((d>lim).sum())
                if c: ex.append((f,k,J['keys'][int(s)],x[d>lim][0].round().tolist())); (ap:=ap+c) if k=='ap' else (va:=va+c)
                g=d[d<=lim]; big=max(big,float(g.max()) if len(g) else 0)
        b0,b1=B[ob[f]:ob[f+1]],B[ob[f+1]:ob[f+2]]
        for X,Y,k in ((b0,b1,'va'),(b1,b0,'ap')):
            for b in X:
                if b[2]>-98-b[3] and vis(b[None,:3],v,b[3])[0] and (not len(Y) or np.linalg.norm(Y[:,:3]-b[:3],axis=1).min()>9): ex.append((f,k,'vesicle',b[:3].round().tolist()))
    print(f"{J.get('id',p.split('/')[-1][:-5]):12s} {n} frames: appear {ap}, vanish {va}; largest step {big:.1f} nm", ex[:5])
