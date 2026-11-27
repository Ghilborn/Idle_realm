"""Prototype anatomy script to test 3D voxel generation and count."""
import math
import numpy as np

def distance_point_to_segment(p, a, b):
    ab = b - a
    t = np.dot(p - a, ab) / (np.dot(ab, ab) + 1e-9)
    t = np.clip(t, 0.0, 1.0)
    proj = a + t * ab
    return np.linalg.norm(p - proj)

print("Starting anatomy test...")
