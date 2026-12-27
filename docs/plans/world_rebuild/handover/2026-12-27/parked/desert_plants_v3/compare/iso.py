"""iso.py dir out [light]: all six at the game's angle, 71 px a unit, fine and lo; enlarged"""
import sys, os
sys.argv=[sys.argv[0],sys.argv[1],sys.argv[2]]+sys.argv[3:]
import cmp
N=['de_joshua','de_joshua_b','de_cactus_tall','de_agave','de_cactus_barrel','de_prickly_pear']
def row(lo,light,ppu,W,H,turn=0):
    r=[-5.4,-2.1,.3,2.0,3.35,4.8]; it=[]
    for n,x in zip(N,r):
        it.append('%s%s@%f,%f,%f'%(n,'_lo' if lo else '',x*.7071,x*.7071,turn))
    return cmp.run('WORK/plants6/w/_i.png','iso',W,H,ppu,light,'at=-.35,-.35,1.7',*it)
if __name__=='__main__':
    from PIL import Image
    light=sys.argv[3] if len(sys.argv)>3 else 'day'; k=float(sys.argv[4]) if len(sys.argv)>4 else 2
    a=[row(lo,light,71*k,int(860*k),int(400*k)) for lo in (0,1)]
    o=Image.new('RGB',(a[0].width,a[0].height*2)); o.paste(a[0],(0,0)); o.paste(a[1],(0,a[0].height)); o.save(sys.argv[2])
