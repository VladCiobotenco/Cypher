EXP = "F:/Facultate/AnIII/Robotica/Cypher/cad/exports/"
em = des.exportManager
print("step", em.execute(em.createSTEPExportOptions(EXP + "Cypher_Vault_Assembly.step", root)))
print("f3d", em.execute(em.createFusionArchiveExportOptions(EXP + "Cypher_Vault.f3d", root)))
