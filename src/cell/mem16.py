import numpy as np, hslab as HS
z=np.load('mem.npz'); k0=int(np.searchsorted(HS.ZC,-124)); k1=HS.KZ+3; o={}
for k in z.files: a=z[k][:,:,k0:k1]; o[k]=np.round(np.clip(a,-60,60)*50).astype(np.int16)
f=np.load('fields.npz')['nmid'][:,:,k0:k1]; o['env']=np.round(np.clip(f,-600,600)*50).astype(np.int16)
np.savez_compressed('mem16.npz',z0=HS.ZC[k0],x0=HS.X0,y0=HS.Y0,h=HS.h,**o); print('mem16',{k:v.shape for k,v in o.items()})
