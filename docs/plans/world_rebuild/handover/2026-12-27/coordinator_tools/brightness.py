import sys,numpy as np
from PIL import Image
for n in ['a_c1','a_c2','a_c3','a_c4','b_c1','b_c2']+['b_c3']:
    r=[]
    for d in sys.argv[1:]:
        try:a=np.asarray(Image.open(f'{d}/{n}.png').convert('RGB').resize((270,480),Image.BOX)).reshape(-1,3).astype(float)
        except Exception:continue
        l=a@[.299,.587,.114];t=np.sort(l)[-len(l)//200:].mean();b=a[l>=np.sort(l)[-len(l)//100]].mean(0)
        r.append(f"{d}: top {t:.0f} >180 {100*(l>180).mean():.2f}% >110 {100*(l>110).mean():.1f}% rgb {b.astype(int)}")
    print(n,' | '.join(r))
