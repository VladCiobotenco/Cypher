# Endstop v2: real BTT/MakerBot v1.2 board, upright behind the collar, pressed straight down by a
# striker rib on Lid_Catch_Loop. Supersedes the endstop / cradle / relief / cam parts of s6.
# Board frame: u = along the PCB from the connector end, v = down from the PCB top edge,
#              d = out of the component face (towards the front wall, -Y).
def C(x): return f"(box_w/2 + ({x - 90:.4f} mm))"
def BU(u): return C(56 + u)
def BD(d): return Y(37 - d)
def BV(v): return f"(endstop_pcb_z + ({16 - v:.4f} mm))"
def norm(s): return s.replace(" ", "")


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


def empty(c):
    """remove every feature/sketch/plane, keep the component (and its rigid-group membership)"""
    for grp in (c.features, c.sketches, c.constructionPlanes):
        while grp.count:
            if not grp.item(grp.count - 1).deleteMe():
                raise RuntimeError(f"cannot empty {c.name}")
    if c.bRepBodies.count:
        raise RuntimeError("bodies left in " + c.name)


STAGE = globals().get("STAGE", "all")      # run piecewise: pose, undo, empty_cots, empty_cradle, cots, cots2, cots3, cradle, cradle2, loop, look


def stage(n): return STAGE in ("all", n)


c = find("COTS_Makerbot_Endstop"); k_ = find("Endstop_Cradle"); q = find("Lid_Catch_Loop")
# ---- neutral pose
if stage("pose"):
    if item("Pose_Locked"):
        item("Pose_Locked").deleteMe()
    item("Servo_Horn_Revolute").jointMotion.rotationValue = 0.0

    # ---- parameters
    UP = des.userParameters
    for n, e, un, cm in (
            ("endstop_pcb_z", "8.2 mm", "mm", "Endstop PCB bottom edge Z (slots allow +/-1 mm)"),
            ("endstop_free_tip", "5.2 mm", "mm", "Free lever tip height above the PCB top edge (measure real board)"),
            ("endstop_deflect", "3 mm", "mm", "Lever tip deflection with the lid closed"),
            ("striker_z", "endstop_pcb_z + 16 mm + endstop_free_tip - endstop_deflect", "mm", "Striker foot underside, lid closed"),
            ("endstop_lever_deg", "asin((endstop_free_tip + 0.5 mm - endstop_deflect) / 13.6668 mm) - 5.669 deg", "deg",
             "Lever angle as modelled (lid closed); free = 19 deg, bottomed = 0")):
        if not UP.itemByName(n):
            UP.add(n, VI.createByString(e), un, cm)
    UP.itemByName("catch_tip_z").comment = "Bottom of the Lid_Catch_Loop tongue (deadbolt loop only; striker_z presses the endstop)"

# ---- undo the old endstop provisions
if stage("undo"):
    drop(find("Guide_Collar"), "Endstop_Lever_Relief")
    drop(q, "Endstop_Cam_Chamfer")
if stage("empty_cots"):
    empty(c)
if stage("empty_cradle"):
    empty(k_)

# ---------------------------------------------------------------- COTS board
if stage("cots"):
    box(c, "PCB", BU(0), BU(40), BD(0), BD(-1.6), BV(16), BV(0))
    for k, u in ((1, 17), (2, 36)):
        cyl(c, f"M3_Hole_{k}", "Y", BD(0), BD(-1.6), BU(u), BV(3), 3.2, CUT, "PCB")
    box(c, "Switch_Body", BU(20.1), BU(32.9), BD(5.8), BD(0), BV(4.6), BV(0.5))
    box(c, "Switch_Base", BU(20.1), BU(32.9), BD(5.8), BD(0), BV(7), BV(4.6))
    for k, u in ((1, 23.25), (2, 29.75)):
        cyl(c, f"Switch_Peg_Hole_{k}", "Y", BD(5.8), BD(0), BU(u), BV(5.6), 2, CUT, "Switch_Base")
    box(c, "Plunger", BU(24.4), BU(25.6), BD(3.9), BD(1.9), BV(0.5),
        f"({BV(0.5)} + 3.9 mm*sin(endstop_lever_deg) - 0.03 mm)")
    for k, u in ((1, 21.4), (2, 26.5), (3, 31.6)):
        T = f"Terminal_{k}"
        box(c, T, BU(u - 0.4), BU(u + 0.4), BD(3.2), BD(2.6), BV(9.9), BV(7))
        box(c, f"{T}_Slot", BU(u - 0.4), BU(u + 0.4), BD(0), BD(-1.6), BV(9.9), BV(9.3), CUT, "PCB")
        box(c, f"{T}_Tail", BU(u - 0.4), BU(u + 0.4), BD(2.6), BD(-3.1), BV(9.9), BV(9.3), JOIN, T)

    # spring lever: hinge at the connector-side end of the switch, formed crest beyond the far end
    top = [(0, .25), (11.6, .25), (12.2, .55), (12.8, .98), (13.2, 1.24), (13.6, 1.35), (14.0, 1.27), (14.6, .95), (15.3, .45)]
    low = [(15.1, .3), (14.45, .74), (13.93, 1.03), (13.6, 1.1), (13.3, 1.01), (12.95, .78), (12.35, .35), (11.7, 0), (0, 0)]


    def LV(r, w):
        return (f"({BU(20.5)} + {E(r)}*cos(endstop_lever_deg) - {E(w)}*sin(endstop_lever_deg))",
                f"({BV(0.5)} + {E(r)}*sin(endstop_lever_deg) + {E(w)}*cos(endstop_lever_deg))")


    poly(c, "Lever", "Y", BD(4.7), BD(1.1), [LV(*p) for p in top + low])

if stage("cots2"):
    # horizontal 4-pin JST-XH, mouth facing -X (off the end of the board)
    J = "JST_XH_4pin"
    box(c, J, BU(-0.5), BU(10), BD(6), BD(0), BV(14.3), BV(1.9))
    box(c, "JST_Mouth", BU(-0.5), BU(7.5), BD(5.1), BD(0.9), BV(13.4), BV(2.8), CUT, J)
    box(c, "JST_Key_Window", BU(-0.5), BU(4.5), BD(6), BD(5.1), BV(11.6), BV(4.6), CUT, J)
    for k in range(4):
        v = 4.35 + 2.5 * k
        N = f"JST_Pin_{k+1}"
        box(c, f"{N}_Slot", BU(11.56), BU(12.2), BD(0), BD(-1.6), BV(v + .32), BV(v - .32), CUT, "PCB")
        box(c, N, BU(1.5), BU(7.5), BD(3.2), BD(2.56), BV(v + .32), BV(v - .32))
        box(c, f"{N}_Leg", BU(10), BU(12.2), BD(3.2), BD(2.56), BV(v + .32), BV(v - .32))
        box(c, f"{N}_Tail", BU(11.56), BU(12.2), BD(2.56), BD(-3.1), BV(v + .32), BV(v - .32), JOIN, f"{N}_Leg")
    box(c, "LED", BU(35.8), BU(37.8), BD(0.9), BD(0), BV(12.2), BV(11))

if stage("cots3"):
    # M3x10 screws + nuts (grip 1.6 PCB + 2.5 column + 2.5 plate)
    for k, u in ((1, 17), (2, 36)):
        S = f"M3x10_Screw_{k}"
        cyl(c, S, "Y", BD(3), BD(0), BU(u), BV(3), 5.5)
        cyl(c, f"M3x10_Shank_{k}", "Y", BD(0), BD(-10), BU(u), BV(3), 3, JOIN, S)
        N = f"M3_Nut_{k}"
        # hex nut envelope: 5.5 across flats, 6.35 across corners
        box(c, N, BU(u - 2.75), BU(u + 2.75), BD(-6.6), BD(-9), BV(3 + 3.175), BV(3 - 3.175))
        cyl(c, f"M3_Nut_Bore_{k}", "Y", BD(-6.6), BD(-9), BU(u), BV(3), 3, CUT, N)

# ---------------------------------------------------------------- printed cradle
if stage("cradle"):
    c = k_; K = "Endstop_Cradle"
    box(c, K, C(66), C(97.5), Y(30), Y(58), Z(4), Z(7))                                   # base, toe butts the collar
    box(c, "Back_Plate", C(66), C(97.5), Y(41.1), Y(45.1), Z(7), Z(27.5), JOIN, K)
    for k, a, b_ in ((1, 14, 20), (2, 33, 40.5)):                                         # full-height PCB rests
        box(c, f"PCB_Column_{k}", BU(a), BU(b_), Y(38.6), Y(41.1), Z(7), Z(27.5), JOIN, K)
if stage("cradle2"):
    c = k_; K = "Endstop_Cradle"
    for k, a, b_ in ((1, 66, 68.5), (2, 81, 84), (3, 95.2, 97.5)):
        poly(c, f"Gusset_{k}", "X", C(a), C(b_), [(Y(45.1), Z(7)), (Y(57), Z(7)), (Y(45.1), Z(24))], JOIN, K)
    for k, u, w in ((1, 17, 1.7), (2, 36, 2.0)):                                          # +/-1 mm height slots, captive nuts
        box(c, f"Height_Slot_{k}", BU(u - w), BU(u + w), Y(38.6), Y(45.1), BV(5.7), BV(0.3), CUT, K)
        box(c, f"Nut_Channel_{k}", BU(u - 3.05), BU(u + 3.05), Y(43.6), Y(45.1), BV(7.3), BV(-1.3), CUT, K)
    for k, x in ((1, 75), (2, 90)):
        box(c, f"Floor_Slot_{k}", C(x - 1.7), C(x + 1.7), Y(49), Y(55), Z(4), Z(7), CUT, K)

# ---------------------------------------------------------------- striker rib on the catch loop
if stage("loop"):
    Q = "Lid_Catch_Loop"
    box(q, "Striker_Rib", C(87), C(93), Y(29.5), Y(36.6), "striker_z", ZL(62), JOIN, Q)
    sz = val("striker_z") * 10
    fillet(q, body(q, Q), lambda p: near(p[0][1], 29.5) and near(p[1][1], 29.5) and near(p[0][2], sz) and near(p[1][2], sz), 2, "Striker_Root_Fillet")
    chamfer(q, body(q, Q), lambda p: near(p[0][1], 36.6) and near(p[1][1], 36.6) and near(p[0][2], sz) and near(p[1][2], sz), 0.6, "Striker_Rear_Chamfer")

    # ---------------------------------------------------------------- deck notch lets the rib through
    n = 0
    for d in find("False_Floor_Platform").sketches.itemByName("Deadbolt_Notch_sk").sketchDimensions:
        if norm(d.parameter.expression) == "(mdf_wall_t+(26.5000mm))":
            d.parameter.expression = "(mdf_wall_t + (33.0000 mm))"
            n += 1
    if n != 1:
        raise RuntimeError(f"deck notch edits {n}")

# ---------------------------------------------------------------- appearances
if stage("look"):
    ap = des.appearances
    c = find("COTS_Makerbot_Endstop")
    for b in c.bRepBodies:
        s = b.name
        b.appearance = ap.itemByName("Cy_Endstop_PCB" if s == "PCB" else "Cy_JST_White" if s in ("JST_XH_4pin", "Switch_Base", "LED")
                                     else "Cy_Black" if s in ("Switch_Body", "Plunger") else "Steel - Satin")
    find("Endstop_Cradle").bRepBodies.item(0).appearance = ap.itemByName("Cy_Cradle")
    des.computeAll()
    print("striker_z", val("striker_z") * 10, "lever deg", des.userParameters.itemByName("endstop_lever_deg").value * 57.29578)
    report()
