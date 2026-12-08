"""Drowned Mariner voxel canvas from the TRELLIS GLB (voxelise_split.py -> mariner_vox.npz). Parts: 1 body, 2 anchor, 3 lantern."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE)
sys.path.insert(0, BL)
from hero_v6.sdf_core import VoxelCanvas
REPO = os.path.dirname(os.path.dirname(BL)); NPZ = os.path.join(REPO, "build", "mockups", "mariner_grid", "mariner_vox.npz")
VOX = 1.0 / 168.0
PID = {"body": 1, "anchor": 2, "lantern": 3}

def build_canvas():
    d = np.load(NPZ); occ = d["occ"]; lo = d["origin"]
    cv = VoxelCanvas(nx=occ.shape[0], ny=occ.shape[1], nz=occ.shape[2], x0=float(lo[0]) + 0.5, y0=float(lo[1]) + 0.5, z0=float(lo[2]) + 0.5)
    cv.occ[:] = occ; cv.rgb[:] = d["rgb"]; cv.mat[:] = d["mat"]; cv.part[:] = d["part"]
    return cv
