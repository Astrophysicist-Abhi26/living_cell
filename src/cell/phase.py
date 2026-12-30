# phase.py — which way the triplet blades of the scanned centriole lean, and their angular position: read from the raw microscope image
import numpy as np, json; from hslab import *; from scipy import ndimage; import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
a=np.load('em_plane.npy').astype(float)[30:1035,0:700]; m=a.mean(2); lo,hi=np.percentile(m[m>0],[.5,99.5]); E=np.clip((m-lo)/(hi-lo),0,1)              # high = heavy metal stain
J=json.load(open('geo2.json')); C=J['cent'][0]; c=np.array(C['c']); ax=np.array(C['a']); ax/=np.linalg.norm(ax); c0=c+ax*((0-c[2])/ax[2]); print('axis point at the cut',c0.round(0),'axis',ax.round(3))
x=np.cross(ax,[0,1.,0]); x/=np.linalg.norm(x); y=np.cross(ax,x)
rr=np.arange(40,150,1.); th=np.radians(np.arange(0,360,1.)); best=None
def polar(c0):
    P=c0+rr[:,None,None]*(np.cos(th)[None,:,None]*x+np.sin(th)[None,:,None]*y); P=P-ax*(P[...,2]/ax[2])[...,None]; return ndimage.map_coordinates(E,[(P[...,0]-X0)/h-.5,(P[...,1]-Y0)/h-.5],order=1)
for dx in np.arange(-24,25,4):
    for dy in np.arange(-24,25,4):
        q=polar(c0+[dx,dy,0]); ring=q[50:85].mean(0); f=np.fft.rfft(ring-ring.mean()); s=q[45:90].mean()-q[:25].mean()+.6*abs(f[9])/len(ring)
        if best is None or s>best[0]: best=(s,dx,dy)
print('centre moved by',best[1:]); c1=c0+[best[1],best[2],0]; q=polar(c1); pr=q.mean(1); print('radius of the wall',rr[pr.argmax()],'nm')
F=np.array([np.fft.rfft(q[i:i+8].mean(0)-q[i:i+8].mean())[9] for i in range(0,len(rr)-8,4)]); R9=rr[4:-4][::4][:len(F)]; w=np.abs(F)/360; ph=np.degrees(np.unwrap(-np.angle(F)))/9; [print(int(r),'nm  strength',round(float(a),4),' angle',round(float(p),1)) for r,a,p in zip(R9,w,ph)]
fig,axs=plt.subplots(1,2,figsize=(16,6)); axs[0].imshow(q,aspect='auto',cmap='gray_r',extent=[0,360,rr[-1],rr[0]]); i,j=int((c1[0]-X0)/h),int((c1[1]-Y0)/h); axs[1].imshow(1-E[i-50:i+110,j-60:j+50].T,origin='lower',cmap='gray',interpolation='bicubic'); plt.tight_layout(); plt.savefig('phase.png',dpi=80)
