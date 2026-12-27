"""The picture sheets of the decor list, from the pictures that decor_catalogue.gd drew (/tmp/decor/pics, sizes.json) and its /tmp/decor/items.json ([{id, path, array, group}]).
  python3 tools/world3d/decor_sheets.py <folder>"""
import json,sys,collections
from PIL import Image,ImageDraw,ImageFont
items=json.load(open('/tmp/decor/items.json')); S=json.load(open('/tmp/decor/pics/sizes.json'))
F=lambda n,b=False: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'%('-Bold' if b else ''),n)
out=sys.argv[1]; cols=8; W,H=190,240
g=collections.OrderedDict()
for i in items: g.setdefault(i['group'],[]).append(i)
pages=[]
for k,l in g.items():
    rows=(len(l)+cols-1)//cols
    im=Image.new('RGB',(cols*W,60+rows*H),(20,22,26)); d=ImageDraw.Draw(im); d.text((14,14),k,font=F(26,True),fill=(240,225,190))
    for n,i in enumerate(l):
        x,y=(n%cols)*W,60+(n//cols)*H
        try: im.paste(Image.open('/tmp/decor/pics/%s.png'%i['id']).convert('RGB').resize((184,184)),(x+3,y))
        except Exception as e: print(e)
        s=S.get(i['id'],[0,0,0,0])
        d.text((x+6,y+188),i['id'][:24],font=F(12,True),fill=(255,255,255)); d.text((x+6,y+206),'%.1f x %.1f x %.1f, %d tri'%(s[0],s[2],s[1],s[3]),font=F(11),fill=(190,195,200))
    f='%s/%02d_%s.jpg'%(out,len(pages)+1,''.join(c if c.isalnum() else '_' for c in k.lower()).strip('_').replace('__','_')[:44]); im.save(f,quality=88); pages.append(f); print(f,len(l))
