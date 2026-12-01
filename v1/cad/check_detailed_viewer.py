"""Render review images and check the offline detailed assembly viewer."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parent / "detailed"
errors=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome",headless=True,args=["--enable-unsafe-swiftshader"])
    page=browser.new_page(viewport={"width":1680,"height":1050},device_scale_factor=1)
    page.on("pageerror",lambda error:errors.append(str(error)))
    page.goto((root/"ARGUS_V1_RevB_Interactive.html").as_uri(),wait_until="load")
    page.wait_for_function("window.ARGUS_READY === true",timeout=60000)
    page.wait_for_timeout(1200)
    stats=page.evaluate("({components:ARGUS.parts.length,triangles:ARGUS.renderer.info.render.triangles,materials:Object.keys(ARGUS.model.materials).length})")
    assert stats["components"]>250 and stats["triangles"]>10000
    page.screenshot(path=str(root/"ARGUS_V1_RevB_Preview.png"))
    for name in ("Top","Front","Starboard","Rear service"):
        page.get_by_role("button",name=name,exact=True).click()
        page.wait_for_timeout(300)
        page.screenshot(path=str(root/("ARGUS_V1_RevB_"+name.replace(" ","_")+".png")))
    page.get_by_role("button",name="Isometric",exact=True).click()
    page.get_by_role("button",name="Interior",exact=True).click()
    assert page.evaluate("ARGUS.parts.filter(p=>p.userData.name.startsWith('P2_')||p.userData.group==='buoyancy').every(p=>!p.visible)")
    page.wait_for_timeout(300)
    page.screenshot(path=str(root/"ARGUS_V1_RevB_Interior.png"))
    page.get_by_role("button",name="Interior",exact=True).click()
    page.locator('[data-layer="hardware"]').uncheck()
    assert page.evaluate("ARGUS.parts.filter(p=>p.userData.group==='hardware').every(p=>!p.visible)")
    page.locator('[data-layer="hardware"]').check()
    page.locator('#search').fill('M2_FS_T200')
    assert page.evaluate("ARGUS.parts.filter(p=>p.visible).length > 0 && ARGUS.parts.filter(p=>p.visible).every(p=>p.userData.name.includes('M2_FS_T200'))")
    page.locator('#search').fill('')
    page.locator('#explode').fill('65');page.locator('#explode').dispatch_event('input')
    assert page.evaluate("ARGUS.parts.some(p=>p.position.distanceTo(p.userData.original)>80)")
    page.wait_for_timeout(300)
    page.screenshot(path=str(root/"ARGUS_V1_RevB_Exploded.png"))
    page.locator('#explode').fill('0');page.locator('#explode').dispatch_event('input')
    assert page.evaluate("ARGUS.parts.every(p=>p.position.distanceTo(p.userData.original)<.00001)")
    page.locator('#section').check()
    assert page.evaluate("ARGUS.parts.every(p=>p.material.clippingPlanes.length===1)")
    page.wait_for_timeout(300)
    page.screenshot(path=str(root/"ARGUS_V1_RevB_Section.png"))
    page.locator('#section').uncheck()
    with page.expect_download() as download:
        page.get_by_role('button',name='Save current view as PNG',exact=True).click()
    download.value.save_as(root/'ARGUS_V1_RevB_Model.png')
    assert not errors,errors
    stats.update(passed=True,errors=errors,checks=['Offline load','CAD mesh rendering','Camera presets','Interior view','Visibility','Search','Explode/reset','Section/reset','PNG export'])
    (root/'viewer_validation.json').write_text(json.dumps(stats,indent=2))
    print(json.dumps(stats,indent=2),flush=True)
    browser.close()
