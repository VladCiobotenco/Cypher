# User parameters + KT28 MDF base and lid
PARAMS = [
    ("box_w", "160 mm", "KT28 outer width X"), ("box_d", "160 mm", "KT28 outer depth Y"),
    ("box_h", "70 mm", "KT28 total outer height Z"),
    ("mdf_wall_t", "6 mm", "MDF side wall (measure physical box)"),
    ("mdf_bottom_t", "4 mm", "MDF bottom (measure physical box)"), ("mdf_top_t", "4 mm", "MDF lid top panel"),
    ("lid_h", "15 mm", "Lid skirt height"), ("elec_bay_h", "30 mm", "Lower electronics bay height"),
    ("deck_t", "2.8 mm", "False floor thickness"),
    ("r307_tilt_deg", "25 deg", "R307 face tilt up/toward user"),
    ("bolt_clear", "0.4 mm", "Per-side clearance of sliding deadbolt"),
    ("inner_w", "box_w - 2 * mdf_wall_t", "Usable interior X"),
    ("inner_d", "box_d - 2 * mdf_wall_t", "Usable interior Y"),
    ("deck_gap", "0.5 mm", "Deck per-side drop-in clearance"),
    ("pod_y0", "12 mm", "Pod front face Y"), ("pod_z0", "22 mm", "Pod front top edge Z"),
    ("horn_r", "11.5 mm", "Servo horn drive radius"),
    ("servo_horn_deg", "-35 deg", "-35 = LOCKED, +35 = UNLOCKED"),
    ("bolt_w", "6 mm", "Square deadbolt section"),
]
for n, e, cm in PARAMS:
    if not des.userParameters.itemByName(n):
        des.userParameters.add(n, VI.createByString(e), "deg" if "deg" in n else "mm", cm)

BH = "(box_h - lid_h)"
c = comp("KT28_Base")
B = "KT28_Base"
box(c, B, 0, "box_w", 0, "box_d", 0, BH)
box(c, "Base_Cavity", "mdf_wall_t", "(box_w - mdf_wall_t)", "mdf_wall_t", "(box_d - mdf_wall_t)", "mdf_bottom_t", BH, CUT, B)
box(c, "OLED_Cutout", X(24), X(50), 0, "mdf_wall_t", Z(12.5), Z(27.5), CUT, B)
hy, hz = R(52.3, -32)
cyl(c, "R307_Cable_Hole", "X", "(box_w - mdf_wall_t)", "box_w", hy, hz, 8, CUT, B)
for i, y in ((1, 20), (2, 72)):          # flange screws, Y offset from pod front
    xs, ys = XO(147), f"(pod_y0 + {y} mm)"
    cyl(c, f"Flange_Hole_{i}", "Z", 0, "mdf_bottom_t", xs, ys, 3.4, CUT, B)
    # 90 deg countersink dia 6.7 on the INSIDE floor
    rev(c, f"Flange_Csk_{i}", "Y", ys, [(xs, "mdf_bottom_t"), (xs, "(mdf_bottom_t - 3.35 mm)"),
        (f"({xs} + 3.35 mm)", "mdf_bottom_t")], CUT, B)
# fail-safe pinhole: left wall, coaxial with the deadbolt
cyl(c, "FailSafe_Pinhole", "X", 0, "mdf_wall_t", Y(22.5), Z(23.5), 2, CUT, B)
for i, x in ((1, 30), (2, 110)):
    box(c, f"Hinge_Mark_{i}", x, x + 20, "(box_d - 0.5 mm)", "box_d", f"({BH} - 12 mm)", BH, CUT, B)

c = comp("KT28_Lid")
L_ = "KT28_Lid"
box(c, L_, 0, "box_w", 0, "box_d", BH, "box_h")
box(c, "Lid_Cavity", "mdf_wall_t", "(box_w - mdf_wall_t)", "mdf_wall_t", "(box_d - mdf_wall_t)", BH, "(box_h - mdf_top_t)", CUT, L_)
for i, x in ((1, 30), (2, 110)):
    box(c, f"Hinge_Mark_{i}", x, x + 20, "(box_d - 0.5 mm)", "box_d", BH, f"({BH} + 12 mm)", CUT, L_)
report()
