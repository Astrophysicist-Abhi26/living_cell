# fixmix.py — whole complexes that the protein table puts in the wrong place are exchanged for one that belongs there: no Mediator, no apoptosome and no loose membrane proteins in the cytosol
import numpy as np, json, os
R=os.path.expanduser('~/living_cell/real/'); L=json.load(open(R+'lib8.json') if os.path.exists(R+'lib8.json') else open('/media/user/Elements/living_cell/build/v8/lib8.json')); k=[m['k'] for m in L]
for f in ('crowd_r.npz','crowd.npz'):
    z=dict(np.load(R+f)); s,C,CO=z['sid'].copy(),z['C'].copy(),z['CO']; cy=CO==np.bincount(CO[s==k.index('tric')]).argmax(); n0=len(s)
    for bad,good in (('picmed','ic48'),('apopt','tric'),('dgat','tric'),('tom','tric'),('trpml','tric'),('seipin','tric'),('miro','h_eno1' if 'h_eno1' in k else 'eno'),('h_immt','tric'),('h_slc3a2','tric'),('h_ganab','eno')):
        if bad not in k: continue
        b,g=k.index(bad),k.index(good); m=(s==b)&cy; o=(z['sid']==g)&cy
        if m.sum(): c=np.bincount(C[o]).argmax(); s[m]=g; C[m]=c
        print(f,bad,'->',good,int(m.sum()))
    z['sid'],z['C']=s,C; assert len(s)==n0; np.savez(R+'tmp_'+f,**z); os.replace(R+'tmp_'+f,R+f)
