cd /a/IdleRealm
KIT3_RICH=1 KIT3_GV_DIV=3 KIT3_S2=4 KIT3_BEVEL=0.006 KIT3_AO_DIST=0.05 KIT3_GRAIN=44 KIT3_FIRE_CELL=0.035 KIT3_FIRE_LIFT=0.1 KIT3_FIRE_BOOST=2 KIT3_DAY_FIRE=1 "A:/Tools/blender/blender.exe" -b --python tools/blender/kit3_render.py -- stations build/stations_t1 --samples=24 --noshadow --only=forge,anvil,smelter,carpenter_bench_E,fletching_bench,tanning_rack,spinning_wheel,spinning_wheel_2,loom,leather_bench,oven,cauldron,alchemist_table,scribe_table,enchanter_table,cooking_pot,training_dummy 2>&1 | grep -E "Traceback|Error |saved|Time" | tail -3
python - <<'PY'
import json
from PIL import Image
d="build/stations_t1"
js=json.load(open(d+"/stations.json"))["pieces"]; sh=Image.open(d+"/stations.png").convert("RGBA")
tiles=[]
for i in js:
    x,y,w,h=js[i]["rect"]; tiles.append(sh.crop((x,y,x+w,y+h)))
cell=560; cols=5; rows=(len(tiles)+cols-1)//cols
o=Image.new("RGB",(cols*cell,rows*cell),(36,34,32))
for k,t in enumerate(tiles):
    s=min((cell-20)/t.width,(cell-20)/t.height,2.0); t=t.resize((int(t.width*s),int(t.height*s)),Image.LANCZOS)
    o.paste(t,((k%cols)*cell+(cell-t.width)//2,(k//cols)*cell+(cell-t.height)//2),t)
o.save(d+"/contact.png"); print("contact done")
PY
