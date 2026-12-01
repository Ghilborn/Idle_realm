"""Tiles side by side, 3x (tier 3 review): blender -b --python tools/blender/tile_row.py -- <out> <tile.png> ..."""
import sys
sys.path.append("A:/IdleRealm/.claude/worktrees/town-ground/tools/blender")
import common as C, numpy as np
a=sys.argv[sys.argv.index("--")+1:]
out=a[0]; ims=[C.load_rgba(f)[40:128] for f in a[1:]]
w=sum(i.shape[1] for i in ims); h=ims[0].shape[0]
cv=np.zeros((h,w,4),np.float32); x=0
for i in ims:
    cv[:, x:x+i.shape[1]]=i; x+=i.shape[1]
cv=np.repeat(np.repeat(cv,3,0),3,1)
C.save_rgba(cv,out)
