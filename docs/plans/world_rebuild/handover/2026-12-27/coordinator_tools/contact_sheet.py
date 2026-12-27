import sys
from PIL import Image,ImageDraw
fs=sys.argv[2:];w,h=360,640
im=Image.new('RGB',(w*6,h*((len(fs)+5)//6)))
for i,f in enumerate(fs):
    a=Image.open(f).convert('RGB').resize((w,h),Image.LANCZOS);ImageDraw.Draw(a).text((8,8),f[-9:-4],fill='white');im.paste(a,(i%6*w,i//6*h))
im.save(sys.argv[1],quality=90)
