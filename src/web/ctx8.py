# ctx8.py W SPP — the whole cut of the cell seen straight from above, for the live page (the detailed window included)
import sys, os; HOME=os.path.expanduser('~/living_cell'); sys.path[:0]=[HOME,HOME+'/real']; os.environ.setdefault('GEO',HOME+'/real/geo8')
import wide8; from wide8 import *
A=sys.argv[sys.argv.index('--')+1:]; W_=int(A[0]); SPP=int(A[1]); X0_,X1_,Y0_,Y1_=-20600.,14600.,-1700.,7200.; H_=int(round(W_*(Y1_-Y0_)/(X1_-X0_)/2)*2); F=Wide('cal',W_,H_,SPP)
v=dict(x=(X0_+X1_)/2,y=(Y0_+Y1_)/2,z=0.,D=9000.,t=0.,a=0.); F.pose(v); F.c.type='ORTHO'; F.c.ortho_scale=(X1_-X0_)*U; F.c.clip_start=.01; F.c.clip_end=5000
for o in (F.low,F.lid,F.em,F.emlid): o.hide_render=True
F.sc.render.film_transparent=True; F.sc.render.image_settings.color_mode='RGBA'; os.makedirs('web',exist_ok=True); F.save('web/ctx.exr'); log('ctx',W_,H_)
