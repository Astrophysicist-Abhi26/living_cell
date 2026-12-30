# sheet.py OUT.jpg WIDTH NCOLS files... — contact sheet with names
import sys; sys.path.insert(0,'/home/user/living_cell/py'); from PIL import Image, ImageDraw
o,w,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); fs=sys.argv[4:]; ims=[]
for f in fs: im=Image.open(f).convert('RGB'); im=im.resize((w,round(im.height*w/im.width)),Image.LANCZOS); d=ImageDraw.Draw(im); t=f.split('/')[-1]; d.rectangle((0,0,8+7*len(t),16),fill=(0,0,0)); d.text((4,2),t,fill=(255,255,255)); ims.append(im)
h=max(i.height for i in ims); S=Image.new('RGB',(w*n,h*((len(ims)+n-1)//n)))
for i,im in enumerate(ims): S.paste(im,(i%n*w,i//n*h))
S.save(o,quality=90)
