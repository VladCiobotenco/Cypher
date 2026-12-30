# KT30 joints, stage B: rigid groups + as-built joints. Every joint is created with the assembly at value 0.
import math
JD, KP, JG = adsk.fusion.JointDirections, adsk.fusion.JointKeyPointTypes, adsk.fusion.JointGeometry
P3 = adsk.core.Point3D
OCC = {o.component.name: o for o in root.allOccurrences}


def rigid(name, names):
    kill(name)
    col = adsk.core.ObjectCollection.create()
    for n in names:
        col.add(OCC[n])
    g = root.rigidGroups.add(col, False)
    g.name = name


def kill(name):
    for c_ in des.allComponents:      # Fusion stores joints/groups in the deepest common sub-assembly
        for x in (c_.asBuiltJoints.itemByName(name), c_.rigidGroups.itemByName(name)):
            if x:
                x.deleteMe()


def lims(l, lo, hi, rest=None):
    l.minimumValue, l.maximumValue = lo, hi
    l.isMinimumValueEnabled = l.isMaximumValueEnabled = True
    if rest is not None:
        l.restValue = rest
        l.isRestValueEnabled = True


def add(name, one, two, geo, kind):
    kill(name)
    i = root.asBuiltJoints.createInput(OCC[one], OCC[two], geo)
    (i.setAsRevoluteJointMotion if kind == "rev" else i.setAsSliderJointMotion)(JD.ZAxisJointDirection)
    j = root.asBuiltJoints.add(i)
    j.name = name
    print(name, "origin mm", [round(v * 10, 3) for v in j.geometry.origin.asArray()], "axis", [round(v, 3) for v in j.geometry.primaryAxisVector.asArray()])
    return j


for n in ("KT30_Lid", "Lid_Catch_Loop", "Hinge_Lid_Leaves", "Button_Cap", "Button_Plunger", "Endstop_Lever", "False_Floor_Platform"):
    if OCC[n].isGroundToParent:
        OCC[n].isGroundToParent = False
        print("un-grounded", n)
for n in ("Lid_Hinge_Revolute", "Button_Cap_Slider", "Endstop_Lever_Revolute"):
    kill(n)
rigid("KT30_Hinges", ("KT30_Base", "COTS_Brass_Hinges", "Hinge_Base_Leaves"))
rigid("Lid_Moving_Assembly", ("KT30_Lid", "Lid_Catch_Loop", "Hinge_Lid_Leaves"))
rigid("Button_Moving_Assembly", ("Button_Cap", "Button_Plunger"))

W = val("box_w")
# lid: outermost knuckle circle; the right-hand / left-hand end gives the axis sense
leaf = OCC["Hinge_Lid_Leaves"].bRepBodies.itemByName("Lid_Leaf_1")
x0 = val("hinge_edge_offset")
circ = [e for e in leaf.edges if e.geometry.curveType in (adsk.core.Curve3DTypes.Circle3DCurveType, adsk.core.Curve3DTypes.Arc3DCurveType)
        and abs(e.geometry.radius - .2) < 1e-5 and abs(e.geometry.center.x - x0) < 1e-4]
print("hinge circles", len(circ))
endf = [f for f in circ[0].faces if f.geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType][0]   # normal -X: positive = opening
j = add("Lid_Hinge_Revolute", "KT30_Lid", "KT30_Base", JG.createByPlanarFace(endf, circ[0], KP.CenterKeyPoint), "rev")
if j.geometry.primaryAxisVector.x > -.99:
    raise RuntimeError("lid axis sense")
lims(j.jointMotion.rotationLimits, 0, math.pi, 0)

cap = OCC["Button_Cap"].bRepBodies.item(0)
rear = max((f for f in cap.faces if f.geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType and abs(f.geometry.normal.y) > .99),
           key=lambda f: f.pointOnFace.y)
j = add("Button_Cap_Slider", "Button_Cap", "COTS_Multi_Button", JG.createByPlanarFace(rear, None, KP.CenterKeyPoint), "sl")
lims(j.jointMotion.slideLimits, 0, val("btn_travel"), 0)

lev = OCC["Endstop_Lever"].bRepBodies.item(0)
side = min((f for f in lev.faces if f.geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType and abs(f.geometry.normal.y) > .99),
           key=lambda f: f.pointOnFace.y)
hx, hz = val("box_w/2 - 13.5 mm"), val("endstop_pcb_z + 15.5 mm")
at = lambda v: abs(v.geometry.x - hx) < 1e-4 and abs(v.geometry.z - hz) < 1e-4
e = [e for e in side.edges if at(e.startVertex) or at(e.endVertex)][0]
j = add("Endstop_Lever_Revolute", "Endstop_Lever", "COTS_Makerbot_Endstop",
        JG.createByPlanarFace(side, e, KP.StartKeyPoint if at(e.startVertex) else KP.EndKeyPoint), "rev")
lims(j.jointMotion.rotationLimits, 0, math.radians(19),
     math.asin((val("endstop_free_tip") * 10 + 0.5) / 13.6668) - math.radians(5.669))   # rest = measured free tip height
print("unhealthy", [(t.name, t.errorOrWarningMessage) for t in des.timeline if t.healthState not in (0, 5)])
