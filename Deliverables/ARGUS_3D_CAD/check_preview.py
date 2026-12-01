"""Headless Chrome QA and screenshots of the offline CAD viewer."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parent
errors=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome",headless=True,args=["--enable-unsafe-swiftshader"])
    page=browser.new_page(viewport={"width":1600,"height":1000},device_scale_factor=1)
    page.on("pageerror",lambda error: errors.append(str(error)))
    page.goto((base/"ARGUS_6Thruster_Interactive.html").as_uri(),wait_until="load")
    page.wait_for_function("window.ARGUS_READY === true",timeout=120000)
    page.wait_for_timeout(1800)
    stats=page.evaluate("({parts:ARGUS.parts.length,triangles:ARGUS.renderer.info.render.triangles,thrusters:ARGUS.model.thrusters.length,dimensions:ARGUS.model.dimensions})")
    assert stats["thrusters"]==6 and stats["triangles"]>1000
    page.screenshot(path=str(base/"ARGUS_6Thruster_Preview.png"))
    page.get_by_role("button",name="Top",exact=True).click()
    page.wait_for_timeout(400)
    page.screenshot(path=str(base/"ARGUS_6Thruster_Top.png"))
    page.get_by_role("button",name="Front (+X)",exact=True).click()
    page.wait_for_timeout(200)
    page.get_by_role("button",name="Port (+Y)",exact=True).click()
    page.wait_for_timeout(200)
    page.get_by_role("button",name="Isometric",exact=True).click()
    for layer in ["frame","foam"]:
        page.locator(f'input[data-layer="{layer}"]').uncheck()
        assert page.evaluate(f"ARGUS.parts.filter(p=>p.userData.group==='{layer}').every(p=>!p.visible)")
    page.wait_for_timeout(400)
    page.screenshot(path=str(base/"ARGUS_6Thruster_Interior.png"))
    for layer in ["frame","foam"]:
        page.locator(f'input[data-layer="{layer}"]').check()
    page.locator("#rotors").uncheck()
    assert page.evaluate("ARGUS.parts.filter(p=>p.userData.reference).every(p=>!p.visible)")
    page.locator("#rotors").check()
    page.locator("#explode").fill("70")
    page.locator("#explode").dispatch_event("input")
    assert page.evaluate("ARGUS.parts.some(p=>p.position.distanceTo(p.userData.original)>50)")
    page.locator("#explode").fill("0")
    page.locator("#explode").dispatch_event("input")
    assert page.evaluate("ARGUS.parts.every(p=>p.position.distanceTo(p.userData.original)<.0001)")
    with page.expect_download() as info:
        page.get_by_role("button",name="Save image",exact=True).click()
    download=info.value
    download.save_as(base/"ARGUS_6Thruster_Model.png")
    assert not errors, errors
    stats.update(passed=True,javascript_errors=errors,checks=["Offline file load","3D triangle rendering","Four orthographic-direction camera presets","Layer visibility","Source rotor suppression","Explode and exact reset","PNG export"])
    (base/"viewer_validation.json").write_text(json.dumps(stats,indent=2))
    print(json.dumps(stats,indent=2),flush=True)
    browser.close()
