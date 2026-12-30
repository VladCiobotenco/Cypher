# KT29 -> KT30 (physically measured box), stage A: neutral pose, parameters, renames
import math


def item(n):
    for i in range(des.timeline.count - 1, -1, -1):
        if des.timeline.item(i).name == n:
            return des.timeline.item(i).entity


if item("Pose_Locked"):
    item("Pose_Locked").deleteMe()
item("Servo_Horn_Revolute").jointMotion.rotationValue = 0.0

UP = des.userParameters
for n, e, cm in (
        ("box_w", "200 mm", "KT30 outer width X (measured)"), ("box_d", "200 mm", "KT30 outer depth Y (measured)"),
        ("box_h", "80 mm", "KT30 total outer height Z (measured)"),
        ("mdf_wall_t", "7.5 mm", "KT30 effective side wall = (200 - 185)/2"),
        ("mdf_bottom_t", "5 mm", "KT30 bottom panel (measured)"), ("mdf_top_t", "5 mm", "KT30 lid top panel (measured)"),
        ("lid_h", "23 mm", "KT30 lid height: 3 chamfer + 10 flat + 10 stepped"),
        ("elec_bay_h", "32 mm", None), ("deck_t", "3.2 mm", None),
        ("catch_tip_z", "mdf_bottom_t + 5.8 mm", None), ("endstop_pcb_z", "mdf_bottom_t + 4.2 mm", None),
        ("endstop_free_tip", "5 mm", "Free lever tip height above the PCB top edge (measured on the real board)"),
        ("endstop_deflect", "2.8 mm", None)):
    p = UP.itemByName(n)
    p.expression = e
    if cm:
        p.comment = cm
for n, e, cm in (("base_h", "box_h - lid_h", "KT30 base height (4 chamfer + 50 flat + 3 chamfer)"),
                 ("base_bot_chamfer", "4 mm", "KT30 exterior bottom bevel"),
                 ("rim_chamfer", "3 mm", "KT30 bevel at the base/lid parting line"),
                 ("lid_step_h", "10 mm", "Height of the 3-step moulding on the lid top edge"),
                 ("hinge_edge_offset", "20 mm", "Rear brass hinges from the left/right outer edges"),
                 ("pod_relief", "base_bot_chamfer + 0.5 mm", "Pod inner-corner relief, contact faces start this far from the corner")):
    if not UP.itemByName(n):
        UP.add(n, VI.createByString(e), "mm", cm)
for a in ("Base", "Lid"):
    c = des.allComponents.itemByName("KT29_" + a)
    if c:
        body(c, "KT29_" + a).name = "KT30_" + a
        c.name = "KT30_" + a
g = root.rigidGroups.itemByName("KT29_Additions")
if g:
    g.name = "KT30_Additions"
if des.appearances.itemByName("Cy_KT29"):
    des.appearances.itemByName("Cy_KT29").name = "Cy_KT30"
des.computeAll()
report()
