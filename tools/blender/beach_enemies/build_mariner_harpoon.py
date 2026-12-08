"""Drowned Mariner, harpoon variant: the anchor is taken out and the hero spear (weapon_models._build_spear_grid,
unchanged art) is put through the right fist, shaft along -y (tip forward), blade plane upright, gripped at the spear's
own grip point (its z = 0, about a third up the shaft). The spear's voxel (0.0076 hero units) maps 1:1 onto the
mariner's 1/168 voxel, which makes the harpoon 0.9 of his height. Part 2 = harpoon, riding r_hand (rig_mariner.py).
Must run inside Blender (weapon_models imports bpy)."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE)
sys.path.insert(0, BL); sys.path.insert(0, HERE)
import build_mariner_glb as B
from hero_v6.sdf_core import VoxelCanvas, MAT_STEEL, MAT_GOLD, MAT_LEATHER, MAT_CLOTH, MAT_EMISSIVE
VOX = B.VOX; NPZ = B.NPZ; PID = {"body": 1, "harpoon": 2, "lantern": 3}
ANIMS = [("stance", 4), ("run", 6), ("thrust", 6), ("die", 6)]
POSE_FN = "get_pose_harpoon"
RUST_STEEL = False          # keep the spearhead bright steel (the anchor variant turns steel into matte rust)


def build_canvas():
    import weapon_models as W
    d = np.load(NPZ); occ = d["occ"].copy(); rgb = d["rgb"].copy(); mat = d["mat"].copy(); part = d["part"].copy()
    lo = d["origin"].astype(float); hv = float(d["hv"]); zmin = float(d["zmin"])
    x0, y0, z0 = lo + 0.5
    # grip = the fist round the anchor shank (anchor voxels at hand height)
    I, J, K = np.nonzero(occ & (part == 2)); mz = (K + z0) / hv + zmin
    sel = (mz > 0.0) & (mz < 0.06)
    gi, gj, gk = float(I[sel].mean()), float(J[sel].mean()), float(K[sel].mean())
    print("grip model", round((gi + x0) / hv, 3), round((gj + y0) / hv, 3), round((gk + z0) / hv + zmin, 3))
    a2 = part == 2; occ[a2] = False; mat[a2] = 0; part[a2] = 0; rgb[a2] = 0
    g = W._build_spear_grid()
    a, b, c = np.nonzero(g.mat > 0)
    X, Y, Z = a + g.x0, b + g.y0, c + g.z0                       # spear voxels, origin at its grip
    i = np.rint(gi + X).astype(int); j = np.rint(gj - Z).astype(int); k = np.rint(gk + Y).astype(int)
    pf = max(0, -int(j.min()) + 2); pb = max(0, int(j.max()) - occ.shape[1] + 3)
    pad3 = ((0, 0), (pf, pb), (0, 0))
    occ = np.pad(occ, pad3); mat = np.pad(mat, pad3); part = np.pad(part, pad3); rgb = np.pad(rgb, pad3 + ((0, 0),))
    j += pf; y0 -= pf
    free = ~occ[i, j, k]
    print("harpoon voxels", len(i), "blocked by body", int((~free).sum()))
    mmap = np.full(16, MAT_STEEL, np.uint8)
    mmap[[W.M_GOLD]] = MAT_GOLD; mmap[[W.M_WOOD, W.M_LEATHER]] = MAT_LEATHER; mmap[[W.M_CLOTH]] = MAT_CLOTH
    mmap[[W.M_GEM_BLUE, W.M_GEM_PURPLE]] = MAT_EMISSIVE
    i, j, k = i[free], j[free], k[free]; sm = g.mat[a[free], b[free], c[free]]
    occ[i, j, k] = True; part[i, j, k] = 2; mat[i, j, k] = mmap[sm]; rgb[i, j, k] = g.rgb[a[free], b[free], c[free]]
    cv = VoxelCanvas(nx=occ.shape[0], ny=occ.shape[1], nz=occ.shape[2], x0=x0, y0=y0, z0=z0)
    cv.occ[:] = occ; cv.rgb[:] = rgb; cv.mat[:] = mat; cv.part[:] = part
    return cv
