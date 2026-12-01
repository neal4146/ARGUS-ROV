"""Generate dimension table, reproducibility manifest and compact handoff ZIP."""
from pathlib import Path
import csv
import hashlib
import json
import zipfile

base=Path(__file__).resolve().parent
p=json.loads((base/'parameters.json').read_text())
baseline={'thruster_count','thruster_x_mm','thruster_y_mm','vertical_y_mm','vector_angle_deg','frame_length_mm','frame_width_mm','frame_height_mm','plate_thickness_mm'}
with (base/'parameter_table.csv').open('w',newline='',encoding='utf-8-sig') as stream:
    writer=csv.writer(stream)
    writer.writerow(['Parameter','Value','Units','Tag','Drives'])
    for key,value in p.items():
        unit='mm' if key.endswith('_mm') else 'degrees' if key.endswith('_deg') else 'radians' if key.endswith('_rad') else 'count'
        tag='ASSUMED: proposed planning baseline' if key in baseline else 'ASSUMED: review CAD choice'
        writer.writerow([key,value,unit,tag,key.removesuffix('_mm').removesuffix('_deg').removesuffix('_rad').replace('_',' ')])
    writer.writerow(['source_shaft_reference_x_mm',-10.691029,'mm','DERIVED FROM MANUFACTURER CAD','Axial envelope midpoint on source shaft'])
    writer.writerow(['source_foot_x_mm',5.2517766,'mm','DERIVED FROM MANUFACTURER CAD','Mount foot axial centre'])
    writer.writerow(['source_foot_z_mm',-49,'mm','DERIVED FROM MANUFACTURER CAD','Mount foot contact plane'])
files=[base/name for name in ['README.md','build_cad.py','verify_export.py','check_preview.py','package_cad.py',
    'viewer_template.html','parameters.json','parameter_table.csv','components.csv','thruster_coordinates.csv',
    'geometry_validation.json','viewer_validation.json','ARGUS_6Thruster_Assembly.step','ARGUS_6Thruster_Interactive.html',
    'ARGUS_6Thruster_Preview.png','ARGUS_6Thruster_Interior.png','ARGUS_6Thruster_Top.png','ARGUS_6Thruster_Model.png',
    'vendor/T200/T200.STEP','vendor/three.min.js','vendor/THREE_LICENSE.txt']]
files.extend(sorted((base/'4Thruster_Fallback').glob('*.step')))
files.extend(sorted((base/'4Thruster_Fallback').glob('*.html')))
files.extend(sorted((base/'4Thruster_Fallback').glob('*.csv')))
files.append(base/'4Thruster_Fallback/geometry_validation.json')
for folder in [base,base/'4Thruster_Fallback']:
    report=json.loads((folder/'geometry_validation.json').read_text())
    assert report['step_round_trip']['passed'], f'Cannot package unverified STEP: {folder}'
    assert not report['interferences_over_0p1_mm3'] and not report['vertical_flow_frame_obstructions']
assert json.loads((base/'viewer_validation.json').read_text())['passed']
manifest={str(file.relative_to(base)).replace('\\','/'):{'bytes':file.stat().st_size,'sha256':hashlib.sha256(file.read_bytes()).hexdigest()} for file in files}
(base/'file_manifest.json').write_text(json.dumps(manifest,indent=2))
files.append(base/'file_manifest.json')
archive=base/'ARGUS_3D_CAD_Package.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as bundle:
    for file in files:
        bundle.write(file,Path('ARGUS_3D_CAD')/file.relative_to(base))
with zipfile.ZipFile(archive) as bundle:
    assert bundle.testzip() is None
print(json.dumps({'package':str(archive),'bytes':archive.stat().st_size,'files':len(files),'zip_integrity':'passed'},indent=2))
