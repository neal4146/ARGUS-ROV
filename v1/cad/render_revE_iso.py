"""Screenshot the Rev E three.js viewer (revE_cage_sketch/index.html) to PNGs with headless Chrome.
Serves the folder on a throwaway local port, so no dev server is needed. Needs network for the three.js CDN.
Run with Deliverables/ARGUS_3D_CAD/.venv python after build_revE_3d.py.
Outputs: revE_cage_sketch/iso_revE.png (frame + tubes + thrusters), iso_revE_frame.png (frame only),
iso_revD.png (Rev D frame + tubes + thrusters, same camera), top_revE.png.
"""
import functools
import http.server
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "revE_cage_sketch"

SHOTS = [  # file, rev, tubes, thrusters, foam, view
    ("iso_revE.png", "E", True, True, False, "iso"),
    ("iso_revE_frame.png", "E", False, False, False, "iso"),
    ("iso_revD.png", "D", True, True, False, "iso"),
    ("top_revE.png", "E", True, True, False, "top"),
]


def main():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    handler = functools.partial(Quiet, directory=str(OUT))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/index.html"
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True,
                                    args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        page = browser.new_page(viewport={"width": 1500, "height": 1100}, device_scale_factor=1.5)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url)
        page.wait_for_function("window.__argus && !document.getElementById('loading')", timeout=60000)
        page.evaluate("document.getElementById('tag').style.display = 'none'")
        for fname, rev, tubes, thr, foam, view in SHOTS:
            page.evaluate("""([rev, tubes, thr, foam, view]) => {
                document.getElementById('tTubes').checked = tubes;
                document.getElementById('tThr').checked = thr;
                document.getElementById('tFoam').checked = foam;
                window.__argus.setRev(rev);
                window.__argus.frame(view);
            }""", [rev, tubes, thr, foam, view])
            page.wait_for_timeout(1500)          # orbit-control damping settles
            page.locator("#stage").screenshot(path=str(OUT / fname))
            print("wrote", fname)
        browser.close()
    srv.shutdown()
    if errors:
        print("page errors:", errors)
        sys.exit(1)


if __name__ == "__main__":
    main()
