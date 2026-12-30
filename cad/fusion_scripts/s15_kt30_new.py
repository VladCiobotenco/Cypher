# KT30 stage B: exterior bevels, lid moulding, brass hinges, pod corner relief, extra deck rib
def drop(c, name):
    for col in (c.features, c.sketches, c.constructionPlanes):
        for n in (name, name + "_sk", name + "_pl"):
            x = col.itemByName(n)
            if x and not x.deleteMe():
                raise RuntimeError("cannot delete " + n)


W, D, BH = val("box_w") * 10, val("box_d") * 10, val("base_h") * 10
base, lid = find("KT30_Base"), find("KT30_Lid")
for c in (base, lid):
    drop(c, "Hinge_Mark_1"); drop(c, "Hinge_Mark_2")


def rim(z):      # the four outer edges at height z
    def f(p):
        return near(p[0][2], z) and near(p[1][2], z) and any(
            near(p[0][k], v) and near(p[1][k], v) for k, v in ((0, 0), (0, W), (1, 0), (1, D)))
    return f


B, L_ = "KT30_Base", "KT30_Lid"
print("bottom bevel edges", chamfer(base, body(base, B), rim(0), "base_bot_chamfer", "Bottom_Bevel_4mm"))
print("rim bevel edges", chamfer(base, body(base, B), rim(BH), "rim_chamfer", "Rim_Bevel_3mm"))
print("lid bevel edges", chamfer(lid, body(lid, L_), rim(BH), "rim_chamfer", "Lid_Lower_Bevel_3mm"))

# 3-step moulding: (inset, height above the moulding start); insets estimated from the photo, height measured
ST = [(0, 0), (2, 3), (3, 3), (5, 7), (6, 7), (8, 10), (0, 10)]
def zs(h): return f"(box_h - lid_step_h + ({h:.4f} mm))"
for nm, ax, far in (("Front", "X", None), ("Rear", "X", "box_d"), ("Left", "Y", None), ("Right", "Y", "box_w")):
    pts = [(f"({far} - ({i:.4f} mm))" if far else E(float(i)), zs(h)) for i, h in ST]
    poly(lid, "Lid_Moulding_" + nm, ax, 0, "box_w" if ax == "X" else "box_d", pts, CUT, L_)

# ---- brass butt hinges: leaves mortised flush into the rim land, barrel in the V between the 3 mm bevels
h = comp("COTS_Brass_Hinges")
T, HL = 0.8, 25.0
def yh(a): return f"(box_d - ({a:.4f} mm))"
def zh(a): return f"(base_h + ({a:.4f} mm))"
for k in (1, 2):
    def xh(a): return f"(hinge_edge_offset + ({a:.4f} mm))" if k == 1 else f"(box_w - hinge_edge_offset - ({HL - a:.4f} mm))"
    for cc, bn, z0, z1 in ((base, B, -T, 0), (lid, L_, 0, T)):
        box(cc, f"Hinge_Mortise_{k}", xh(0), xh(HL), yh(6.5), yh(2), zh(z0), zh(z1), CUT, bn)
    for nm, z0, z1, segs in (("Base_Leaf", -T, 0, ((8.1, 16.9),)), ("Lid_Leaf", 0, T, ((0, 8), (17, HL)))):
        N = f"{nm}_{k}"
        box(h, N, xh(0), xh(HL), yh(6.5), yh(2.1), zh(z0), zh(z1))
        for j, (a, b_) in enumerate(segs):
            box(h, f"{N}_Strap_{j+1}", xh(a), xh(b_), yh(2.1), yh(0), zh(z0), zh(z1), JOIN, N)
            cyl(h, f"{N}_Knuckle_{j+1}", "X", xh(a), xh(b_), yh(0), zh(0), 4, JOIN, N)

# ---- pod: contact only on the flats; a set-back 45 deg facet stiffens the L (0.5 mm normal gap to the MDF bevel)
P = "Pod_Shell"; c = find("R307_Side_Pod")
xa, xd, zd, zt = "(box_w - pod_relief)", "(box_w + 0.4 mm)", "(-0.4 mm)", "pod_relief"
poly(c, "Corner_Relief_4p5", "Y", "(pod_y0 - pod_ext - 1 mm)", "(pod_y0 + 95 mm)",
     [(xa, 0), (xa, zd), (xd, zd), (xd, zt), ("box_w", zt), ("box_w", 0)], CUT, P)
poly(c, "Corner_Facet_45", "Y", "(pod_y0 + 4 mm)", "(pod_y0 + 83 mm)",
     [("(box_w - base_bot_chamfer + 0.3 mm)", zd), (xd, zd), (xd, "(base_bot_chamfer - 0.3 mm)")], JOIN, P)

# ---- deck: extra rib for the longer rear span, pillar -> finger slot
box(find("False_Floor_Platform"), "Rib_Pillar_Rear", "(box_w/2 - 1.2 mm)", "(box_w/2 + 1.2 mm)", "(box_d/2 + 6 mm)",
    "(box_d - mdf_wall_t - deck_gap - 14 mm)", ZD(30), ZD(34), JOIN, "False_Floor_Platform")

# ---- hinge membership + colour
occ = {o.component.name: o for o in root.occurrences}
col = adsk.core.ObjectCollection.create()
for n in ("KT30_Base", "COTS_Brass_Hinges"):
    col.add(occ[n])
root.rigidGroups.add(col, False).name = "KT30_Hinges"
a = des.appearances.itemByName("Cy_Brass") or des.appearances.addByCopy(des.appearances.itemByName("Cy_COTS_LiPo"), "Cy_Brass")
for p in a.appearanceProperties:
    if p.objectType == adsk.core.ColorProperty.classType() and not p.isReadOnly and p.name == "Color":
        p.value = adsk.core.Color.create(205, 165, 70, 255)
for b in h.bRepBodies:
    b.appearance = a
des.computeAll()
report()
# STEP product names come from the part number, which does not follow a component rename
for n in ("KT30_Base", "KT30_Lid", "COTS_Brass_Hinges"):
    find(n).partNumber = n
