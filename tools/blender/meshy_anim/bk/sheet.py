import sys,glob,re
from PIL import Image,ImageDraw
d,view,out=sys.argv[1:4]; cols=4; w=int(sys.argv[4]) if len(sys.argv)>4 else 320
fs=sorted(glob.glob(f"{d}/{view}_*.png"),key=lambda p:int(re.findall(r'_(\d+)\.png$',p)[0]))
ims=[Image.open(f).convert('RGB') for f in fs]; h=round(ims[0].height*w/ims[0].width)
rows=(len(ims)+cols-1)//cols; S=Image.new('RGB',(cols*w,rows*h),(30,30,30))
for i,im in enumerate(ims):
    t=im.resize((w,h),Image.LANCZOS); ImageDraw.Draw(t).text((6,4),f"f{i:02d}",fill=(255,255,0)); S.paste(t,((i%cols)*w,(i//cols)*h))
S.save(out); print(out,S.size)
