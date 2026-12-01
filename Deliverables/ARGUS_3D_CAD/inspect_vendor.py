from pathlib import Path
import json
import cadquery as cq
from OCP.ShapeFix import ShapeFix_Shape

BASE=Path(__file__).resolve().parent
shape=cq.importers.importStep(str(BASE/'vendor/T200/T200.STEP')).val()
report=[]
for i,s in enumerate(shape.Solids()):
    b=s.BoundingBox()
    info={'index':i,'valid':s.isValid(),'volume_mm3':s.Volume(),
          'bbox':[b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax]}
    if not info['valid']:
        fixer=ShapeFix_Shape(s.wrapped)
        fixer.Perform()
        fixed=cq.Shape.cast(fixer.Shape())
        info['valid_after_heal']=fixed.isValid()
        if fixed.isValid():s=fixed
    s.exportBrep(str(BASE/f'vendor/solid_{i:02}.brep'))
    report.append(info)
    print(info,flush=True)
(BASE/'vendor/inspection.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
