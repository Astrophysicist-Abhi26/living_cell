# cellfix.py — bridges the seam of the scan (12.7 um deep in the block) in the outer surface, then makes the mesh again
from cell8 import *
def fix(f,a,b):
    e=lambda k: (lambda m: (nd.distance_transform_edt(~m)-nd.distance_transform_edt(m)))(f[:,:,k]>.5); s0,s1=nd.gaussian_filter(e(a),1.5),nd.gaussian_filter(e(b),1.5)
    for k in range(a+1,b): u=(k-a)/(b-a); u=u*u*(3-2*u); f[:,:,k]=np.clip(.5-(s0*(1-u)+s1*u)*.5,0,1)
    return f
if __name__=='__main__': f=np.load('real/cell_f.npy').astype(np.float32); lo=np.load('real/cell_lo.npy'); f=fix(f,296,316); g=nd.gaussian_filter(f[:,:,290:322],(0,0,1.2)); f[:,:,294:318]=g[:,:,4:28]; mesh(f,lo)
