# tie the KT29 additions to the base
if not root.rigidGroups.itemByName("KT29_Additions"):
    col = adsk.core.ObjectCollection.create()
    want = ("KT29_Base", "COTS_Makerbot_Endstop", "Endstop_Cradle", "COTS_Multi_Button", "COTS_Active_Buzzer")
    for o in root.allOccurrences:
        if o.component.name in want:
            col.add(o)
    g = root.rigidGroups.add(col, False)
    g.name = "KT29_Additions"
    print("rigid group", [o.fullPathName for o in g.occurrences])
