# KT28 -> KT29, stage A: user parameters + in-place edits of existing features
import math


def norm(s): return s.replace(" ", "")


def feature_params(c, name):
    """every dimension driving the sketch / plane / extrude called `name`"""
    out = []
    sk = c.sketches.itemByName(name + "_sk")
    out += [d.parameter for d in sk.sketchDimensions]
    pl = c.constructionPlanes.itemByName(name + "_pl")
    out.append(pl.definition.offset)
    f = c.features.extrudeFeatures.itemByName(name)
    if f:
        out.append(f.extentOne.distance)
    return out


def swap(c, name, pairs, expect=None):
    n = 0
    for p in feature_params(c, name):
        e = e0 = norm(p.expression)
        for a, b in pairs:
            e = e.replace(norm(a), norm(b) if norm(b)[0] != "@" else b[1:])
        if e != e0:
            p.expression = e
            n += 1
    print(f"  {c.name}/{name}: {n} expressions")
    if n == 0 or (expect and n != expect):
        raise RuntimeError(f"unexpected edit count for {name}")


def joint(n):
    for i in range(des.timeline.count):
        t = des.timeline.item(i)
        if t.name == n:
            return t.entity


# neutral pose while the skeleton is resized (snapshot is re-taken at the end)
if joint("Pose_Locked"):
    joint("Pose_Locked").deleteMe()
joint("Servo_Horn_Revolute").jointMotion.rotationValue = 0.0

UP = des.userParameters
for n, e, cm in (("box_w", "180 mm", "KT29 outer width X"), ("box_d", "180 mm", "KT29 outer depth Y"),
                 ("box_h", "80 mm", "KT29 total outer height Z"), ("elec_bay_h", "32 mm", None), ("deck_t", "3.2 mm", None)):
    p = UP.itemByName(n)
    p.expression = e
    if cm:
        p.comment = cm
for n, e, cm in (("cable_hole_d", "10 mm", "Concealed right-wall wire pass-through (8 wires)"),
                 ("bb_shift_y", "20 mm", "Breadboard + ESP32 moved rearward to free the endstop bay"),
                 ("pod_ext", "4 mm", "Pod front extension housing the push button"),
                 ("btn_x", "box_w + 13.5 mm", "Push button centre X"), ("btn_z", "7.6 mm", "Push button centre Z"),
                 ("catch_tip_z", "9.8 mm", "Bottom of the Lid_Catch_Loop tongue (presses the endstop)")):
    if not UP.itemByName(n):
        UP.add(n, VI.createByString(e), "mm", cm)

for a in ("Base", "Lid"):
    c = des.allComponents.itemByName("KT28_" + a)
    if c:
        body(c, "KT28_" + a).name = "KT29_" + a
        c.name = "KT29_" + a

for a in ("Base", "Lid"):
    swap(find("KT29_" + a), "Hinge_Mark_2", [("(110.0000 mm)", "(box_w - 50 mm)"), ("(130.0000 mm)", "(box_w - 30 mm)")])
swap(find("KT29_Base"), "R307_Cable_Hole", [("(8.0000 mm)", "cable_hole_d")], 1)

P = find("R307_Side_Pod")
for d in P.sketches.itemByName("Cable_Entry_sk").sketchDimensions:      # only the diameter, not the X offset
    if norm(d.parameter.expression) == "(8.0000mm)":
        d.parameter.expression = "cable_hole_d"
        print("  Cable_Entry dia -> cable_hole_d")
for d in P.sketches.itemByName("Pod_Shell_sk").sketchDimensions:        # extend front along the same 25 deg slope
    e = norm(d.parameter.expression)
    if e == "pod_y0":
        d.parameter.expression = "pod_y0 - pod_ext"
    elif e == "pod_z0":
        d.parameter.expression = "pod_z0 - pod_ext * tan(r307_tilt_deg)"
swap(P, "Cable_Channel", [("(45.0000 mm)", "(41.0000 mm)"), ("(-38.0000 mm)", "(-39.0000 mm)")], 6)

swap(find("Lid_Catch_Loop"), "Tongue", [("(mdf_bottom_t + (11.0000 mm))", "catch_tip_z")], 2)

D = find("False_Floor_Platform")
swap(D, "Center_Pillar", [("(mdf_wall_t + (60.0000 mm))", "(box_w/2 - 6 mm)"), ("(mdf_wall_t + (67.0000 mm))", "(box_w/2 + 6 mm)"),
                          ("(box_d - mdf_wall_t - (46.0000 mm))", "(box_d/2 - 4 mm)"), ("(box_d - mdf_wall_t - (34.0000 mm))", "(box_d/2 + 8 mm)")], 4)
swap(D, "Rib_Rear_Left", [("(120.5000 mm)", "(141.5000 mm)"), ("(122.9000 mm)", "(143.9000 mm)")], 2)

for cn in ("COTS_Breadboard_400pt", "COTS_ESP32_DevKit_V1"):
    c = find(cn)
    if not c.features.moveFeatures.itemByName("KT29_Shift"):
        col = adsk.core.ObjectCollection.create()
        for b in c.bRepBodies:
            col.add(b)
        i = c.features.moveFeatures.createInput2(col)
        i.defineAsTranslateXYZ(VI.createByString("0 mm"), VI.createByString("bb_shift_y"), VI.createByString("0 mm"), True)
        c.features.moveFeatures.add(i).name = "KT29_Shift"
des.computeAll()
report()
