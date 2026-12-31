# leaves out of the recordings what is far outside the picture (more than 160 nm beyond its edge), and packs them
import numpy as np, json, glob, math, os
TAN=math.tan(math.radians(15)); A=16/9; tot=0
def cam(v): x,y,z,D,t,a=v; t=max(t,.0016); st,ct,sa,ca=math.sin(t),math.cos(t),math.sin(a),math.cos(a); off=np.array([st*sa,-st*ca,ct]); r=np.array([ca,sa,0.]); f=-off; return np.array([x,y,z])+off*D,r,np.cross(r,f),f
os.makedirs('clips_cut',exist_ok=True)
for p in sorted(glob.glob('clips/*.json')):
    J=json.load(open(p)); a=np.fromfile(p[:-5]+'.bin',np.float32); nm,nt=sum(J['cm']),sum(J['ct']); M=a[:nm*12].reshape(-1,12); T=a[nm*12:(nm+nt)*12].reshape(-1,12); B=a[(nm+nt)*12:]; om=np.r_[0,np.cumsum(J['cm'])]; ot=np.r_[0,np.cumsum(J['ct'])]; mm=[]; tt=[]
    for f in range(J['n']):
        C,r,u,w=cam(J['views'][f]); 
        def ok(P,m=160.): d=P-C; z=d@w; return (np.abs(d@r)<np.maximum(z,0)*TAN*A+m)&(np.abs(d@u)<np.maximum(z,0)*TAN+m)&(z>-m)
        x=M[om[f]:om[f+1]]; mm.append(x[ok(x[:,1:4])]); y=T[ot[f]:ot[f+1]]; k=ok(y[:,:3])|ok(y[:,3:6]); tt.append(y[k])
    J['cm']=[len(x) for x in mm]; J['ct']=[len(x) for x in tt]; np.concatenate([np.concatenate(mm).ravel(),np.concatenate(tt).ravel(),B]).astype(np.float32).tofile(f"clips_cut/{J['id']}.bin"); json.dump(J,open(f"clips_cut/{J['id']}.json",'w')); s=os.path.getsize(f"clips_cut/{J['id']}.bin"); tot+=s; print(J['id'],round(s/1e6,1),end='  ')
print('\ntotal',round(tot/1e6))
