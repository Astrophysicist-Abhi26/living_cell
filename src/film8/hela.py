# hela.py — reads boxes of the label volumes of the real HeLa cell (N5 blocks on disk); arrays come back as [x, y, z]
import numpy as np, zlib, gzip, struct, os, json
from concurrent.futures import ThreadPoolExecutor as TP
D='/media/user/Elements/living_cell/data/jrc_hela-2/'; DIM={0:(12000,1600,6368),1:(6000,800,3184),2:(3000,400,1592),4:(750,100,398)}; BS={0:512,1:256,2:128,4:64}; VOX=np.array([4.,4.,5.24])
def block(f):
    if not os.path.exists(f): return None
    b=open(f,'rb').read(); mode,nd=struct.unpack('>HH',b[:4]); dims=struct.unpack('>'+'I'*nd,b[4:4+4*nd]); o=4+4*nd+(4 if mode==1 else 0); r=gzip.decompress(b[o:]); n=int(np.prod(dims)); k=len(r)//n
    return np.frombuffer(r,{1:'u1',2:'>u2',4:'>u4',8:'>u8'}[k]).reshape(dims[::-1]).transpose(2,1,0)
def box(name,s,lo,hi):
    lo=[max(0,int(a)) for a in lo]; hi=[min(d,int(a)) for a,d in zip(hi,DIM[s])]; B=BS[s]; out=None; jobs=[(i,j,k) for i in range(lo[0]//B,(hi[0]-1)//B+1) for j in range(lo[1]//B,(hi[1]-1)//B+1) for k in range(lo[2]//B,(hi[2]-1)//B+1)]
    out=np.zeros([b-a for a,b in zip(lo,hi)],np.uint8)
    def f(q):
        b=block(f'{D}{name}/s{s}/'+'/'.join(map(str,q)))
        if b is None: return
        a=[q[i]*B for i in range(3)]; s0=[max(lo[i],a[i]) for i in range(3)]; s1=[min(hi[i],a[i]+b.shape[i]) for i in range(3)]
        if any(x>=y for x,y in zip(s0,s1)): return
        out[tuple(slice(s0[i]-lo[i],s1[i]-lo[i]) for i in range(3))]=(b[tuple(slice(s0[i]-a[i],s1[i]-a[i]) for i in range(3))]>0) if b.dtype!=np.uint8 or 'class' not in name else b[tuple(slice(s0[i]-a[i],s1[i]-a[i]) for i in range(3))]
    with TP(16) as ex: list(ex.map(f,jobs))
    return out
