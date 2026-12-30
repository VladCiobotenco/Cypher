# KT30 joints, stage A: 0.75 mm/side catch slot + funnel, tapered tongue, and the splits that let parts move.
# Moving parts are modelled at joint value 0, so every joint reads directly in its physical unit.
import math


def item(n):
    for i in range(des.timeline.count - 1, -1, -1):
        if des.timeline.item(i).name == n:
            return des.timeline.item(i).entity


def drop(c, name):
    for col in (c.features, c.sketches, c.constructionPlanes):
        for n in (name, name + "_sk", name + "_pl"):
            x = col.itemByName(n)
            if x and not x.deleteMe():
                raise RuntimeError("cannot delete " + n)


def norm(s): return s.replace(" ", "")


STAGE = globals().get("STAGE", "all")
def stage(n): return STAGE in ("all", n)


# ---------------------------------------------------------------- neutral pose + parameters + slot width
if stage("slot"):
    if item("Pose_Locked"):
        item("Pose_Locked").deleteMe()
    item("Servo_Horn_Revolute").jointMotion.rotationValue = 0.0
    UP = des.userParameters
    for n, e, cm in (("catch_clear", "0.75 mm", "Per-side X clearance of the 6 mm catch tongue in the collar slot (hinge play)"),
                     ("funnel_lead", "3 mm", "45 deg funnel chamfer on the top inner cheek edges"),
                     ("funnel_front", "2 mm", "45 deg funnel chamfer on the front plate top edge"),
                     ("funnel_rear", "1.5 mm", "45 deg lead-in on the rear vertical slot edges"),
                     ("tongue_lead_x", "1.75 mm", "Tongue tip taper, per side"),
                     ("tongue_lead_z", "3.5 mm", "Tongue tip taper, height")):
        if not UP.itemByName(n):
            UP.add(n, VI.createByString(e), "mm", cm)
    owner = find("Servo_Deadbolt_Assembly")       # the collar sketches predate its component split
    for sk, old, new in (("Cheek_Left_sk", "(box_w/2+(-3.5000mm))", "box_w/2 - 3 mm - catch_clear"),
                         ("Cheek_Right_sk", "(box_w/2+(3.5000mm))", "box_w/2 + 3 mm + catch_clear")):
        n = 0
        for d in owner.sketches.itemByName(sk).sketchDimensions:
            if norm(d.parameter.expression) == old:
                d.parameter.expression = new
                n += 1
        if n != 1:
            raise RuntimeError(f"{sk}: {n} edits, " + str([d.parameter.expression for d in owner.sketches.itemByName(sk).sketchDimensions]))
    des.computeAll()

# ---------------------------------------------------------------- funnel on the collar, taper on the tongue
if stage("funnel"):
    c = find("Guide_Collar"); G = body(c, "Guide_Collar")
    xl, xr = val("box_w/2 - 3 mm - catch_clear") * 10, val("box_w/2 + 3 mm + catch_clear") * 10
    zt = max(v.geometry.z for v in G.vertices) * 10
    yf = val(Y(9)) * 10
    top = lambda p: near(p[0][2], zt) and near(p[1][2], zt)
    cheeks = edges_where(G, lambda e: straight(e) and top(ends(e)) and any(near(ends(e)[0][0], x) and near(ends(e)[1][0], x) for x in (xl, xr)))
    front = edges_where(G, lambda e: straight(e) and top(ends(e)) and near(ends(e)[0][1], yf) and near(ends(e)[1][1], yf)
                        and xl - .1 < min(ends(e)[0][0], ends(e)[1][0]) and max(ends(e)[0][0], ends(e)[1][0]) < xr + .1)
    print("funnel edges", cheeks.count, front.count)
    if (cheeks.count, front.count) != (2, 1):
        raise RuntimeError("funnel edge selection")
    i = c.features.chamferFeatures.createInput2()
    i.chamferEdgeSets.addEqualDistanceChamferEdgeSet(cheeks, VI.createByString("funnel_lead"), False)
    i.chamferEdgeSets.addEqualDistanceChamferEdgeSet(front, VI.createByString("funnel_front"), False)
    c.features.chamferFeatures.add(i).name = "Funnel_45"
    G = body(c, "Guide_Collar")
    yr = val(Y(30)) * 10
    print("rear edges", chamfer(c, G, lambda p: near(p[0][1], yr) and near(p[1][1], yr) and any(
        min(abs(p[0][0] - x), abs(p[1][0] - x)) < .02 and max(abs(p[0][0] - x), abs(p[1][0] - x)) < 3.1 for x in (xl, xr))
        and not near(p[0][2], p[1][2]), "funnel_rear", "Rear_Entry_Lead_In"))

    q = find("Lid_Catch_Loop"); Q = "Lid_Catch_Loop"
    for nm, s in (("Left", "-"), ("Right", "+")):
        t = "-" if s == "+" else "+"
        xo = f"(box_w/2 {s} 3 mm)"
        poly(q, "Tip_Taper_" + nm, "Y", Y(15.5), Y(29.5),
             [(xo, "catch_tip_z"), (f"({xo} {t} tongue_lead_x)", "catch_tip_z"), (xo, "(catch_tip_z + tongue_lead_z)")], CUT, Q)

# ---------------------------------------------------------------- hinges: base leaves / lid leaves
if stage("hinges"):
    root.rigidGroups.itemByName("Lid_Closed_To_Base").deleteMe()
    root.rigidGroups.itemByName("KT30_Hinges").deleteMe()
    h = find("COTS_Brass_Hinges")
    for grp in (h.features, h.sketches, h.constructionPlanes):
        while grp.count:
            if not grp.item(grp.count - 1).deleteMe():
                raise RuntimeError("cannot empty hinges")
    T, HL = 0.8, 25.0
    def yh(a): return f"(box_d - ({a:.4f} mm))"
    def zh(a): return f"(base_h + ({a:.4f} mm))"
    for cn, nm, z0, z1, segs in (("Hinge_Base_Leaves", "Base_Leaf", -T, 0, ((8.1, 16.9),)),
                                 ("Hinge_Lid_Leaves", "Lid_Leaf", 0, T, ((0, 8), (17, HL)))):
        s_ = subcomp(h, cn)
        for k in (1, 2):
            def xh(a): return f"(hinge_edge_offset + ({a:.4f} mm))" if k == 1 else f"(box_w - hinge_edge_offset - ({HL - a:.4f} mm))"
            N = f"{nm}_{k}"
            box(s_, N, xh(0), xh(HL), yh(6.5), yh(2.1), zh(z0), zh(z1))
            for j, (a, b_) in enumerate(segs):
                box(s_, f"{N}_Strap_{j+1}", xh(a), xh(b_), yh(2.1), yh(0), zh(z0), zh(z1), JOIN, N)
                cyl(s_, f"{N}_Knuckle_{j+1}", "X", xh(a), xh(b_), yh(0), zh(0), 4, JOIN, N)
        for b in s_.bRepBodies:
            b.appearance = des.appearances.itemByName("Cy_Brass")
        s_.partNumber = cn

# ---------------------------------------------------------------- button cap + switch plunger
if stage("button"):
    def F(d): return f"(pod_y0 - pod_ext + ({d:.4f} mm))"
    def BX(x): return f"(btn_x + ({x:.4f} mm))"
    def BZ(z): return f"(btn_z + ({z:.4f} mm))"
    UP = des.userParameters
    if not UP.itemByName("btn_travel"):
        UP.add("btn_travel", VI.createByString("0.5 mm"), "mm", "Cap stroke = gap between cap rear face and the switch boss")
    pod = find("R307_Side_Pod"); K = "Button_Cap"
    for n in ("Cap_Socket", "Cap_Rounds", K):
        drop(pod, n)
    c = subcomp(pod, K)
    box(c, K, BX(-5.85), BX(5.85), F(-1), F(3.1), BZ(-5.85), BZ(5.85))
    fillet(c, body(c, K), lambda p: near(p[0][0], p[1][0]) and near(p[0][2], p[1][2]), 1.5, "Cap_Rounds")
    box(c, "Cap_Socket", BX(-1.95), BX(1.95), F(0.6), F(3.1), BZ(-1.95), BZ(1.95), CUT, K)
    body(c, K).appearance = des.appearances.itemByName("Cy_Cap")
    c.partNumber = K
    sw = find("COTS_Multi_Button")
    drop(sw, "Plunger_Stub")
    box(sw, "Plunger_Bore", BX(-1.95), BX(1.95), F(3.6), F(4.2), BZ(-1.95), BZ(1.95), CUT, "Switch_Body")
    p_ = subcomp(sw, "Button_Plunger")
    box(p_, "Plunger_Stub", BX(-1.9), BX(1.9), F(0.6), F(3.6), BZ(-1.9), BZ(1.9))
    p_.bRepBodies.item(0).appearance = des.appearances.itemByName("Cy_COTS_Multi_Button")
    p_.partNumber = "Button_Plunger"

# ---------------------------------------------------------------- endstop lever, modelled bottomed (0 deg)
if stage("lever"):
    def BU(u): return f"(box_w/2 + ({u - 34:.4f} mm))"
    c = find("COTS_Makerbot_Endstop")
    drop(c, "Lever")
    l_ = subcomp(c, "Endstop_Lever")
    top = [(0, .25), (11.6, .25), (12.2, .55), (12.8, .98), (13.2, 1.24), (13.6, 1.35), (14.0, 1.27), (14.6, .95), (15.3, .45)]
    low = [(15.1, .3), (14.45, .74), (13.93, 1.03), (13.6, 1.1), (13.3, 1.01), (12.95, .78), (12.35, .35), (11.7, 0), (0, 0)]
    poly(l_, "Lever", "Y", Y(37 - 4.7), Y(37 - 1.1), [(BU(20.5 + r), f"(endstop_pcb_z + ({15.5 + w:.4f} mm))") for r, w in top + low])
    l_.bRepBodies.item(0).appearance = des.appearances.itemByName("Steel - Satin")
    l_.partNumber = "Endstop_Lever"
bad = [(t.name, t.errorOrWarningMessage) for t in des.timeline if t.healthState not in (0, 5)]
print(STAGE, "timeline", des.timeline.count, "unhealthy", bad)
