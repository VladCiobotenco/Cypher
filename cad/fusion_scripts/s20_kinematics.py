# live-joint kinematic verification; PART selects a chunk. Needs cyp_lib, s4_check, s19_drive
CLOSED = math.degrees(des.userParameters.itemByName("endstop_lever_deg").value)
MOV = {"lid": ("KT30_Lid", "Lid_Catch_Loop", "Hinge_Lid_Leaves"), "btn": ("Button_Cap", "Button_Plunger"),
       "lever": ("Endstop_Lever",), "bolt": ("Deadbolt_Pin", "Servo_Horn")}


def cross(L, group):
    """hits between one moving group and everything else"""
    A = [x for x in L if x[0] in MOV[group]]
    B_ = [x for x in L if x[0] not in MOV[group]]
    return [(f"{a[0]}/{a[1]}", f"{b[0]}/{b[1]}", round(v, 3)) for a in A for b in B_ for v in (vol(a[2], b[2]),) if not v <= 0.01]


def shifted(L, a, dx):
    """lid group temp copies turned a deg about the hinge from the CLOSED pose and moved dx mm sideways"""
    out = []
    for x in L:
        if x[0] in MOV["lid"]:
            t = tb.copy(x[2]); tb.transform(t, lid_matrix(a))
            m = adsk.core.Matrix3D.create(); m.translation = V3.create(dx / 10, 0, 0)
            tb.transform(t, m)
            out.append((x[0], x[1], t))
    return out


T0 = time.time()
if PART == "static":
    drive(lid=0, horn=-35, btn=0, lever=CLOSED); print(state())
    static("closed+locked", bodies())
if PART == "lid":
    drive(horn=35)
    for a in ANG:
        drive(lid=a, lever=CLOSED if a == 0 else FREE)
        L = bodies()
        lo = min(x[3].minPoint.z for x in L if x[0] in MOV["lid"]) * 10
        print("lid", a, state()["Lid_Hinge_Revolute"], "hits", cross(L, "lid"), "lowest lid z", round(lo, 2))
if PART == "locked":
    drive(lid=0, horn=-35, lever=CLOSED)
    for a in (0, .1, .2, .25, .3, .4, .5, 1, 2, 5):
        drive(lid=a, lever=CLOSED if a == 0 else FREE)
        print("LOCKED lift", a, [h for h in cross(bodies(), "lid") if "Lever" not in h[1]])
if PART == "bolt":
    drive(lid=0, lever=CLOSED)
    for h in range(-35, 36, 10):
        drive(horn=h)
        L = bodies(); s = [x for x in L if x[0] == "Deadbolt_Pin"][0][3]
        print("horn", h, "slide", state()["Deadbolt_Slider"], "bolt tip X", round(s.minPoint.x * 10, 2), "hits", cross(L, "bolt"))
if PART == "small":
    drive(lid=90, horn=-35, btn=0)
    for b in (0, .1, .2, .3, .4, .5):
        drive(btn=b); print("button", b, cross(bodies(), "btn"))
    for t in (0, 2, CLOSED, 10, 15, FREE, 19):
        drive(lever=t); print("lever", round(t, 2), cross(bodies(), "lever"))
if PART == "play":
    drive(lid=0, horn=35, btn=0, lever=CLOSED)
    L = bodies(); rest = [x for x in L if x[0] not in MOV["lid"] and x[1] not in ("Lever", "Base_Leaf_1", "Base_Leaf_2")]
    for dx in (-.75, -.7, -.5, .5, .7, .75, .8, 1.5):
        hits = [(a[1], b[1], round(v, 3)) for a in shifted(L, 0, dx) if a[1] == "Lid_Catch_Loop" for b in rest for v in (vol(a[2], b[2]),) if not v <= .01]
        print("closed, lid shifted X", dx, hits)
    G_ = [x for x in rest if x[1] in ("Guide_Collar", "False_Floor_Platform", "Deadbolt_Pin")]
    for dx in (-1.5, -1, .5, 1, 1.5):          # closing from open: first touch and where it happens
        for k in range(150, -1, -2):
            a = k / 10
            q = [x for x in shifted(L, a, dx) if x[1] == "Lid_Catch_Loop"][0][2]
            hit = [(g[1], vol(q, g[2])) for g in G_]
            hit = [h for h in hit if h[1] > 1e-3]
            if hit:
                t = tb.copy(q); g = [x for x in G_ if x[1] == hit[0][0]][0]
                tb.booleanOperation(t, g[2], BT.IntersectionBooleanType); bb = t.boundingBox
                print(f"play {dx}: first touch at {a} deg on {hit[0][0]} X {bb.minPoint.x*10:.2f}..{bb.maxPoint.x*10:.2f} Z {bb.minPoint.z*10:.2f}..{bb.maxPoint.z*10:.2f}")
                break
        else:
            print(f"play {dx}: no contact down to 0 deg")
if PART == "fine":      # dense temp-body sweep between the driven angles
    drive(lid=0, horn=35, btn=0, lever=CLOSED)
    L = bodies(); rest = [x for x in L if x[0] not in MOV["lid"] and x[1] != "Lever"]
    for a in ANG:
        for t in shifted(L, a, 0):
            for b in rest:
                v = vol(t[2], b[2])
                if not v <= .01: print("   HIT", a, t[1], b[1], round(v, 3))
    print("fine sweep", len(ANG), "angles", ANG[0], ANG[-1])
    if ANG[0] < 1:
        for a in (0, .5, 1, 1.5, 2, 3, 5): print("lever at lid", a, [round(v, 2) for v in lever_state(L, a)])
print(PART, round(time.time() - T0, 1), "s")
