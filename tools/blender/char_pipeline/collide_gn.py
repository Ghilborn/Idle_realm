"""Push-out-only body collision for loose cloth (skirt, apron): a Geometry Nodes modifier that, after the armature has
posed the cloth, moves vertices that lie inside the POSED body out of it, weighted by the cloth's "collide" vertex group,
as SMOOTHLY as possible (round 5: no tears, no creases):
  stage 1 (ray): a vertex truly inside is carried along the cloth's own OUTWARD direction (cloth normal, flipped to point
    away from the body's upright axis) to where that ray leaves the body, plus `offset`; the displacement is limited to
    `max_move` per vertex, and the displacement FIELD is blurred over the cloth `blur1` times, so neighbours move together
    and the cloth drapes over the thigh instead of being cut;
  stage 2 (skin): whatever is still inside (the blur dilutes stage 1) goes out along the nearest skin normal, blurred `blur2`
    times, never more than `max_move2`.
Vertices outside the body are not moved by their own test, only dragged by the blur.

Sprite note: the modifier reads the body's evaluated (posed) geometry, so the body object must stay in the depsgraph when
sprites are rendered, and the cloth is read from the evaluated object (voxkit.py already does `evaluated_get`)."""
import bpy


def _stage(tree, N, L, geo_in, body_geo, wattr, offset, ray, blur, max_move, axis_y, max_exit, margin):
    pos = N.new("GeometryNodeInputPosition"); nor = N.new("GeometryNodeInputNormal")
    def vm(op):
        n = N.new("ShaderNodeVectorMath"); n.operation = op; return n
    def mm(op, a=None, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        if a is not None: n.inputs[0].default_value = a
        if b is not None: n.inputs[1].default_value = b
        return n
    sp = N.new("GeometryNodeSampleNearestSurface"); sp.data_type = "FLOAT_VECTOR"
    sn = N.new("GeometryNodeSampleNearestSurface"); sn.data_type = "FLOAT_VECTOR"
    bnor = N.new("GeometryNodeInputNormal")
    for s in (sp, sn):
        L.new(body_geo, s.inputs["Mesh"]); L.new(pos.outputs["Position"], s.inputs["Sample Position"])
    L.new(pos.outputs["Position"], sp.inputs["Value"]); L.new(bnor.outputs["Normal"], sn.inputs["Value"])
    sub = vm("SUBTRACT"); L.new(pos.outputs["Position"], sub.inputs[0]); L.new(sp.outputs[0], sub.inputs[1])
    h = vm("DOT_PRODUCT"); L.new(sub.outputs[0], h.inputs[0]); L.new(sn.outputs[0], h.inputs[1])
    lack = mm("SUBTRACT", offset, None); L.new(h.outputs["Value"], lack.inputs[1])
    nb_push = vm("SCALE"); L.new(sn.outputs[0], nb_push.inputs[0]); L.new(lack.outputs[0], nb_push.inputs["Scale"])
    target = nb_push                                    # displacement vector (skin stage)
    if ray:
        sep = N.new("ShaderNodeSeparateXYZ"); L.new(pos.outputs["Position"], sep.inputs[0])
        ry = mm("SUBTRACT", None, axis_y); L.new(sep.outputs["Y"], ry.inputs[0])
        rad = N.new("ShaderNodeCombineXYZ"); L.new(sep.outputs["X"], rad.inputs["X"]); L.new(ry.outputs[0], rad.inputs["Y"])
        # round 5: the push direction is the smooth RADIAL direction of the skirt cone (away from the body's upright axis),
        # not the wrinkled cloth normal: neighbouring pleats then move the same way (no shredding)
        n2 = vm("NORMALIZE"); L.new(rad.outputs[0], n2.inputs[0])
        rc = N.new("GeometryNodeRaycast")
        L.new(body_geo, rc.inputs["Target Geometry"]); L.new(pos.outputs["Position"], rc.inputs["Source Position"])
        L.new(n2.outputs[0], rc.inputs["Ray Direction"]); rc.inputs["Ray Length"].default_value = max_exit
        # displacement along the ray = (hit distance + offset) * n2
        hd = mm("ADD", None, offset); L.new(rc.outputs["Hit Distance"], hd.inputs[0])
        dray = vm("SCALE"); L.new(n2.outputs[0], dray.inputs[0]); L.new(hd.outputs[0], dray.inputs["Scale"])
        negb = N.new("FunctionNodeCompare"); negb.data_type = "FLOAT"; negb.operation = "LESS_THAN"
        L.new(h.outputs["Value"], negb.inputs[0]); negb.inputs[1].default_value = 0.0
        hit = N.new("FunctionNodeBooleanMath"); hit.operation = "AND"
        L.new(rc.outputs["Is Hit"], hit.inputs[0]); L.new(negb.outputs["Result"], hit.inputs[1])
        sw = N.new("GeometryNodeSwitch"); sw.input_type = "VECTOR"
        L.new(hit.outputs[0], sw.inputs["Switch"]); L.new(nb_push.outputs[0], sw.inputs["False"]); L.new(dray.outputs[0], sw.inputs["True"])
        target = sw
    ins = N.new("FunctionNodeCompare"); ins.data_type = "FLOAT"; ins.operation = "LESS_THAN"
    L.new(h.outputs["Value"], ins.inputs[0]); ins.inputs[1].default_value = margin
    insf = mm("MULTIPLY", None, 1.0); L.new(ins.outputs["Result"], insf.inputs[0])
    wt = mm("MULTIPLY"); L.new(insf.outputs[0], wt.inputs[0]); L.new(wattr, wt.inputs[1])
    mv = vm("SCALE"); L.new(target.outputs[0], mv.inputs[0]); L.new(wt.outputs[0], mv.inputs["Scale"])
    cl = vm("SCALE"); L.new(mv.outputs[0], cl.inputs[0])          # clamp the length of the displacement
    ln = vm("LENGTH"); L.new(mv.outputs[0], ln.inputs[0])
    fac = mm("DIVIDE", max_move, None); lim = mm("MAXIMUM", None, 1e-6); L.new(ln.outputs["Value"], lim.inputs[0])
    L.new(lim.outputs[0], fac.inputs[1]); one = mm("MINIMUM", None, 1.0); L.new(fac.outputs[0], one.inputs[0])
    L.new(one.outputs[0], cl.inputs["Scale"])
    bl = N.new("GeometryNodeBlurAttribute"); bl.data_type = "FLOAT_VECTOR"
    L.new(cl.outputs[0], bl.inputs["Value"]); bl.inputs["Iterations"].default_value = blur; bl.inputs["Weight"].default_value = 1.0
    setp = N.new("GeometryNodeSetPosition")
    L.new(geo_in, setp.inputs["Geometry"]); L.new(bl.outputs["Value"], setp.inputs["Offset"])
    return setp.outputs["Geometry"]


def add_collider(o, body, offset=0.025, name="CollideBody", axis_y=0.05, max_exit=0.5, blur1=12, blur2=4,
                 max_move=0.5, max_move2=0.04):
    tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
    tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = tree.nodes; L = tree.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = body; oi.transform_space = "RELATIVE"
    wa = N.new("GeometryNodeInputNamedAttribute"); wa.data_type = "FLOAT"; wa.inputs["Name"].default_value = "collide"
    g1 = _stage(tree, N, L, gi.outputs[0], oi.outputs["Geometry"], wa.outputs["Attribute"], offset, True, blur1, max_move, axis_y, max_exit, 0.0)
    g2 = _stage(tree, N, L, g1, oi.outputs["Geometry"], wa.outputs["Attribute"], 0.006, False, blur2, max_move2, axis_y, max_exit, 0.0)
    L.new(g2, go.inputs[0])
    m = o.modifiers.new("Collide", "NODES"); m.node_group = tree
    return m
