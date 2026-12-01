from pathlib import Path
import cadquery as cq
from OCP.gp import gp_Trsf
from OCP.Interface import Interface_Static
import json,sys,os
base=Path(__file__).resolve().parent
report=json.loads((base/'geometry_validation.json').read_text())
s=cq.Shape.importBrep(str(base/'vendor/solid_05.brep'))
t=gp_Trsf(); t.SetValues(*[v for row in report['thrusters'][0]['matrix'][:3] for v in row])
a=cq.Assembly(name='DuctTest'); a.add(s,name='Duct',loc=cq.Location(t))
for pcurves in (False,True):
    for precision in (0,1):
        Interface_Static.SetRVal_s('write.precision.val',1e-5)
        file=base/'vendor'/f'duct_pcurves_{pcurves}_precision_{precision}.step'
        a.save(str(file),exportType='STEP',write_pcurves=pcurves,precision_mode=precision)
        shape=cq.importers.importStep(str(file)).val()
        print(pcurves,precision,shape.isValid(),shape.Volume(),flush=True)
sys.stdout.flush(); os._exit(0)
