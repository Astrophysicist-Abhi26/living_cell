
import sys, time
sys.path.insert(0,'/home/claude/living_cell/sim')
from concurrent.futures import ProcessPoolExecutor, as_completed
import pandas as pd, step1 as S
if __name__=='__main__':
    jobs=[(f,s,2000,T,sd) for f,sd in ((.1,51),(.05,52)) for s,T in ((.025,60),(.05,240))]
    rows=[]
    with ProcessPoolExecutor(2) as ex:
        for q in as_completed([ex.submit(S.mono,a) for a in jobs]):
            r=q.result(); rows.append(r); print(r,flush=True); pd.DataFrame(rows).to_csv('/home/claude/results/step1_more.csv',index=False)
