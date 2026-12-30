# usage inside Fusion: exec this with STAGES = [...]; logs the time of every stage
import time
def go(files, **kw):
    D = "F:/Facultate/AnIII/Robotica/Cypher/cad/fusion_scripts/"
    g = dict(kw)
    for f in files:
        t = time.time()
        exec(compile(open(D + f, encoding="utf-8").read(), f, "exec"), g)
        print(f, kw.get("STAGE", ""), round(time.time() - t, 1), "s")
    return g
