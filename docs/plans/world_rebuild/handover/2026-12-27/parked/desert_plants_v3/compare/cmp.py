"""cmp.py dir out name...: sheet front, side; model front, left, iso day (fine and lo at game scale x3)"""
import sys, subprocess, os
sys.argv[1]=os.path.abspath(sys.argv[1])
from PIL import Image
D,out=sys.argv[1:3]
W='WORK/plants6/w/'
#      sheet, front box centre x, side centre x, ground y, px per unit, half width px, top y
INFO={'de_joshua':('r0',233,1125,695,137,220,50),'de_joshua_b':('r1',240,1120,670,209,222,30),'de_cactus_tall':('r2',229,1120,703,238,175,25),'de_agave':('r3',235,1118,577,320,215,190),
 'de_cactus_barrel':('r4',236,1115,558,461,215,195),'de_prickly_pear':('r5',262,1142,628,347,235,95)}
X0={'de_joshua':214,'de_joshua_b':257,'de_cactus_tall':229,'de_agave':225,'de_cactus_barrel':236,'de_prickly_pear':284}
def run(o,mode,w,h,ppu,light,*items):
    subprocess.run(['REPO/tools/world3d/cloud/w3','blender',W+'render.py','--',D,o,mode,str(w),str(h),str(ppu),light]+list(items),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,cwd='REPO')
    im=Image.open(o).convert('RGB')
    os.remove(o); return im
def pair(n,H=760):
    sh,cx,sx,gy,ppu,hw,ty=INFO[n]
    im=Image.open('WORK/ref/%s.jpg'%sh).convert('RGB')
    k=H/(gy+22-ty); w=int(hw*2*k)
    a=[im.crop((c-hw,ty,c+hw,gy+22)).resize((w,H),3) for c in (cx,sx)]
    cz=(gy+22-H/k/2); cz=(gy-cz)/ppu
    off=(cx-X0[n])/ppu  # to the right on the sheet
    c=.7071
    f=run(W+'_f.png','front',w,H,ppu*k,'black','at=%f,%f,%f'%(off*c,off*c,cz),n+'@0,0')
    l=run(W+'_l.png','left',w,H,ppu*k,'black','at=0,0,%f'%cz,n+'@0,0')
    return a+[f,l]
if __name__=='__main__':
    rows=[]
    for n in sys.argv[3:]:
        p=pair(n)
        o=Image.new('RGB',(sum(i.width for i in p),760)); x=0
        for i in (p[0],p[2],p[1],p[3]): o.paste(i,(x,0)); x+=i.width
        rows.append(o)
    B=Image.new('RGB',(max(r.width for r in rows),760*len(rows)))
    for i,r in enumerate(rows): B.paste(r,(0,760*i))
    B.save(out); print(B.size)
