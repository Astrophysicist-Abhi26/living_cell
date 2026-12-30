import numpy as np; from hslab import *; from scipy import ndimage
E=em(); L={n:lab(n) for n in ('mito','mito-mem','endo','lyso','ld','golgi','er','vesicle','ne','nucleus','ecs')}
# mitochondria: connected pieces that own inner membranes
l,k=ndimage.label(L['mito']|L['mito-mem']); 
for i in range(1,k+1):
    q=l==i; n=q.sum()
    if n<400: continue
    c=ndimage.center_of_mass(q); cut=q[:,:,KZ]; print('mito',i,n,'centre',[round(float(a)) for a in (*xy(c[0],c[1]),ZC[int(c[2])])],'inner membrane share',round((L['mito-mem']&q).sum()/n,3),'cut area nm2',int(cut.sum()*16),'EM',round(float(E[cut].mean()),2) if cut.any() else '-')
B=(L['endo']|L['lyso']|L['ld']); l,k=ndimage.label(ndimage.binary_opening(B,iterations=1)); print(k)
for i in range(1,k+1):
    q=l==i; n=q.sum()
    if n<500: continue
    c=ndimage.center_of_mass(q); cut=q[:,:,KZ]; s=[(a.stop-a.start)*4 for a in ndimage.find_objects(q.astype(int))[0]]; print('body',i,n,'centre',[round(float(a)) for a in (*xy(c[0],c[1]),ZC[int(c[2])])],'size',s,'lyso',round((L['lyso']&q).sum()/n,2),'cut',int(cut.sum()*16),'EM',round(float(E[cut].mean()),2) if cut.any() else '-')
