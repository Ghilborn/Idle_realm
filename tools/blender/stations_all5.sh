cd /a/IdleRealm
KIT3_FACINGS=1 KIT3_RICH=1 KIT3_GV_DIV=3 KIT3_S2=4 KIT3_BEVEL=0.006 KIT3_AO_DIST=0.05 KIT3_GRAIN=44 KIT3_FIRE_CELL=0.035 KIT3_FIRE_LIFT=0.1 KIT3_FIRE_BOOST=2 KIT3_DAY_FIRE=1 "A:/Tools/blender/blender.exe" -b --python tools/blender/kit3_render.py -- stations build/stations_t5 --samples=24 --noshadow --only=forge,anvil,smelter,carpenter_bench_E,fletching_bench,tanning_rack,spinning_wheel,spinning_wheel_2,loom,leather_bench,oven,cauldron,alchemist_table,scribe_table,enchanter_table,cooking_pot,training_dummy,forge_N,forge_W,forge_S,anvil_N,anvil_W,anvil_S,smelter_N,smelter_W,smelter_S,carpenter_bench_N,carpenter_bench_W,carpenter_bench_S,fletching_bench_N,fletching_bench_W,fletching_bench_S,tanning_rack_N,tanning_rack_W,tanning_rack_S,spinning_wheel_N,spinning_wheel_W,spinning_wheel_S,spinning_wheel_2_N,spinning_wheel_2_W,spinning_wheel_2_S,loom_N,loom_W,loom_S,leather_bench_N,leather_bench_W,leather_bench_S,oven_N,oven_W,oven_S,cauldron_N,cauldron_W,cauldron_S,alchemist_table_N,alchemist_table_W,alchemist_table_S,scribe_table_N,scribe_table_W,scribe_table_S,enchanter_table_N,enchanter_table_W,enchanter_table_S,cooking_pot_N,cooking_pot_W,cooking_pot_S,training_dummy_N,training_dummy_W,training_dummy_S 2>&1 | grep -E "Traceback|Error |saved|Time" | tail -3
python - <<'PY'
import json
from PIL import Image
d="build/stations_t5"
js=json.load(open(d+"/stations.json"))["pieces"]; sh=None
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
