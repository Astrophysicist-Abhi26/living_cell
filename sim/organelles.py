
"""Step 2, larger scale: how much mitochondria, ER tubes and other organelles lengthen the way of a small protein.
A point walks among fixed, impenetrable bodies in a periodic box. Units: nm. Bodies are capsules (axis a-b, radius r)."""
import numpy as np, numba as nb
@nb.njit(cache=True)
def cdist2(p,a,d,L):                       # squared distance of p to the axis a + s d, s in 0..1, periodic
    w0=p[0]-a[0]-d[0]*.5; w1=p[1]-a[1]-d[1]*.5; w2=p[2]-a[2]-d[2]*.5
    w0-=L*np.rint(w0/L); w1-=L*np.rint(w1/L); w2-=L*np.rint(w2/L); dd=d[0]**2+d[1]**2+d[2]**2
    s=0. if dd==0 else max(-.5,min(.5,(w0*d[0]+w1*d[1]+w2*d[2])/dd)); return (w0-s*d[0])**2+(w1-s*d[1])**2+(w2-s*d[2])**2
@nb.njit(cache=True)
def grid(A,D,R,L,nc,cap):
    n=np.zeros(nc**3,np.int64); G=np.full((nc**3,cap),-1,np.int64); w=L/nc; p=np.zeros(3); hd=w*np.sqrt(3)/2
    for c in range(nc**3):
        p[0]=(c//(nc*nc)+.5)*w; p[1]=(c//nc%nc+.5)*w; p[2]=(c%nc+.5)*w
        for j in range(len(R)):
            if cdist2(p,A[j],D[j],L)<(R[j]+hd)**2 and n[c]<cap: G[c,n[c]]=j; n[c]+=1
    return n,G
@nb.njit(cache=True)
def inside(p,A,D,R,L,nc,n,G):
    w=L/nc; c=(int(p[0]/w)%nc*nc+int(p[1]/w)%nc)*nc+int(p[2]/w)%nc
    for k in range(n[c]):
        j=G[c,k]
        if cdist2(p,A[j],D[j],L)<R[j]**2: return True
    return False
@nb.njit(cache=True)
def walk(A,D,R,L,nc,n,G,h,steps,every,N,seed):
    np.random.seed(seed); nf=steps//every+1; X=np.zeros((nf,N,3)); F=np.zeros((nf,N,3)); p=np.zeros(3); q=np.zeros(3); tr=0; ins=0
    for i in range(N):
        while True:
            for k in range(3): p[k]=np.random.random()*L
            tr+=1
            if not inside(p,A,D,R,L,nc,n,G): break
            ins+=1
        x=np.zeros(3); f=np.zeros(3)
        for s in range(1,steps+1):
            d=np.random.normal(0.,h,3); f+=d
            for k in range(3): q[k]=(p[k]+d[k])%L
            if not inside(q,A,D,R,L,nc,n,G): p[:]=q; x+=d
            if s%every==0: X[s//every,i]=x; F[s//every,i]=f
    return X,F,ins/tr
def bodies(kind,L,rng):
    """kind: list of (volume share, radius, axis length). Mitochondria and others may not overlap each other; ER tubes run between them."""
    A,D,R=[],[],[]
    for phi,r,l in kind:
        v=np.pi*r*r*l+4/3*np.pi*r**3; n=int(round(phi*L**3/v)); k=0
        while k<n:
            u=rng.normal(size=3); u/=np.linalg.norm(u); a=rng.random(3)*L; d=u*l
            if r>100 and R:                      # bodies thicker than 100 nm keep apart (tested at points along the axis)
                ok=True
                for s in np.linspace(0,1,9):
                    for A_,D_,R_ in zip(A,D,R):
                        if R_>100 and cdist2(a+s*d,A_,D_,L)<(r+R_)**2: ok=False; break
                    if not ok: break
                if not ok: continue
            A.append(a); D.append(d); R.append(r); k+=1
    return np.array(A),np.array(D),np.array(R,float)
def run(kind,L,h,seed,N=600,steps=60000,every=1000):
    rng=np.random.default_rng(seed); A,D,R=bodies(kind,L,rng); nc=int(L//150); n,G=grid(A,D,R,L,nc,64); X,F,occ=walk(A,D,R,L,nc,n,G,h,steps,every,N,seed)
    lg=np.arange(20,41,5); a=np.array([((X[l:]-X[:-l])**2).sum(2).mean(0) for l in lg]); b=np.array([((F[l:]-F[:-l])**2).sum(2).mean(0) for l in lg]); t=lg-lg.mean(); A_=t@a; B_=t@b
    g=[A_[i::10].sum()/B_[i::10].sum() for i in range(10)]; return A_.sum()/B_.sum(), np.std(g,ddof=1)/10**.5, occ, len(R), int(n.max())
