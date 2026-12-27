from PIL import Image, ImageDraw, ImageFont
O='build/villa_terrace_v5_%s_1080x1920.jpg'
import glob
ff=[f for f in glob.glob('/usr/share/fonts/**/*.ttf',recursive=True) if 'DejaVuSans-Bold' in f or 'LiberationSans-Bold.' in f]
F=ImageFont.truetype(ff[0],24) if ff else ImageFont.load_default(24)
def sheet(name,cells,cols,rows,foot):
    H=1920-40; w,h=1080//cols,H//rows
    S=Image.new('RGB',(1080,1920),(14,16,18)); d=ImageDraw.Draw(S)
    for i,(n,t) in enumerate(cells):
        im=Image.open(f'/tmp/villa/{n}.png').convert('RGB'); k=max(w/im.width,h/im.height)
        im=im.resize((round(im.width*k)+1,round(im.height*k)+1),Image.LANCZOS); x=(im.width-w)//2; y=(im.height-h)//2
        im=im.crop((x,y,x+w,y+h)); px,py=i%cols*w,i//cols*h; S.paste(im,(px,py))
        b=d.textbbox((0,0),t,font=F); d.rectangle((px+8,py+8,px+24+b[2],py+20+b[3]),fill=(14,16,18)); d.text((px+16,py+12),t,font=F,fill=(245,240,225))
        d.rectangle((px,py,px+w-1,py+h-1),outline=(14,16,18),width=2)
    d.text((14,1886),foot,font=F,fill=(200,200,190)); S.save(O%name,quality=90)
foot="Game renderer (Godot, Mobile), test scene, not a town"
sheet('day_night',[('c_v14','Day'),('c_v22','Night'),('c_vod','Opened, day'),('c_vo','Opened, night'),('c_vud','Upstairs, day'),('c_vun','Upstairs, night')],2,3,foot)
sheet('beside_tavern',[('c_v14','Villa, day'),('c_t14','Garden tavern, day'),('c_v22','Villa, night'),('c_t22','Garden tavern, night'),('c_vo','Villa, opened'),('c_to','Garden tavern, opened')],2,3,foot)
sheet('closeups',[('k_steps','Steps and balustrade'),('k_hall','Laid table, chandelier'),('k_up','Upstairs'),('k_roof','Roof and chimney at the back'),('k_kit','Kitchen'),('b_o','Blocky look')],2,3,foot)
sheet('in_the_game',[('in7_c1_h14','Running game, day'),('in7_c1_h22','Night'),('in7_c2_h14','Hero inside, day'),('in1_c2_h14','Street side: steps still sunk')],2,2,"Running game, new town layout 9 (developer option)")
