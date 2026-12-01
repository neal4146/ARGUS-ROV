from pathlib import Path
import cadquery as cq
from OCP.Interface import Interface_Static
from OCP.ShapeFix import ShapeFix_Shape
import os,sys
base=Path(__file__).resolve().parent
s=cq.Shape.importBrep(str(base/'vendor/solid_13.brep'))
for precision in (0,1):
    Interface_Static.SetRVal_s('write.precision.val',1e-5)
    path=base/'vendor'/f'rotor_rebuilt_{precision}.step'
    cq.Assembly(s,name='Rotor').save(str(path),exportType='STEP',write_pcurves=False,precision_mode=precision)
    result=cq.importers.importStep(str(path)).val()
    print(precision,'raw',result.isValid(),result.Volume(),len(result.Solids()),flush=True)
    fixer=ShapeFix_Shape(result.wrapped); fixer.Perform(); fixed=cq.Shape.cast(fixer.Shape())
    print(precision,'healed',fixed.isValid(),fixed.Volume(),len(fixed.Solids()),flush=True)
    if fixed.isValid(): fixed.exportBrep(str(base/'vendor'/f'rotor_rebuilt_valid_{precision}.brep'))
sys.stdout.flush();os._exit(0)
