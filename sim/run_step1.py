
import sys, time, os
sys.path.insert(0,'/home/claude/living_cell/sim')
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np, pandas as pd
import step1 as S
P='/mnt/user-data/uploads/GPU_Workstation/media/user/Elements/living_cell/data/itzhak2016_supp1.xlsx'
if __name__=='__main__':
    h=S.hela(P); p=(h.n/h.n.sum()).values; k=h.kda.values
    print('HeLa cytosolic proteins',len(h),'copies %.3g'%h.n.sum(),'number-mean kDa %.1f'%(p@k),'max kDa',k.max(),flush=True)
    jobs=[(S.mono,(f,.025,800,60,21)) for f in (.05,.1,.2,.3)]+[(S.mono,(.2,.0125,400,40,31))]
    jobs+=[(S.mix,(f,.025,1200,50,41,k,p)) for f in (.1,.2,.3)]
    jobs+=[(S.mono,(f,.05,1000,120,22)) for f in (.0005,.05,.1,.2,.3)]+[(S.mix,(f,.05,1200,100,42,k,p)) for f in (.1,.2,.3)]
    rows=[]; t=time.time()
    with ProcessPoolExecutor(2) as ex:
        fs=[ex.submit(f,a) for f,a in jobs]
        for q in as_completed(fs):
            r=q.result(); r=r if isinstance(r,list) else [r]; rows+=r
            for x in r: print(round(time.time()-t),{a:(round(float(b),4) if a!='test' else b) for a,b in x.items()},flush=True)
            pd.DataFrame(rows).to_csv('/home/claude/results/step1_runs.csv',index=False)
