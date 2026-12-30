# film8.py — the real slab of HeLa cell in Blender: fixed structures, the crowd, membranes with every lipid; still pictures and test frames
import sys, os; HOME=os.path.expanduser('~/living_cell'); sys.path[:0]=[HOME,HOME+'/real']; os.environ['GEO']=HOME+'/real/geo8'
from build import *
D8=HOME+'/real/'; G8=D8+'geo8'
import cellbl, build
def hz8():
    """what the camera sees fades into a dark olive with depth below the cut"""
    g=bpy.data.node_groups.get('Haze')
    if g: return g
    g=bpy.data.node_groups.new('Haze','ShaderNodeTree'); I=g.interface; I.new_socket('Shader',in_out='INPUT',socket_type='NodeSocketShader'); I.new_socket('Shader',in_out='OUTPUT',socket_type='NodeSocketShader'); n,l=g.nodes,g.links; gi,go=n.new('NodeGroupInput'),n.new('NodeGroupOutput'); ge=n.new('ShaderNodeNewGeometry'); sx=n.new('ShaderNodeSeparateXYZ'); lp=n.new('ShaderNodeLightPath'); cd=n.new('ShaderNodeCameraData')
    def M(op,a,b=None):
        x=n.new('ShaderNodeMath'); x.operation=op
        for i,v in enumerate((a,b)):
            if v is None: continue
            if hasattr(v,'is_output'): l.new(v,x.inputs[i])
            else: x.inputs[i].default_value=v
        return x
    l.new(ge.outputs['Position'],sx.inputs[0]); dz=M('MINIMUM',M('ADD',sx.outputs['Z'],4*U).outputs[0],0.); sc=M('DIVIDE',dz.outputs[0],float(os.environ.get('HZD',58))*U); ez=M('EXPONENT',sc.outputs[0]); a=M('SUBTRACT',cd.outputs['View Distance'],1e6); b=M('DIVIDE',a.outputs[0],1e6); c=M('MAXIMUM',b.outputs[0],0.); e=M('EXPONENT',M('MULTIPLY',c.outputs[0],-1.).outputs[0]); m=M('SUBTRACT',1.,M('MULTIPLY',ez.outputs[0],e.outputs[0]).outputs[0]); k=M('MULTIPLY',m.outputs[0],lp.outputs['Is Camera Ray']); em=n.new('ShaderNodeEmission'); mx=n.new('ShaderNodeMixShader'); l.new(k.outputs[0],mx.inputs[0]); l.new(gi.outputs[0],mx.inputs[1]); l.new(em.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],go.inputs[0]); cellbl.HZ.update(near=a.inputs[1],scale=b.inputs[1],color=em.inputs['Color'],amt=em.inputs['Strength'],zdep=sc.inputs[1]); return g
cellbl.haze_group=build.haze_group=hz8
RECOL={'#D8C8A2':'#DFC17A'}                                                                               # microtubules in gold, so that they do not melt into the membranes
def palette(p): return np.array([lin(RECOL.get(str(c).upper(),str(c))) for c in p])
def hashcol(n,seed=3): rg=np.random.default_rng(seed); return np.exp(rg.normal(0,.085,(n,1)))*np.exp(rg.normal(0,.03,(n,3)))
TN={1:(float(os.environ.get('CS',.80)),float(os.environ.get('CV',.80))),2:(.85,.80)}                                   # the crowd steps back a little, so that machines and organelles stand out: (saturation, brightness) by compartment
def tone(c,co):
    c=c.copy()
    for k,(a,b) in TN.items(): m=co==k; l=(c[m]@np.array([.2126,.7152,.0722]))[:,None]; c[m]=np.clip((l+(c[m]-l)*a)*b,0,1)
    return c
def quiet(M):
    """membranes read as one surface: gaps between the lipid heads and the darkest heads are lifted"""
    for k in ('lipid','lipidb'):
        for n in M[k].node_tree.nodes:
            if n.type=='VALTORGB' and len(n.color_ramp.elements)==6: e=n.color_ramp.elements[4]; e.color=(*(TAN*[.80,.76,.70]),1)
    for n in M['wall'].node_tree.nodes:
        if n.type=='BSDF_PRINCIPLED': n.inputs['Base Color'].default_value=(*(TAN*[.66,.60,.50]),1)
class Real(Shot):
    def __init__(s,views,w,h,spp,thr=.02,crowd=True): super().__init__(views,w,h,spp,thr); s.crowd_on=crowd; quiet(s.M)
    def look(s,v,A=None): super().look(v,A); cellbl.HZ['color'].default_value=(*[float(q) for q in os.environ.get('HZC','.010,.012,.024').split(',')],1)
    def membranes(s,m=60.):
        M=s.M; far=s.px>.95
        for fn in ('heads','bowl_heads'):
            p=np.load(f'{G8}/{fn}.npz')['p']; p=p[s.seen(p,m)]; r=.50
            if far and len(p)>1e6: p=p[s.rg.random(len(p))<min(1,(.45/s.px)**2*1.6)]; r=r*max(1,s.px/.78)
            if len(p): points(fn,p,r*s.rg.uniform(.90,1.10,len(p)).astype(np.float32),M['lipid'])
            log(fn,len(p),'r',round(r,2))
        for fn in ('walls','bowl'): d=np.load(f'{G8}/{fn}.npz'); v,f=s.cullmesh(d['v'],d['f'],m); obj(fn,mesh(fn,v,f),[M['wall']]) if len(f) else None; log(fn,len(f))
        for fn in ('rim','bowl_rim'):
            d=np.load(f'{G8}/{fn}.npz'); v,f,a=s.cullmesh(d['v'],d['f'],m,d['s'])
            if len(f): v=v-np.array([0,0,0 if s.px>.75 else 2.3],np.float32); obj(fn,mesh(fn,v,f,{'s':('FLOAT','value',a)}),[M['rim' if s.px>.75 else 'rimdark']])
        if s.px<=.75: s.tails(m)
        s.floor(m)
    def floor(s,m):
        Z=np.load(D8+'crowd_in.npz'); L=Z['lab'][:,:,3][::2,::2]; h=float(Z['h'])*2; x0,y0=float(Z['x0']),float(Z['y0']); FC=np.array([lin(c) for c in ['#1B160D','#1D180E','#0B1330','#0C1840','#141E44','#241912','#16203A','#16203A','#1C2014','#241C10','#2A1A0E','#2C160E','#2C120C','#2E0F0A','#0E2A26','#22241E','#0A0C12','#1B160D']]); nx,ny=L.shape; i,j=np.meshgrid(np.arange(nx),np.arange(ny),indexing='ij'); v=np.c_[(x0+i*h).ravel(),(y0+j*h).ravel(),np.full(nx*ny,-104.)]; q=(np.arange(nx-1)[:,None]*ny+np.arange(ny-1)[None]).ravel(); f=np.c_[q,q+ny,q+ny+1,q+1]; ok=(L.ravel()!=16); f=f[ok[f].all(1)]; v,f,a=s.cullmesh(v.astype(np.float32),f,m,L.ravel()); 
        if len(f): obj('floor8',mesh('floor8',v,f,{'col':('FLOAT_COLOR','color',rgba(FC[a]*1.1))}),[s.M['floor']])
    def tails(s,m):
        d=np.load(f'{G8}/tails.npz'); P,N,HO=d['P'],d['N'],d['H']; b=np.load(D8+'film_mem.npz')['bowls']; BP,BN,BH=[],[],[]; rg=s.rg
        for i,q in enumerate(b):
            r,h=q[3],q[4]
            if h>=r: continue
            ri=r-2*HT; a0,a1=math.sqrt(max(r*r-h*h,0)),math.sqrt(max(ri*ri-h*h,0)); mid,half=(a0+a1)/2,(a0-a1)/2
            for side in (1,-1):
                for lay in range(3): n=max(8,int(2*math.pi*mid/.80)); th=np.arange(n)/n*2*math.pi+rg.normal(0,.1/mid,n)+lay*.4/mid; e=np.c_[np.cos(th),np.sin(th)]; BP.append(np.c_[q[:2]+e*mid,q[2]+h-.25-.78*lay+rg.normal(0,.08,n)]); BN.append(e*side); BH.append(np.full(n,half))
        P,N,HO=np.r_[P,np.concatenate(BP)].astype(np.float32),np.r_[N,np.concatenate(BN)].astype(np.float32),np.r_[HO,np.concatenate(BH)].astype(np.float32); k=s.seen(P,25.); P,N,HO=P[k],N[k],HO[k]; n=len(P)
        if not n: return
        T=np.c_[-N[:,1],N[:,0]]; K=6; pts=np.zeros((n,2,K,3),np.float32); w=np.linspace(0,1,K)
        for j in (0,1): ph,fr,am=rg.uniform(0,6.28,(n,1)),rg.uniform(4.,7.5,(n,1)),rg.uniform(.05,.17,(n,1)); dr=rg.normal(0,.16,(n,1)); lat=(j-.5)*.44+am*np.sin(ph+fr*w[None])*(w[None]**.5)+dr*w[None]; so=(HO[:,None]-.80)*(1-w[None])+rg.uniform(-.05,.30,(n,1))*w[None]; zz=P[:,2:3]+am*.8*np.cos(ph*1.7+fr*w[None])*w[None]; pts[:,j,:,:2]=P[:,None,:2]+N[:,None]*so[...,None]+T[:,None]*lat[...,None]; pts[:,j,:,2]=zz
        cu=bpy.data.hair_curves.new('tails'); cu.add_curves([K]*(n*2)); cu.attributes['position'].data.foreach_set('vector',(pts*U).ravel()); ra=cu.attributes.get('radius') or cu.attributes.new('radius','FLOAT','POINT'); ra.data.foreach_set('value',np.full(n*2*K,.185*U,np.float32)); obj('tails',cu,[s.M['tail']]); s.sc.cycles_curves.shape='THICK' if s.px<.30 else 'RIBBONS'; s.sc.cycles_curves.subdivisions=2; log('tails',n*2)
    def strands(s,m=60.):
        d=np.load(f'{G8}/beads.npz'); p=d['p']; k=s.seen(p,m); p=p[k]
        if len(p): points('beads',p,d['r'][k],s.M['bead'],d['c'][k].astype(np.float32))
        log('beads',len(p))
    def molecules(s,m=40.):
        S=np.load(D8+'film_scene.npz'); keys=[str(k) for k in S['keys']]; pal=palette(S['pal']); sid,P,Q,Sc,C=S['sid'].astype(int),S['P'],S['Q'],S['S'],S['C']; k=s.seen(P,m+90*(sid>=len(keys)-5)); A=[sid[k],P[k],Q[k],Sc[k],np.clip(pal[C[k]]*hashcol(k.sum()),0,1)]
        if s.crowd_on: W=np.load(D8+'crowd_r.npz'); k=s.seen(W['P'],m); n=int(k.sum()); B=[W['sid'][k].astype(int),W['P'][k],W['Q'][k],np.ones(n,np.float32),tone(np.clip(pal[W['C'][k]]*hashcol(n,5),0,1),W['CO'][k])]; A=[np.concatenate([a,b]) for a,b in zip(A,B)]
        use=np.unique(A[0]); lib=[keys[i] for i in use]; idx=np.full(len(keys),0); idx[use]=np.arange(len(use)); s.lib=Library(lib,s.M['protein']); s.mols=s.lib.cloud('mols',idx[A[0]],*A[1:]); log('molecules',len(A[0]),'of',len(use),'kinds')
if __name__=='__main__':
    A=sys.argv[sys.argv.index('--')+1:]; out,W_,H_,SPP=A[0],int(A[1]),int(A[2]),int(A[3]); v=dict(x=0,y=0,z=-8,D=5200,t=0.,a=0.)
    for q in A[4:]: k,x=q.split('='); v[k]=float(x) if k not in('t','a') else math.radians(float(x))
    F=Real([v],W_,H_,SPP); F.membranes(); F.strands(); F.molecules(); F.save(out); 
