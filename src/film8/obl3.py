import sys; from obl import *
A0=np.array([24.803,1.459,14.935])
def pframe(th,ph,of,su=0.,sv=0.):
    a,b=np.radians(th),np.radians(ph); u=np.array([np.cos(a),0,np.sin(a)]); v0=np.array([0,1.,0]); w0=np.cross(u,v0); v=v0*np.cos(b)+w0*np.sin(b); w=np.cross(u,v); return A0+w*of+u*su+v*sv,u,v,w
if __name__=='__main__':
    for i,t in enumerate([(32,48,.10),(32,45,.10),(38,39,.12),(28,51,.1)]): picture(pframe(*t),(-3.4,2.6),(-1.95,1.25)).save(f'out/hela/q{i}.png'); print(i,flush=True)
