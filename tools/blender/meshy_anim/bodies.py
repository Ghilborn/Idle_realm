"""Which base glb: the Meshy body as shipped (default) or the long-arm body (owner 2026-12-18, fingertips at mid-thigh).

resolve(glb, body=None): body "longarm" (or env CP_BODY=longarm) swaps the shipped glb path for
art_src/characters/<sex>/working/Rigged_<Sex>_longarm.glb (made by tools/blender/arm_scale/arm_scale.py).
Used by grip_poses.py / grip_poses_x.py (`--body=longarm`) and the char_pipeline (CP_BODY=longarm, cpkit.paths).
"""
import os


def resolve(glb, body=None):
    body = body or os.environ.get("CP_BODY", "")
    if not body or body == "default":
        return glb
    sex = "male" if "Male" in os.path.basename(glb) else "female"
    p = "A:/IdleRealm/art_src/characters/%s/working/Rigged_%s_%s.glb" % (sex, sex.capitalize(), body)
    if not os.path.exists(p):
        raise SystemExit("body %r: %s missing (run tools/blender/arm_scale/arm_scale.py)" % (body, p))
    return p
