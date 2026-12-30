"""Parametric helpers for the Cypher vault. Loaded inside Fusion 360 (adsk).

World frame: origin = outer front-left-bottom corner of the MDF base.
+X right, +Y rear, +Z up. Every component sits at the identity transform.
All coordinates are Fusion expressions, so geometry follows User Parameters.
"""
import adsk.core, adsk.fusion

app = adsk.core.Application.get()
des = adsk.fusion.Design.cast(app.activeProduct)
root = des.rootComponent
um = des.unitsManager
VI = adsk.core.ValueInput
OPS = adsk.fusion.FeatureOperations
NEW, CUT, JOIN = OPS.NewBodyFeatureOperation, OPS.CutFeatureOperation, OPS.JoinFeatureOperation


def E(v):
    """number (mm) or expression -> expression"""
    return v if isinstance(v, str) else f"({v:.4f} mm)"


def val(e):
    return um.evaluateExpression(E(e), "mm")  # cm


# --- coordinate helpers: arguments are nominal mm in the original 160 (KT28) box;
# the wall-anchored expressions carry them over to KT29 ---
def X(n): return f"(mdf_wall_t + ({n - 6:.4f} mm))"            # anchored to left inner wall
def Y(n): return f"(mdf_wall_t + ({n - 6:.4f} mm))"            # anchored to front inner wall
def Z(n): return f"(mdf_bottom_t + ({n - 4:.4f} mm))"          # anchored to inner floor
def XR(n): return f"(box_w - mdf_wall_t - ({154 - n:.4f} mm))"  # anchored to right inner wall
def YR(n): return f"(box_d - mdf_wall_t - ({154 - n:.4f} mm))"  # anchored to rear inner wall
def XO(n): return f"(box_w + ({n - 160:.4f} mm))"              # outside of right wall
def ZD(n): return f"(mdf_bottom_t + elec_bay_h + ({n - 34:.4f} mm))"  # deck underside
def ZL(n): return f"(box_h - mdf_top_t - ({66 - n:.4f} mm))"   # lid underside


def R(u, v):
    """Tilted sensor frame (u up the slope, v outward normal) -> (Y, Z) expressions"""
    u, v = E(u), E(v)
    c, s = "cos(r307_tilt_deg)", "sin(r307_tilt_deg)"
    return (f"(pod_y0 + {u}*{c} - {v}*{s})", f"(pod_z0 + {u}*{s} + {v}*{c})")


def comp(name):
    for o in root.occurrences:
        if o.component.name == name:
            return o.component
    o = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    o.component.name = name
    return o.component


def find(name):
    """existing component anywhere in the assembly (sub-components included)"""
    c = des.allComponents.itemByName(name)
    if not c:
        raise RuntimeError("no component " + name)
    return c


def subcomp(parent, name):
    """existing or new component placed inside `parent` at identity"""
    for o in parent.occurrences:
        if o.component.name == name:
            return o.component
    o = parent.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    o.component.name = name
    return o.component


def body(c, name):
    b = c.bRepBodies.itemByName(name)
    if not b:
        raise RuntimeError(f"no body {name} in {c.name}")
    return b


AX = {"X": 0, "Y": 1, "Z": 2}
PLANE_AXES = {"X": (1, 2), "Y": (0, 2), "Z": (0, 1)}


def _sketch(c, axis, off, name):
    base = {"X": c.yZConstructionPlane, "Y": c.xZConstructionPlane, "Z": c.xYConstructionPlane}[axis]
    n = base.geometry.normal
    sgn = 1 if (n.x, n.y, n.z)[AX[axis]] > 0 else -1
    off = E(off)
    pi = c.constructionPlanes.createInput()
    pi.setByOffset(base, VI.createByString(off if sgn > 0 else f"-({off})"))
    pl = c.constructionPlanes.add(pi)
    pl.name = name + "_pl"
    pl.isLightBulbOn = False
    sk = c.sketches.add(pl)
    sk.name = name + "_sk"
    return sk, sgn


def _pt(axis, off, a, b):
    p = [0, 0, 0]
    p[AX[axis]] = val(off)
    i, j = PLANE_AXES[axis]
    p[i], p[j] = val(a), val(b)
    return adsk.core.Point3D.create(*p)


def _locate(sk, axis, spt, a, b, skip=()):
    """Dimension a sketch point to the sketch origin with expressions a, b."""
    i, j = PLANE_AXES[axis]
    xd, yd = sk.xDirection, sk.yDirection
    xv = (xd.x, xd.y, xd.z)
    h, v = (a, b) if abs(xv[i]) > 0.5 else (b, a)
    o = sk.originPoint
    g = spt.geometry
    D = adsk.fusion.DimensionOrientations
    tp = adsk.core.Point3D.create(g.x + 0.3, g.y + 0.3, 0)
    for e, orient, horiz in ((h, D.HorizontalDimensionOrientation, True), (v, D.VerticalDimensionOrientation, False)):
        if horiz in skip:
            continue
        e = E(e)
        x = val(e)
        if abs(x) < 1e-6:
            (sk.geometricConstraints.addVerticalPoints if horiz else sk.geometricConstraints.addHorizontalPoints)(o, spt)
        else:
            d = sk.sketchDimensions.addDistanceDimension(o, spt, orient, tp)
            d.parameter.expression = e if x > 0 else f"-({e})"


def _constrain(sk, axis, lines, pts):
    """H/V-constrain edges whose ends share an expression; dimension the rest."""
    i, _ = PLANE_AXES[axis]
    xd = sk.xDirection
    swap = abs((xd.x, xd.y, xd.z)[i]) < 0.5
    hv = [((E(b), E(a)) if swap else (E(a), E(b))) for a, b in pts]
    n = len(pts)
    grp = {(k, d): (k, d) for k in range(n) for d in (0, 1)}

    def find(q):
        while grp[q] != q:
            q = grp[q]
        return q
    for k, ln in enumerate(lines):
        m = (k + 1) % n
        for d in (0, 1):
            if hv[k][d] == hv[m][d]:
                (sk.geometricConstraints.addVertical if d == 0 else sk.geometricConstraints.addHorizontal)(ln)
                grp[find((k, d))] = find((m, d))
    done = set()
    for k, ln in enumerate(lines):
        skip = []
        for d in (0, 1):
            f = find((k, d))
            if f in done:
                skip.append(d == 0)   # True = horizontal coordinate already known
            done.add(f)
        _locate(sk, axis, ln.startSketchPoint, pts[k][0], pts[k][1], skip)


def _extrude(c, sk, sgn, prof, length, name, op, target):
    ex = c.features.extrudeFeatures
    inp = ex.createInput(prof, op)
    inp.setDistanceExtent(False, VI.createByString(length if sgn > 0 else f"-({length})"))
    if op != NEW:
        inp.participantBodies = [body(c, target)]
    f = ex.add(inp)
    f.name = name
    if op == NEW:
        f.bodies.item(0).name = name
    sk.isVisible = False
    return f


def poly(c, name, axis, a0, a1, pts, op=NEW, target=None):
    """Prism along `axis` from a0 to a1; pts = other two coords in XYZ order."""
    sk, sgn = _sketch(c, axis, a0, name)
    sp = [sk.modelToSketchSpace(_pt(axis, a0, a, b)) for a, b in pts]
    for p in sp:
        p.z = 0
    L = sk.sketchCurves.sketchLines
    first = L.addByTwoPoints(sp[0], sp[1])
    lines = [first]
    for p in sp[2:]:
        lines.append(L.addByTwoPoints(lines[-1].endSketchPoint, p))
    lines.append(L.addByTwoPoints(lines[-1].endSketchPoint, first.startSketchPoint))
    _constrain(sk, axis, lines, pts)
    return _extrude(c, sk, sgn, sk.profiles.item(0), f"({E(a1)} - {E(a0)})", name, op, target)


def box(c, name, x0, x1, y0, y1, z0, z1, op=NEW, target=None):
    return poly(c, name, "Z", z0, z1, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], op, target)


def cyl(c, name, axis, a0, a1, ca, cb, dia, op=NEW, target=None):
    sk, sgn = _sketch(c, axis, a0, name)
    p = sk.modelToSketchSpace(_pt(axis, a0, ca, cb))
    p.z = 0
    ci = sk.sketchCurves.sketchCircles.addByCenterRadius(p, val(dia) / 2)
    _locate(sk, axis, ci.centerSketchPoint, ca, cb)
    d = sk.sketchDimensions.addDiameterDimension(ci, adsk.core.Point3D.create(p.x + 0.5, p.y + 0.5, 0))
    d.parameter.expression = E(dia)
    return _extrude(c, sk, sgn, sk.profiles.item(0), f"({E(a1)} - {E(a0)})", name, op, target)


def rev(c, name, axis, off, pts, op=NEW, target=None):
    """Revolve a half profile about the line pts[0]->pts[1] (both on the axis)."""
    sk, _ = _sketch(c, axis, off, name)
    sp = [sk.modelToSketchSpace(_pt(axis, off, a, b)) for a, b in pts]
    for p in sp:
        p.z = 0
    L = sk.sketchCurves.sketchLines
    first = L.addByTwoPoints(sp[0], sp[1])
    lines = [first]
    for p in sp[2:]:
        lines.append(L.addByTwoPoints(lines[-1].endSketchPoint, p))
    lines.append(L.addByTwoPoints(lines[-1].endSketchPoint, first.startSketchPoint))
    _constrain(sk, axis, lines, pts)
    rf = c.features.revolveFeatures
    inp = rf.createInput(sk.profiles.item(0), first, op)
    inp.setAngleExtent(False, VI.createByString("360 deg"))
    if op != NEW:
        inp.participantBodies = [body(c, target)]
    f = rf.add(inp)
    f.name = name
    if op == NEW:
        f.bodies.item(0).name = name
    sk.isVisible = False
    return f


def edges_where(b, pred):
    col = adsk.core.ObjectCollection.create()
    for e in b.edges:
        if pred(e):
            col.add(e)
    return col


def ends(e):
    p, q = e.startVertex.geometry, e.endVertex.geometry
    return [(round(p.x * 10, 3), round(p.y * 10, 3), round(p.z * 10, 3)),
            (round(q.x * 10, 3), round(q.y * 10, 3), round(q.z * 10, 3))]


def straight(e):
    return e.startVertex is not None and e.endVertex is not None and \
        e.geometry.curveType == adsk.core.Curve3DTypes.Line3DCurveType


def fillet(c, b, pred, r, name):
    col = edges_where(b, lambda e: straight(e) and pred(ends(e)))
    if not col.count:
        raise RuntimeError("no edges for " + name)
    i = c.features.filletFeatures.createInput()
    i.edgeSetInputs.addConstantRadiusEdgeSet(col, VI.createByString(E(r)), False)
    f = c.features.filletFeatures.add(i)
    f.name = name
    return col.count


def chamfer(c, b, pred, r, name):
    col = edges_where(b, lambda e: straight(e) and pred(ends(e)))
    if not col.count:
        raise RuntimeError("no edges for " + name)
    i = c.features.chamferFeatures.createInput2()
    i.chamferEdgeSets.addEqualDistanceChamferEdgeSet(col, VI.createByString(E(r)), False)
    f = c.features.chamferFeatures.add(i)
    f.name = name
    return col.count


def near(a, b, t=0.02):
    return abs(a - b) < t


def vertical(p):
    return near(p[0][0], p[1][0]) and near(p[0][1], p[1][1])


def report():
    bad = [(t.name, t.errorOrWarningMessage) for t in des.timeline
           if t.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState]
    print("timeline", des.timeline.count, "unhealthy", bad)
    for o in root.allOccurrences:
        for b in o.bRepBodies:
            m, M = b.boundingBox.minPoint, b.boundingBox.maxPoint
            print(f"{o.component.name}/{b.name}: X {m.x*10:.2f}..{M.x*10:.2f} Y {m.y*10:.2f}..{M.y*10:.2f} "
                  f"Z {m.z*10:.2f}..{M.z*10:.2f} vol {b.volume:.3f}cm3 lumps {b.lumps.count}")
