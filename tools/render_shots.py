import subprocess,os,shutil,sys
# Screenshots at 720x1280: python tools/render_shots.py name="--start=... --seed=9" ...  -> build/shots/st/<name>/f*.png (frame 215 is settled).
# args: name=startargs...
jobs=[a.split('=',1) for a in sys.argv[1:]]
open('override.cfg','w').write('[display]\n\nwindow/size/window_width_override=0\nwindow/size/window_height_override=0\n')
try:
    for name,args in jobs:
        d='build/shots/st/'+name
        shutil.rmtree(d,ignore_errors=True); os.makedirs(d)
        subprocess.run(['C:/Godot/Godot_v4.7.2-stable_win64_console.exe','--path','.','--resolution','720x1280','--write-movie',d+'/f.png','--fixed-fps','30','--quit-after','220','--']+args.split()+['--zoom=1.3'],capture_output=True,timeout=280)
        print('done',name,flush=True)
finally:
    os.remove('override.cfg')
