# one binary STL per printed body
import os
EXP = "F:/Facultate/AnIII/Robotica/Cypher/cad/exports/"
ALL = [("R307_Side_Pod", "Pod_Shell"), ("R307_Side_Pod", "Rear_Cover"), ("Button_Cap", "@pod"),
           ("False_Floor_Platform", None), ("Lid_Catch_Loop", None),
           ("Servo_Bracket", "@"), ("Guide_Collar", "@"), ("Deadbolt_Pin", "@"), ("Endstop_Cradle", "@"),
           ("OLED_Front_Bezel", "Front_Bezel"), ("OLED_Front_Bezel", "PCB_Cradle"),
           ("Lower_Bay_Cradles", "LiPo_Bay"), ("Lower_Bay_Cradles", "MPU6050_Boss"), ("Lower_Bay_Cradles", "Buck_Tray")]
em = des.exportManager
for cn, bn in globals().get("PART", ALL):
    fn = f"R307_Side_Pod__{cn}" if bn == "@pod" else cn if bn is None else f"Servo_Deadbolt_Assembly__{cn}" if bn == "@" else f"{cn}__{bn}"
    b = body(find(cn), cn if bn in (None, "@", "@pod") else bn)
    o = em.createSTLExportOptions(b, EXP + fn + ".stl")
    o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
    o.isBinaryFormat = True
    o.sendToPrintUtility = False
    print(fn, em.execute(o), round(b.volume * 1000, 1))
