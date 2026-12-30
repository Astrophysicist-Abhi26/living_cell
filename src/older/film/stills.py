import sys, os; sys.path.insert(0, os.path.expanduser('~/living_cell'))
from build import *
A = sys.argv[sys.argv.index('--') + 1:]; W, H, SPP = int(A[0]), int(A[1]), int(A[2]); n = lambda x, y, z=-8: (x, y, z); d = math.radians
V = {'whole': (230, 0, -8, 5300, 0, 0), 'open': (330, 30, -8, 2350, 0, 0), 'nucleus': (-400, -120, -8, 1420, 12, 0), 'pore': (-20, 12, -6, 330, 44, 112), 'nucleolus': (-560, -240, -8, 420, 34, 0), 'er': (-60, 470, -10, 330, 48, 10), 'golgi': (235, 690, -8, 520, 46, 0), 'centro': (560, -115, -8, 720, 26, 0), 'mito': (520, -872, -8, 560, 47, 8), 'mvb': (1025, 160, -8, 400, 50, -15), 'lyso': (715, 422, -8, 330, 48, -20), 'side': (180, 0, -200, 5600, 62, -25)}
for name in A[3:]:
    x, y, z, D, t, a = V[name]; v = dict(x=x, y=y, z=z, D=D, t=d(t), a=d(a)); s = Shot([v], W, H, SPP); s.membranes()
    if D > 1500 or name == 'side': s.body()
    s.strands(); s.molecules(); s.save(f'{R}/out/{name}.exr'); s.save(f'{R}/out/{name}_2.exr') if os.environ.get('TWICE') else None
