# add_scene.py FILL.npz [IN_DIR] — adds the new molecules to the page's packed scene (scene.bin, scene.json), tile by tile
import numpy as np, json, sys, os, gzip
SC=16; TILE=230.; D=sys.argv[2] if len(sys.argv)>2 else '.'; M=json.load(open(f'{D}/scene.base.json')); raw=np.fromfile(f'{D}/scene.base.bin',np.uint8); LIB=json.load(open('lib.json')); man=M['man']; order=list(man)
def seg(n): t,sh,o=man[n]; b=dict(int16=2,uint8=1,int8=1,uint32=4)[t]; return t,sh,raw[o:o+int(np.prod(sh))*b]
def rd16(n,delta):
    t,(N,k),r=seg(n); out=np.zeros((N,k),np.int16)
    for c in range(k): q=r[2*N*c:2*N*(c+1)]; v=q[:N].astype(np.uint16)|(q[N:].astype(np.uint16)<<8); v=((v>>1).astype(np.int32)^-(v&1).astype(np.int32)).astype(np.int16); out[:,c]=np.cumsum(v.astype(np.int64)).astype(np.int16) if delta else v
    return out
def rd8(n,ty): t,sh,r=seg(n); N,k=sh[0],(sh[1] if len(sh)>1 else 1); return r.reshape(k,N).T.astype(ty) if ty==np.uint8 else r.reshape(k,N).T.view(np.int8).reshape(N,k) if False else np.frombuffer(r.tobytes(),ty).reshape(k,N).T.copy()
P=rd16('mP',True); Sx=rd8('mS',np.uint8)[:,0]; Q=rd8('mQ',np.int8); I=rd8('mI',np.uint8); print('there',P.shape,P.min(0),P.max(0),'kinds',len(LIB))
F=np.load(sys.argv[1]); Qn=F['Q']; Qn=np.where(Qn[:,3:]<0,-Qn,Qn); P=np.r_[P,np.round(F['P']*SC).astype(np.int16)]; Sx=np.r_[Sx,np.full(len(Qn),200,np.uint8)]; Q=np.r_[Q,np.round(Qn*127).astype(np.int8)]; I=np.r_[I,np.stack([F['sid'],F['C'],F['CA'],np.zeros(len(Qn),int)],1).astype(np.uint8)]
X=P/SC; X0,Y0=M['floor']['x0'],M['floor']['y0']; k=np.floor((X[:,0]-X0)/TILE).astype(int)*64+np.floor((X[:,1]-Y0)/TILE).astype(int); o=np.lexsort((-X[:,2],I[:,0],k)); P,Sx,Q,I,X,k=[a[o] for a in (P,Sx,Q,I,X,k)]; u,st,ct=np.unique(k,return_index=True,return_counts=True); rad=np.array([m['r'] for m in LIB])[I[:,0]]*Sx/200; mt=[]
for a,n in zip(st,ct): b=X[a:a+n]; c=(b.min(0)+b.max(0))/2; mt.append([int(a),int(n),*c.round(1).tolist(),round(float((np.linalg.norm(b-c,axis=1)+rad[a:a+n]).max()+3),1)])
def planes(a): a=np.ascontiguousarray(a); return a.reshape(-1).view(np.uint8).reshape(-1,a.dtype.itemsize).T.copy()
def enc(a,delta=False):
    d=a if a.ndim==2 else a[:,None]
    if delta: d=np.diff(d.astype(np.int32),axis=0,prepend=0).astype(np.int16); d=((d<<1)^(d>>15)).astype(np.uint16)
    return np.concatenate([planes(d[:,j]).ravel() for j in range(d.shape[1])])
new=dict(mP=(P,enc(P,True)),mS=(Sx,enc(Sx)),mQ=(Q,enc(Q)),mI=(I,enc(I))); out=[]; pos=0; m2={}
for n in order:
    if n in new: a,r=new[n]; m2[n]=[str(a.dtype),list(a.shape),pos]
    else: t,sh,r=seg(n); m2[n]=[t,sh,pos]
    out.append(np.asarray(r,np.uint8).tobytes()); pos+=len(out[-1])
M['man']=m2; M['mt']=mt; b=b''.join(out); open('scene.bin','wb').write(b); json.dump(M,open('scene.json','w'),separators=(',',':')); print('now',len(P),'molecules in',len(mt),'tiles;',round(len(b)/1e6,1),'MB raw,',round(len(gzip.compress(b,9))/1e6,1),'MB packed')
