
import numpy as np, readdy, time, sys, json
def run(phi, N, T_tau, seed):
    d=5.0; D=100.0; k=40.0           # nm, nm2/us, kT/nm2 (force constant)
    sig=d+np.sqrt(np.pi/(2*k))       # Barker-Henderson: the soft sphere acts like a hard one of diameter d
    L=(np.pi/6*d**3*N/phi)**(1/3); tau=d*d/D; dt=0.2/(k*D)   # us
    rng=np.random.default_rng(seed); pos=np.empty((0,3))
    while len(pos)<N:                # random start without overlap
        p=rng.random(3)*L-L/2
        if len(pos): 
            q=pos-p; q-=L*np.rint(q/L)
            if (q**2).sum(1).min()<(d*(.97 if phi>.25 else 1))**2: continue
        pos=np.vstack([pos,p])
    s=readdy.ReactionDiffusionSystem([L]*3,unit_system=None); s.kbt=1.0
    s.add_species("A",D); s.potentials.add_harmonic_repulsion("A","A",force_constant=k,interaction_distance=sig)
    sim=s.simulation(kernel="SingleCPU"); sim.show_progress=False; sim.add_particles("A",pos)
    per=int(round(.5*tau/dt)); out=[]; sim.observe.particle_positions(per,callback=lambda x: out.append(np.array([[v[0],v[1],v[2]] for v in x])))
    n=int(round((T_tau+5)*tau/dt)); t=time.time(); sim.run(n,dt)
    x=np.array(out); step=np.diff(x,axis=0); step-=L*np.rint(step/L); u=np.concatenate([np.zeros((1,N,3)),np.cumsum(step,0)])[10:]
    lags=np.arange(8,33,3); m=np.array([((u[l:]-u[:-l])**2).sum(2).mean(0) for l in lags]); sl=np.polyfit(lags*per*dt,m,1)[0]/6/D
    g=sl[:N//10*10].reshape(10,-1).mean(1); return dict(phi=phi,N=N,seed=seed,D=float(sl.mean()),err=float(g.std(ddof=1)/10**.5),L=L,wall=time.time()-t)
if __name__=="__main__":
    print(json.dumps(run(float(sys.argv[1]),int(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]))),flush=True)
