"""Optional end-to-end UI test. Local ephemeral server, simulated inputs only."""
import os
import tempfile
from pathlib import Path
from threading import Thread
from types import SimpleNamespace
from playwright.sync_api import sync_playwright
from test_rpi_scan_server import Controller, FakeSensors, ScanFile, ThreadingHTTPServer, handler


def fixture(root):
    cfg=SimpleNamespace(data=root,max_angle=180,steps_per_rev=3200,theta_sign=1,
                        theta_zero=103,pivot=(0,0,0),limits=False,reverse=False)
    ctrl=Controller(cfg,FakeSensors(),None)
    for k in range(2):
        scan=ScanFile(root,dict(passes=2))
        points=[(x/40,y/40,(x+y)/100+k/20,5,0,0,0)
                for x in range(-25,26) for y in range(-25,26) for _ in range(2)]
        scan.append_rows(points)
        scan.finish("complete",None)
        ctrl.scan=scan
    ctrl.cloud=points
    ctrl.state="complete"
    return ctrl


def exercise(browser,base,fallback):
    page=browser.new_page(viewport={"width":375 if fallback else 1280,"height":812})
    errors=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("request",lambda req: errors.append(req.url) if not req.url.startswith(base+"/") else None)
    if fallback:
        page.add_init_script("""const original=HTMLCanvasElement.prototype.getContext;
          HTMLCanvasElement.prototype.getContext=function(t,...args){
           return t==='webgl2'?null:original.call(this,t,...args);
          }""")
    page.goto(base+"/")
    page.wait_for_selector("#projections a")
    assert page.locator("#projections a").count()==6
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    overview_url=page.get_attribute("#inspect","href")
    assert overview_url.endswith("/overview")
    page.goto(base+overview_url)
    page.wait_for_function("!$('png').disabled && $('atlasCount').textContent===fmt(5202)+' bodů'")
    assert page.locator("#atlasGrid button:enabled").count()==6
    page.check("#fullExtent")
    page.wait_for_function("!$('png').disabled")
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    with page.expect_download() as grid:
        page.click("#png")
    assert grid.value.suggested_filename.endswith("-prehled.png")
    assert grid.value.path().read_bytes().startswith(b"\x89PNG")
    for key in ["top","front","right","back","left","density"]:
        page.click("[data-projection="+key+"]")
        page.wait_for_function("!$('png').disabled && $('detail').width>1")
        assert page.evaluate("document.body.scrollWidth <= innerWidth")
        if key=="front":
            assert page.evaluate("$('atlasMessage').textContent.startsWith(fmt(2652))")
            page.click("#closer")
            page.wait_for_function("!$('png').disabled && !$('atlasMessage').textContent.startsWith(fmt(2652))")
            page.click("#fitProjection")
            page.check("#atlasZ")
            page.wait_for_function("!$('png').disabled && $('flipZ').checked")
            page.uncheck("#atlasZ")
            with page.expect_download() as img:
                page.click("#png")
            assert img.value.suggested_filename.endswith("-front.png")
            page.keyboard.press("ArrowRight")
            assert page.inner_text("#viewTitle")=="Zprava"
        page.keyboard.press("Escape")
        page.wait_for_function("!$('png').disabled && !$('atlasGrid').hidden")
    page.click("[data-tab=single]")
    page.wait_for_function("tiles.length===1 && activePoints?.length===5202*3")
    assert page.evaluate("!!gl")== (not fallback)
    z=page.evaluate("activePoints[2]")
    page.check("#flipZ")
    assert page.evaluate("activePoints[2]")==-z
    with page.expect_download() as exported:
        page.click("#saveView")
    row=exported.value.path().read_text().split("end_header\n")[1].splitlines()[0]
    assert abs(float(row.split()[2])+z)<1e-6
    page.uncheck("#flipZ")
    assert page.evaluate("activePoints[2]")==z
    page.click("[data-tab=compare]")
    page.wait_for_function("tiles.length===4")
    assert page.evaluate("tiles.every(t=>t.layers[0][0].length===2601*3)")
    page.click("[data-tab=density]")
    page.wait_for_function("document.getElementById('legend').textContent.includes('Hustota')")
    page.click("[data-tab=merge]")
    page.click("#pairMode")
    page.select_option("#secondary",value=page.evaluate("scans.find(s=>s.id!==A.scan.id).id"))
    page.wait_for_function("registered?.length===5202*3")
    page.click("#match")
    def select(index):
        x,y=page.evaluate("""i=>{
          const t=tiles[0],p=t.layers[0][0].slice(i,i+3);
          return [(t.ox+t.k*dot(t.axes[0],...p))/dpr,(t.oy-t.k*dot(t.axes[1],...p))/dpr];
        }""",index)
        page.locator("#drawing").click(position={"x":x,"y":y})
    for i in [1800,1800,11340,11340]:
        select(i)
    assert page.evaluate("match===null && Math.abs(Math.abs(params().z)-.05)<.001")
    with page.expect_download() as exported:
        page.click("#save")
    assert "element vertex 10404" in exported.value.path().read_text()
    page.click("[data-tab=single]")
    page.click("#measure")
    select(1800)
    select(11340)
    assert "mm" in page.inner_text("#result")
    page.click("#alignWalls")
    page.click("#clear")
    page.click("#reset")
    with page.expect_download() as image:
        page.click("#png")
    assert image.value.path().read_bytes().startswith(b"\x89PNG")
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    # Local, ordered PLY from two opposing sweeps with no saved metadata.
    import math
    pts=[(math.cos(i*.1),math.sin(i*.1),.7) for i in [*range(21),*range(19,-1,-1)]]
    ply="ply\nformat ascii 1.0\nelement vertex 41\nproperty float x\nproperty float y\nproperty float z\nend_header\n"
    ply+="".join(f"{x} {y} {z}\n" for x,y,z in pts)
    page.set_input_files("#file",dict(name="raw.ply",mimeType="application/octet-stream",buffer=ply.encode()))
    page.wait_for_function("activePoints?.length===41*3")
    page.select_option("#filter","outdoor")
    page.wait_for_function("activePoints?.length===20*3")
    page.check("#flipZ")
    assert abs(page.evaluate("activePoints[2]")+.7)<1e-6
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    page.click("[data-tab=overview]")
    page.wait_for_function("!$('png').disabled && $('atlasCount').textContent==='41 bodů'")
    page.click("#stop")
    page.wait_for_function("document.getElementById('state').textContent.includes('STOP')||document.getElementById('state').textContent==='Zastaveno'")
    assert not errors,errors
    page.close()


def main():
    with tempfile.TemporaryDirectory() as root:
        ctrl=fixture(Path(root))
        with ThreadingHTTPServer(("127.0.0.1",0),handler(ctrl)) as srv:
            Thread(target=srv.serve_forever,daemon=True).start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM"),
                        args=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
                    for fallback in (False,True):
                        ctrl.state="complete"
                        exercise(browser,"http://127.0.0.1:"+str(srv.server_port),fallback)
                    browser.close()
            finally:
                srv.shutdown()
    print("PASS: desktop WebGL, mobile Canvas, gallery, six full views, zoom, keyboard, filters, density, pairing, distances, PLY, PNG, STOP")


if __name__=="__main__":
    main()
