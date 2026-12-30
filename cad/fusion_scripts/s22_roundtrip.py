# open the exported archive as a NEW unsaved document, inspect + drive every joint, close it, return to the live one
import adsk.core, adsk.fusion, math
app = adsk.core.Application.get()
live = app.activeDocument
im = app.importManager
doc = im.importToNewDocument(im.createFusionArchiveImportOptions("F:/Facultate/AnIII/Robotica/Cypher/cad/exports/Cypher_Vault.f3d"))
if doc is None or doc == live:
    raise RuntimeError("import did not create a separate document")
try:
    doc.activate()
    d = adsk.fusion.Design.cast(app.activeProduct)
    print("imported", doc.name, "timeline", d.timeline.count, "bad", [t.name for t in d.timeline if t.healthState not in (0, 5)])
    J = {j.name: j for c in d.allComponents for j in c.asBuiltJoints}
    sl = lambda j: j.jointMotion.objectType.endswith("SliderJointMotion")
    def get(j): return round(j.jointMotion.slideValue * 10, 3) if sl(j) else round(math.degrees(j.jointMotion.rotationValue), 3)
    for n, j in J.items():
        l = j.jointMotion.slideLimits if sl(j) else j.jointMotion.rotationLimits
        k = 10 if sl(j) else 180 / math.pi
        print(n, "|", j.occurrenceOne.component.name, "->", j.occurrenceTwo.component.name, "| value", get(j), "limits", round(l.minimumValue * k, 3), round(l.maximumValue * k, 3),
              l.isMinimumValueEnabled, l.isMaximumValueEnabled, "rest", round(l.restValue * k, 3) if l.isRestValueEnabled else None)
    print("links", [m.name for c in d.allComponents for m in c.motionLinks], "groups", [(g.name, g.occurrences.count if hasattr(g.occurrences, "count") else len(g.occurrences)) for c in d.allComponents for g in c.rigidGroups])
    for n, v in (("Servo_Horn_Revolute", 35), ("Lid_Hinge_Revolute", 180), ("Endstop_Lever_Revolute", 18), ("Button_Cap_Slider", .5)):
        if sl(J[n]): J[n].jointMotion.slideValue = v / 10
        else: J[n].jointMotion.rotationValue = math.radians(v)
    print("driven", {n: get(j) for n, j in J.items()})
    for o in d.rootComponent.allOccurrences:
        if o.component.name in ("KT30_Lid", "False_Floor_Platform", "Hinge_Lid_Leaves", "Hinge_Base_Leaves"):
            b = o.boundingBox
            print(o.component.name, [round(v * 10, 2) for v in b.minPoint.asArray() + b.maxPoint.asArray()])
finally:
    doc.close(False)      # the temporary import only
    live.activate()
print("active again:", app.activeDocument.name, "modified", app.activeDocument.isModified, "open docs", app.documents.count)
