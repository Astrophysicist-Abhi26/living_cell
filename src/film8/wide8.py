# wide8.py SHOT W H SPP FRAMES OUT — the whole HeLa cell of the scan: seen from outside, opened along the cut, and the flight down to single molecules
import sys, os; HOME=os.path.expanduser('~/living_cell'); sys.path[:0]=[HOME,HOME+'/real']; os.environ.setdefault('GEO',HOME+'/real/geo8')
from film8 import *; import film8
FA='/media/user/Elements/living_cell/face/'; FPS=24; deg=math.radians
def sm(x,a=0.,b=1.): t=min(1,max(0,(x-a)/(b-a))); return t*t*t*(t*(6*t-15)+10)
def key(t,K):
    """smooth curve through (time, value) pairs: monotone cubic, flat at both ends"""
    T=np.array([k[0] for k in K],float); V=np.array([k[1] for k in K],float); h=np.diff(T); d=np.diff(V)/h; m=np.zeros(len(T))
    for i in range(1,len(T)-1): m[i]=0 if d[i-1]*d[i]<=0 else (h[i-1]+h[i])*3/((2*h[i]+h[i-1])/d[i-1]+(h[i]+2*h[i-1])/d[i])
    t=min(T[-1],max(T[0],t)); i=min(len(h)-1,int(np.searchsorted(T,t,'right')-1)); u=(t-T[i])/h[i]; return (2*u**3-3*u*u+1)*V[i]+(u**3-2*u*u+u)*h[i]*m[i]+(-2*u**3+3*u*u)*V[i+1]+(u**3-u*u)*h[i]*m[i+1]
FC=(-2500.,2520.); CC=(-1900.,1300.,1000.)                                                                  # middle of the cut; middle of the cell
DF,DW=37500.,4700.
def shot(name,t):
    """camera, how far the front half is away (0..1), and how far the model has replaced the microscope image (nm from the middle of the window)"""
    if name=='cal': return dict(x=0.,y=250.,z=0.,D=8600.,t=0.,a=0.),1.,1e9
    if name=='whole':
        k=sm(t,3.6,10.8); return dict(x=CC[0]+(FC[0]-CC[0])*k,y=CC[1]+(FC[1]-CC[1])*k,z=CC[2]*(1-k),D=math.exp(key(t,[(0,math.log(74000)),(5.0,math.log(62000)),(12,math.log(DF))])),t=deg(key(t,[(0,-112),(3.0,-98),(10.8,0),(12,0)])),a=deg(key(t,[(0,-40),(6.,-12),(11.0,0),(12,0)]))),key(t,[(5.6,0),(10.4,1)]),0.
    if name=='dive':
        D=math.exp(key(t,[(0,math.log(DF)),(2.0,math.log(DF*.93)),(10,math.log(DW))])); k=(D-DW)/(DF-DW); return dict(x=FC[0]*k,y=FC[1]*k,z=-8*(1-k),D=D,t=0.,a=0.),1.,28000*max(0,(t-1.0)/4.4)**1.7
    if name=='back':
        D=math.exp(key(t,[(0,math.log(DW)),(6.6,math.log(DF)),(13.4,math.log(90000))])); k=min(1,(D-DW)/(DF-DW)); q=sm(t,6.4,12.6); return dict(x=FC[0]*k*(1-q)+CC[0]*q,y=FC[1]*k*(1-q)+CC[1]*q,z=-8*(1-k)+CC[2]*q,D=D,t=deg(key(t,[(5.6,0),(13.4,-108)])),a=deg(key(t,[(5.6,0),(13.4,34)]))),1-key(t,[(6.6,0),(11.2,1)]),1e9
DUR={'cal':1.,'whole':12.,'dive':10.,'back':14.}
def clip(v,f,sg):
    """the part of a mesh with sg*z <= 0, cut exactly at the plane"""
    z=v[:,2]*sg; i=z<=0; n=i[f].sum(1); K=[f[n==3]]; new=[]; base=len(v)
    for m,want in ((1,True),(2,False)):
        t=f[n==m]
        if not len(t): continue
        j=np.argmax(i[t]==want,1); r=np.arange(len(t)); a,b,c=t[r,j],t[r,(j+1)%3],t[r,(j+2)%3]; q=lambda p,s: v[p]+(v[s]-v[p])*(z[p]/(z[p]-z[s]))[:,None]; ab,ac=q(a,b),q(a,c); e=base+sum(len(x) for x in new); new+=[ab,ac]; ia=e+r; ic=e+len(t)+r
        K+=[np.c_[a,ia,ic]] if want else [np.c_[ia,b,c],np.c_[ia,c,ic]]
    v=np.concatenate([v]+new).astype(np.float32); f=np.concatenate(K); u=np.zeros(len(v),bool); u[f.ravel()]=True; ix=np.cumsum(u)-1; return v[u],ix[f].astype(np.int32)
def skin():
    """receptors and sugars in blue, teal and violet, ridges and folds in warm gold: the folds are those of the scan"""
    m=bpy.data.materials.new('skin'); m.use_nodes=True; n,l=m.node_tree.nodes,m.node_tree.links; n.clear(); tc=n.new('ShaderNodeTexCoord'); out=n.new('ShaderNodeOutputMaterial'); b=n.new('ShaderNodeBsdfPrincipled'); g=n.new('ShaderNodeNewGeometry')
    def noise(L,det=2.): x=n.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value=1/(L*U); x.inputs['Detail'].default_value=det; l.new(tc.outputs['Object'],x.inputs['Vector']); return x.outputs[0]
    def ramp(f,P,mode='LINEAR'):
        r=n.new('ShaderNodeValToRGB'); r.color_ramp.interpolation=mode; e=r.color_ramp.elements
        for i,(p,c) in enumerate(P): q=e[i] if i<2 else e.new(p); q.position=p; q.color=(*lin(c),1)
        l.new(f,r.inputs[0]); return r.outputs[0]
    def mix(f,a,b_,mode='MIX'): x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type=mode; (l.new(f,x.inputs[0]) if hasattr(f,'is_output') else setattr(x.inputs[0],'default_value',f)); l.new(a,x.inputs[6]); l.new(b_,x.inputs[7]); return x.outputs[2]
    base=ramp(noise(5200,3.),[(.36,'#0B3FA6'),(.46,'#0A6C8E'),(.55,'#2B2AA8'),(.66,'#6A1F9E')]); vo=n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=1/(40*U); l.new(tc.outputs['Object'],vo.inputs['Vector']); sp=n.new('ShaderNodeSeparateColor'); l.new(vo.outputs['Color'],sp.inputs[0])
    dots_=ramp(sp.outputs[0],[(0,'#2F5EEA'),(.22,'#2CBAEA'),(.38,'#5E4EE2'),(.54,'#D9C6A0'),(.72,'#F2A23A'),(.80,'#C24CC0'),(.88,'#2FC4AE'),(.94,'#E0604A')],'CONSTANT'); dm=n.new('ShaderNodeMapRange'); dm.inputs['From Min'].default_value=.40; dm.inputs['From Max'].default_value=.33; dm.inputs['To Max'].default_value=.42; l.new(vo.outputs['Distance'],dm.inputs[0]); c=mix(dm.outputs[0],base,dots_); ridge=ramp(g.outputs['Pointiness'],[(.507,'#000000'),(.552,'#FFFFFF')]); warm=ramp(noise(2600,2.),[(.35,'#F08A1E'),(.65,'#F6C15A')]); rb=n.new('ShaderNodeRGBToBW'); l.new(ridge,rb.inputs[0]); rm=n.new('ShaderNodeMath'); rm.operation='MULTIPLY'; rm.inputs[1].default_value=.86; l.new(rb.outputs[0],rm.inputs[0]); c=mix(rm.outputs[0],c,warm); dk=ramp(g.outputs['Pointiness'],[(.40,'#2A3055'),(.494,'#FFFFFF')]); c=mix(1.,c,dk,'MULTIPLY'); l.new(c,b.inputs['Base Color']); b.inputs['Roughness'].default_value=.46; b.inputs['Coat Weight'].default_value=.22; b.inputs['Coat Roughness'].default_value=.30
    b1=n.new('ShaderNodeBump'); b1.inputs['Strength'].default_value=.6; b1.inputs['Distance'].default_value=30*U; l.new(noise(130,2.),b1.inputs['Height']); b2=n.new('ShaderNodeBump'); b2.inputs['Strength'].default_value=.8; b2.inputs['Distance'].default_value=10*U; l.new(vo.outputs['Distance'],b2.inputs['Height']); b2.invert=True; l.new(b1.outputs[0],b2.inputs['Normal']); l.new(b2.outputs[0],b.inputs['Normal'])
    lw=n.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.28; pw=n.new('ShaderNodeMath'); pw.operation='POWER'; pw.inputs[1].default_value=2.4; l.new(lw.outputs['Facing'],pw.inputs[0]); em=n.new('ShaderNodeEmission'); em.inputs[0].default_value=(.10,.36,.95,1); mu=n.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=.34; l.new(pw.outputs[0],mu.inputs[0]); l.new(mu.outputs[0],em.inputs[1]); ad=n.new('ShaderNodeAddShader'); l.new(b.outputs[0],ad.inputs[0]); l.new(em.outputs[0],ad.inputs[1]); l.new(ad.outputs[0],out.inputs[0]); return m
def picmat(name,path,emit,rev=False,gain=1.):
    m=bpy.data.materials.new(name); m.use_nodes=True; n,l=m.node_tree.nodes,m.node_tree.links; n.clear(); im=bpy.data.images.load(path); t=n.new('ShaderNodeTexImage'); t.image=im; t.interpolation='Linear'; t.extension='CLIP'; out=n.new('ShaderNodeOutputMaterial'); tr=n.new('ShaderNodeBsdfTransparent'); mx=n.new('ShaderNodeMixShader')
    if emit: s=n.new('ShaderNodeEmission'); g=n.new('ShaderNodeGamma'); g.inputs[1].default_value=1.0; l.new(t.outputs[0],g.inputs[0]); tint=n.new('ShaderNodeMix'); tint.data_type='RGBA'; tint.blend_type='MULTIPLY'; tint.inputs[0].default_value=1.; l.new(g.outputs[0],tint.inputs[6]); tint.inputs[7].default_value=(.93,.98,1.06,1); l.new(tint.outputs[2],s.inputs[0]); s.inputs[1].default_value=gain
    else: s=n.new('ShaderNodeBsdfDiffuse'); l.new(t.outputs[0],s.inputs[0])
    l.new(tr.outputs[0],mx.inputs[1]); H=None
    if rev:                                                                                             # the model spreads out from the middle of the window and takes the place of the picture
        tc=n.new('ShaderNodeTexCoord'); ln=n.new('ShaderNodeVectorMath'); ln.operation='LENGTH'; l.new(tc.outputs['Object'],ln.inputs[0]); ns=n.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value=1/(700*U); ns.inputs['Detail'].default_value=6.; l.new(tc.outputs['Object'],ns.inputs['Vector'])
        def M(op,a,b): x=n.new('ShaderNodeMath'); x.operation=op; [l.new(v,x.inputs[i]) if hasattr(v,'is_output') else setattr(x.inputs[i],'default_value',v) for i,v in enumerate((a,b))]; return x
        w=M('ADD',ln.outputs['Value'],M('MULTIPLY',M('SUBTRACT',ns.outputs[0],.5).outputs[0],2600*U).outputs[0]); df=M('SUBTRACT',w.outputs[0],0.); H=df.inputs[1]; st=n.new('ShaderNodeMapRange'); st.inputs['From Min'].default_value=-140*U; st.inputs['From Max'].default_value=140*U; l.new(df.outputs[0],st.inputs[0]); a=M('MULTIPLY',t.outputs[1],st.outputs[0]); l.new(a.outputs[0],mx.inputs[0]); gl=M('MULTIPLY',M('EXPONENT',M('MULTIPLY',M('ABSOLUTE',df.outputs[0],0.).outputs[0],-1/(110*U)).outputs[0],0.).outputs[0],1.); e=n.new('ShaderNodeEmission'); e.inputs[0].default_value=(.25,.85,1.,1); g2=M('MULTIPLY',gl.outputs[0],M('MULTIPLY',t.outputs[1],.95).outputs[0]); l.new(g2.outputs[0],e.inputs[1]); ad=n.new('ShaderNodeAddShader'); l.new(s.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],ad.inputs[0]); l.new(e.outputs[0],ad.inputs[1]); l.new(ad.outputs[0],out.inputs[0])
    else: l.new(t.outputs[1],mx.inputs[0]); l.new(s.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],out.inputs[0])
    return m,H
def plane(name,mat,z,x0=-20600.,y0=-1700.,w=35200.,h=8900.):
    v=np.array([[x0,y0,z],[x0+w,y0,z],[x0+w,y0+h,z],[x0,y0+h,z]],np.float32); o=obj(name,mesh(name,v,np.array([[0,1,2,3]],np.int32)),[mat]); uv=o.data.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv',[0,0,1,0,1,1,0,1]); 
    for k in ('visible_shadow','visible_diffuse','visible_glossy'): setattr(o,k,False)
    return o
TINT=np.array([float(x) for x in os.environ.get('TINT','.34,.80,1.04').split(',')]); TK=float(os.environ.get('TK','.60')); TV=float(os.environ.get('TV','1.0'))
_tone=film8.tone
def wtone(c,co):
    c=_tone(c,co); m=(co==1)|(co==17); l=(c[m]@np.array([.2126,.7152,.0722]))[:,None]; c[m]=np.clip((c[m]*(1-TK)+l*TINT*TK*1.15)*TV,0,1); return c
film8.tone=wtone; Real.molecules.__globals__['tone']=wtone
class Wide(Real):
    def __init__(s,name,w,h,spp,thr=.02):
        s.name=name; super().__init__([dict(x=0,y=0,z=-8,D=5600.,t=0.,a=0.)],w,h,spp,thr); s.c.dof.use_dof=False; s.c.clip_end=5000; s.c.clip_start=.05; s.px=1.45*2160/h if h<2160 else 1.45; g=hz8()
        s.membranes(); s.strands(); s.molecules()
        d=np.load(FA+'pts.npz'); c,q=lin_u8(d['c']),d['q']; fn=FA+'target.json'; T=json.load(open(fn)) if os.path.exists(fn) else {}; mu={}
        for k in np.unique(q):                                                                              # the mean colour of every compartment is that of the detailed window
            m=q==k
            if k==1: l_=(c[m]@np.array([.2126,.7152,.0722],np.float32))[:,None]; c[m]=np.clip(c[m]*(1-TK)+l_*TINT.astype(np.float32)*TK*1.15,0,1)
            a_=c[m].mean(0); mu[str(int(k))]=[float(x) for x in a_]
            if k in (1,2,3,13,40) and str(int(k)) in T: c[m]=np.clip(c[m]*np.clip(np.array(T[str(int(k))],np.float32)/np.maximum(a_,1e-4),.08,5.),0,1)
        json.dump(mu,open(FA+'mean.json','w')); points('face',d['P'],d['r'],s.M['bead'],c); log('face',len(d['P'])); m,_=picmat('floorpic',FA+'floor.png',False); s.fl=plane('faceflor',m,-50.); s.fl.visible_shadow=False
        d=np.load(D8+os.environ.get('CELLMESH','cell_mesh9')+'.npz'); v,f=d['v'],d['f']; q_=f[::97]; vol=float(np.einsum('ij,ij->i',v[q_[:,0]],np.cross(v[q_[:,1]],v[q_[:,2]])).sum()); f=f[:,::-1] if vol<0 else f; log('faces turned',vol<0); k=skin(); a,b=clip(v,f,1); c=a[b].mean(1); Zm=np.load(D8+'mem16.npz'); hm=float(Zm['h']); kz=int(round(-float(Zm['z0'])/hm)); fm=Zm['pm'][:,:,kz-1].astype(np.float32)+Zm['pm'][:,:,kz]; xm=float(Zm['x0'])+(np.arange(fm.shape[0])+.5)*hm; ym=float(Zm['y0'])+(np.argmax(np.diff(np.sign(fm),axis=1)!=0,1)+1.)*hm; q=(np.abs(c[:,0])<2010)&(c[:,1]<1410)&(c[:,1]>np.interp(c[:,0],xm,ym)-9.)&(c[:,2]>-60); b=b[~q]; s.low=s.smooth(obj('skin_low',mesh('skin_low',a,b),[k])); a,b=clip(v,f,-1); s.lid=s.smooth(obj('skin_lid',mesh('skin_lid',a,b),[k])); log('skin',len(f))
        m,s.H=picmat('empic',FA+'em_face.png',True,True,.80); s.em=plane('em',m,62.); m,_=picmat('emlid',FA+'em_face.png',True,False,.80); s.emlid=plane('emlid',m,-2.); s.emlid.parent=s.lid; s.world_follow()
    def smooth(s,o): o.data.polygons.foreach_set('use_smooth',np.ones(len(o.data.polygons),bool)); return o
    def world_follow(s):
        W=s.sc.world.node_tree; sx=[n for n in W.nodes if n.type=='SEPXYZ'][0]; to=[l.to_socket for l in W.links if l.from_node==sx]; tc=[n for n in W.nodes if n.type=='TEX_COORD'][0]; d=W.nodes.new('ShaderNodeVectorMath'); d.operation='DOT_PRODUCT'; W.links.new(tc.outputs['Generated'],d.inputs[0]); [W.links.new(d.outputs['Value'],t) for t in to]; s.wup=d.inputs[1]
    def pose(s,v):
        from mathutils import Matrix, Vector; t,a,D=v['t'],v['a'],v['D']; st,ct,sa,ca=math.sin(t),math.cos(t),math.sin(a),math.cos(a); T=np.array([v['x'],v['y'],v['z']]); off=np.array([st*sa,-st*ca,ct]); r=np.array([ca,sa,0.]); f=-off; u=np.cross(r,f); m=np.eye(4); m[:3,0],m[:3,1],m[:3,2],m[:3,3]=r,u,-f,(T+off*D)*U; s.co.matrix_world=Matrix(m.tolist()); q=min(1.,max(0.,(abs(t)-.15)/.95)); q=q*q*(3-2*q); s.sky.default_value=.58*(1-q)+.26*q; s.rim.data.energy=.9*(1-q)+2.6*q; s.sun.data.energy=4.3*(1-q)+3.1*q; w=(np.array([-.62,.50,.92])*(1-q)+np.array([-.80,.62,.34])*q); d=w[0]*r+w[1]*u+w[2]*off; s.sun.rotation_euler=Vector(d.tolist()).to_track_quat('Z','Y').to_euler(); d=.62*r+.80*u-(.10+.35*q)*off; s.rim.rotation_euler=Vector(d.tolist()).to_track_quat('Z','Y').to_euler(); s.wup.default_value=off.tolist(); H=cellbl.HZ; H['near'].default_value=1e5; H['scale'].default_value=1e5; H['zdep'].default_value=58*U
    def frame(s,f):
        from mathutils import Matrix, Euler; v,e,R_=shot(s.name,f/FPS); v={k_:float(x_) for k_,x_ in v.items()}; e,R_=float(e),float(R_); s.pose(v); away=bool(e>.999); L=s.lid; L.hide_render=away; s.emlid.hide_render=away or e<.004; s.em.hide_render=e<.004 or R_>4.2e4
        L.matrix_world=Matrix.Translation(np.array([-3000*e,-26000*e**1.35,34000*e**1.1]).tolist() and [(-3000*e)*U,(-26000*e**1.35)*U,(34000*e**1.1)*U])@Euler((deg(-30*e),deg(6*e),deg(4*e))).to_matrix().to_4x4(); s.H.default_value=min(R_,1e6)*U if R_>0 else -5000*U
def lin_u8(c): return (c.astype(np.float32)/255)
if __name__=='__main__':
    A=sys.argv[sys.argv.index('--')+1:]; nm,W_,H_,SPP,spec,out=A[0],int(A[1]),int(A[2]),int(A[3]),A[4],A[5]; F=Wide(nm,W_,H_,SPP); N=int(DUR[nm]*FPS); fs=range(N) if spec=='all' else range(*[int(x) if x else d for x,d in zip(spec.split(':'),(0,N,1))]) if ':' in spec else [min(N-1,int(float(x)*(N-1)) if '.' in x else int(x)) for x in spec.split(',')]; os.makedirs(out,exist_ok=True)
    for f in fs:
        p=f'{out}/{nm}_{f:04d}'
        if any(os.path.exists(p+e) for e in ('.exr','.jpg','.png')): continue
        t=time.time(); F.frame(f); F.save(p+'.tmp.exr'); os.rename(p+'.tmp.exr',p+'.exr'); log('frame',f,round(time.time()-t,1),'s')
