"""Offline registration UI, cancellation, bad input and full XYZ export."""
import math
import os
import random
import tempfile
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright
from studio_browser import fixture, ThreadingHTTPServer, handler


def stations(root):
    rng = random.Random(187)
    xyz = [(rng.uniform(-1.5, 1.5), rng.uniform(-1, 1), rng.uniform(-.1, 1.3))
           for _ in range(1200)]
    paths = []
    for k, yaw in enumerate([0, 72, -97]):
        a = math.radians(yaw)
        c, s = math.cos(a), math.sin(a)
        path = root / f"station-{k}.ply"
        with path.open("w") as f:
            f.write(f"ply\nformat ascii 1.0\nelement vertex {len(xyz)}\n"
                    "property float x\nproperty float y\nproperty float z\nend_header\n")
            # Distinct ordering catches exporting the helper instead of station 3.
            for x, y, z in (reversed(xyz) if k == 1 else xyz):
                f.write(f"{c*x-s*y+k*.55} {s*x+c*y-.35*k} {z+k*.46}\n")
        paths.append(path)
    return paths, xyz


def check_xray(page,root,button,n,layers):
    with page.expect_download() as dl:
        page.click(button)
    path=root/"view.html"
    dl.value.save_as(path)
    assert dl.value.suggested_filename.endswith(".html")
    assert "@@DATA@@" not in path.read_text()
    view=page.context.browser.new_page(viewport={"width":375,"height":820})
    errors=[]
    view.on("pageerror",lambda e: errors.append(str(e)))
    view.on("request",lambda r: errors.append(r.url) if not r.url.startswith("file:") else None)
    view.goto(path.as_uri())
    assert not errors,errors
    assert view.evaluate("[total,count,layers]")==[n,n,layers]
    assert view.is_visible("#color")==bool(layers>1)
    if layers>1:
        view.click("#color button:last-child")
        assert view.locator("#key .dot").count()==layers
    view.click("#mode button:last-child")
    view.click("#cam button:nth-child(2)")
    view.click("#play")
    view.wait_for_function("run && h>start")
    view.click("#play")
    assert view.evaluate("mode===2 && !run && document.body.scrollWidth<=innerWidth")
    assert not errors,errors
    view.close()


def exercise(browser, url, root):
    paths, xyz = stations(root)
    page = browser.new_page(viewport={"width": 375, "height": 820})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url + "/studio")
    page.wait_for_function("activePoints?.length===5202*3")
    page.set_input_files("#file", paths[0])
    page.wait_for_function("A.file && activePoints?.length===1200*3")
    check_xray(page,root,"#saveRay",1200,1)
    page.click("[data-tab=merge]")
    # A planar history item should be skipped without losing later stations.
    helper_id=page.locator("#addStation option", has_text="Spojovací").get_attribute("value")
    page.select_option("#addStation", value=helper_id)
    assert page.is_checked("input[aria-label='Jen pro zarovnání · stanoviště 2']")
    page.set_input_files("#stationFiles", paths[1:])
    assert page.locator(".station").count() == 4
    helper="input[aria-label='Jen pro zarovnání · stanoviště 3']"
    page.check(helper)
    page.click("#alignICP")
    page.click("#alignICP")
    assert page.is_checked(helper)
    assert page.is_hidden("#saveICP") and "zrušen" in page.inner_text("#icpInfo")
    page.click("#alignICP")
    page.wait_for_function("!assembly.busy", timeout=120000)
    assert page.locator("#stations .quality").count() == 2, page.inner_text("#autoPanel")
    assert "Vynecháno" in page.inner_text("#stations")
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    assert page.is_checked(helper)
    assert page.is_checked("input[aria-label='Zobrazit pomocné stanoviště 3']")
    check_xray(page,root,"#rayICP",2400,2)
    for idx,copies in enumerate([2,3,2]):
        if idx == 1:
            page.uncheck(helper)
        if idx == 2:
            page.locator("input[aria-label='Zobrazit a exportovat stanoviště 3']").uncheck()
        with page.expect_download() as dl:
            page.click("#saveICP")
        assert dl.value.suggested_filename==f"HanzScan-ICP-{copies}.ply"
        header, data = dl.value.path().read_text().split("end_header\n")
        assert f"element vertex {copies*len(xyz)}\n" in header
        rows = data.splitlines()
        assert len(rows) == copies * len(xyz)
        for i, row in enumerate(rows):
            pos = i % len(xyz)
            if copies == 3 and i // len(xyz) == 1:
                pos = -pos-1
            assert math.dist(xyz[pos], list(map(float, row.split()))) < .003
    page.locator("#stations .station").last.locator("label input").first.check()
    assert page.is_hidden("#saveICP")
    page.set_input_files("#file", paths[1])
    page.wait_for_function("A.file.name==='station-1.ply' && activePoints?.length===1200*3")
    assert page.locator(".station").count() == 1
    assert not errors, errors
    page.close()


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        ctrl=fixture(root)
        ctrl.scan.meta["registration_only"]=True
        ctrl.scan.save()
        with ThreadingHTTPServer(("127.0.0.1", 0), handler(ctrl)) as srv:
            Thread(target=srv.serve_forever, daemon=True).start()
            try:
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
                    exercise(browser, f"http://127.0.0.1:{srv.server_port}", root)
                    browser.close()
            finally:
                srv.shutdown()
    print("PASS: mobile ICP, history + local PLY, cancel, skip, layer selection, XYZ export, reset")


if __name__ == "__main__":
    main()
