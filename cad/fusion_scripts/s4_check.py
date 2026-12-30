# Exact boolean interference checks on temporary B-Rep copies (assembly pose, all sub-components)
import math, time
tb = adsk.fusion.TemporaryBRepManager.get()
BT = adsk.fusion.BooleanTypes
V3, P3 = adsk.core.Vector3D, adsk.core.Point3D
LID = ("KT30_Lid", "Lid_Catch_Loop")


def moves(x): return x[0] in LID or x[1].startswith("Lid_Leaf")


def item(n):
    for i in range(des.timeline.count - 1, -1, -1):
        if des.timeline.item(i).name == n:
            return des.timeline.item(i).entity


def pose(deg):
    item("Servo_Horn_Revolute").jointMotion.rotationValue = math.radians(deg)
    s = item("Deadbolt_Slider").jointMotion.slideValue * 10
    print(f"pose {deg}: bolt slide {s:.3f} mm")
    return s


def bodies():
    """(component, body, world-space temp copy, bbox)"""
    out = []
    for o in root.allOccurrences:
        for b in o.bRepBodies:
            t = tb.copy(b)
            out.append((o.component.name, b.name, t, t.boundingBox))
    return out


def vol(a, b):
    """intersection volume mm3 of two temp bodies"""
    if not a.boundingBox.intersects(b.boundingBox):
        return 0.0
    t = tb.copy(a)
    if not tb.booleanOperation(t, b, BT.IntersectionBooleanType):
        return float("nan")
    return t.volume * 1000 if t.faces.count else 0.0


def static(label, L):
    n, hits = 0, []
    for i in range(len(L)):
        for j in range(i + 1, len(L)):
            if L[i][0] == L[j][0] and L[i][0].startswith("COTS"):
                continue
            n += 1
            v = vol(L[i][2], L[j][2])
            if not v <= 0.01:
                hits.append((f"{L[i][0]}/{L[i][1]}", f"{L[j][0]}/{L[j][1]}", round(v, 3)))
    print(label, "bodies", len(L), "pairs", n, "hits", len(hits))
    for h in hits:
        print("   ", h)


def lid_matrix(a):
    m = adsk.core.Matrix3D.create()
    m.setToRotation(math.radians(-a), V3.create(1, 0, 0), P3.create(0, val("box_d"), val("(box_h - lid_h)")))
    return m


def modelled(): return math.degrees(item("Endstop_Lever_Revolute").jointMotion.rotationValue)   # current lever joint value


def lever_at(L, th):
    """endstop lever at th degrees above the switch body (0 = bottomed, modelled() = lid closed)"""
    t = tb.copy([x for x in L if x[1] == "Lever"][0][2])
    m = adsk.core.Matrix3D.create()
    hinge = P3.create(val("box_w/2 - 13.5 mm"), 0, val("endstop_pcb_z + 15.5 mm"))
    m.setToRotation(math.radians(modelled() - th), V3.create(0, 1, 0), hinge)   # +Y rotation lowers +X
    tb.transform(t, m)
    return t


def tip(th):  # crest height above the switch body, mm
    return 13.6 * math.sin(math.radians(th)) + 1.35 * math.cos(math.radians(th))


# free crest = endstop_free_tip above the PCB edge = +0.5 above the switch body
FREE = math.degrees(math.asin((val("endstop_free_tip") * 10 + 0.5) / 13.6668)) - 5.669


def sweep(L, angles, label):
    """rotate lid + catch loop about the hinge; lever is free (worst case) unless touched by the loop"""
    mv = [x for x in L if moves(x)]
    rest = [x for x in L if not moves(x) and x[1] != "Lever"]
    bad = 0
    for a in angles:
        m = lid_matrix(a)
        for c, n, b, _ in mv:
            t = tb.copy(b)
            tb.transform(t, m)
            for c2, n2, b2, _ in rest:
                v = vol(t, b2)
                if not v <= 0.01:
                    bad += 1
                    print(f"   HIT lid {a}: {n} x {c2}/{n2} {v:.2f}")
    print(label, "lid angles", len(list(angles)), "hits", bad)


def lever_state(L, a):
    """(lever angle, crest height above switch body, deflection from free) at lid angle a"""
    q = tb.copy([x for x in L if x[1] == "Lid_Catch_Loop"][0][2])
    tb.transform(q, lid_matrix(a))
    if vol(lever_at(L, FREE), q) <= 1e-4:
        return FREE, tip(FREE), 0.0
    lo, hi = 0.0, FREE      # largest non-overlapping angle
    for _ in range(12):
        mid = (lo + hi) / 2
        if vol(lever_at(L, mid), q) <= 1e-4:
            lo = mid
        else:
            hi = mid
    return lo, tip(lo), tip(FREE) - tip(lo)
