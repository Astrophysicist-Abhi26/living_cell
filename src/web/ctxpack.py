import sys, os; sys.path[:0]=['/home/user/living_cell/py','/home/user/living_cell']; import numpy as np; from grade import load, grade; from PIL import Image; Image.MAX_IMAGE_PIXELS=None
W=int(sys.argv[1]); a=load('web/ctx.exr'); im=grade(a); e=Image.open('/media/user/Elements/living_cell/face/em_face.png'); print(im.shape,e.size,e.mode); al=e.getchannel('A').resize((im.shape[1],im.shape[0]),Image.LANCZOS); I=Image.fromarray(np.dstack([im,np.asarray(al)]),'RGBA'); H=round(W*im.shape[0]/im.shape[1]); I=I.resize((W,H),Image.LANCZOS)
for q in (70,80): I.save(f'web/cell_{q}.webp',quality=q,method=6); print(q,os.path.getsize(f'web/cell_{q}.webp')//1000,'kB')
I.convert('RGB').resize((1600,404),Image.LANCZOS).save('web/ctx_look.jpg',quality=90); g=e.getchannel('L'); g=g.resize((5120,round(5120*g.size[1]/g.size[0])),Image.LANCZOS)
for q in (60,75): g.save(f'web/scan_{q}.webp',quality=q,method=6); print('scan',q,os.path.getsize(f'web/scan_{q}.webp')//1000,'kB')
