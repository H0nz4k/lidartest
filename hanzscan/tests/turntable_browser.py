"""Real mobile browser and local HTTP controller using only simulated GPIO."""
import os
import tempfile
import threading
from playwright.sync_api import sync_playwright
from test_rpi_scan_server import ThreadingHTTPServer, handler
from test_turntable import simulator
from test_dma import dma_simulator


def check_filter_help(page):
    field=page.locator("#voxel")
    assert "interiéry" in field.get_attribute("title")
    if page.evaluate('CSS.supports("selector(::picker(select)) and (appearance:base-select)")'):
        field.evaluate("e=>e.scrollIntoView({block:'center'})")
        field.click()
        for value,keyword in [("outdoor5","Detail"),("outdoor","odrazy"),("3","nářadí"),("5","interiéry"),
                              ("10","půdorysy"),("20","mapa")]:
            option=field.locator(f'option[value="{value}"]')
            option.hover()
            assert option.evaluate("""(e,word)=>e.matches(':hover') &&
                getComputedStyle(e,'::after').content.includes(word) &&
                e.getBoundingClientRect().right<=innerWidth""",keyword)
            assert field.input_value()=="5"
        page.keyboard.press("Escape")
    assert field.input_value()=="5"
    assert page.evaluate("state.pulses===0 && state.state==='idle'")


def check(browser, base):
    errors=[]
    page=browser.new_page(viewport={"width":360,"height":800})
    page.set_default_timeout(10000)
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("dialog",lambda d: d.accept())
    page.goto(base)
    page.wait_for_selector("#drive")
    assert page.input_value("#drive")=="turn"
    assert page.is_checked("#mirrorY")
    assert page.is_checked("#background")
    assert page.is_checked("#flipZ")
    page.set_viewport_size({"width":1366,"height":800})
    check_filter_help(page)
    page.set_viewport_size({"width":320,"height":700})
    check_filter_help(page)
    page.set_viewport_size({"width":360,"height":800})
    assert page.is_disabled("#arc") and page.input_value("#arc")=="360"
    assert page.input_value("#passes")=="1" and not page.is_checked("#hd")
    assert [page.input_value("#"+k) for k in ("minpps","maxpps","ramp")]==["100","350","800"]
    assert page.get_attribute("#test360","aria-pressed")=="true"
    for name,n,base in (("quick",3,0),("bridge",4,0),("shop",6,100),("fine",12,50),("balanced",20,100),("test",1,0)):
        page.click("#"+name+"360")
        assert page.input_value("#passes")==str(n)
        assert page.is_checked("#hd")==bool(base)
        assert page.get_attribute("#"+name+"360","aria-pressed")=="true"
        assert page.evaluate("state.pulses===0 && state.state==='idle'")
        if base:
            assert page.input_value("#hdspeed")==str(base)
            assert str(int(base*1.06)) in page.inner_text("#hdinfo")
    assert page.is_checked("#background")
    page.uncheck("#background")
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    page.click(".tuning summary")
    for width in [320,360,390,768,1366]:
        page.set_viewport_size({"width":width,"height":800})
        assert page.evaluate("document.body.scrollWidth <= innerWidth")
        assert page.evaluate("""[...document.querySelectorAll('.adjust button')].every(b=>
              b.offsetWidth>=44 && b.offsetHeight>=44)""")
    page.click("#bridge360")
    assert page.get_attribute("#bridge360","aria-pressed")=="true"
    page.click("#minpps-more")
    assert page.get_attribute("#bridge360","aria-pressed")=="false"
    page.fill("#passes","1")
    assert page.input_value("#minpps")=="110"
    page.click("#minpps-less")
    page.press("#maxpps","Shift+ArrowUp")
    assert page.input_value("#maxpps")=="450"
    page.hover("#maxpps")
    page.mouse.wheel(0,120)
    page.wait_for_timeout(100)
    assert page.input_value("#maxpps")=="450"
    page.fill("#ramp","100000")
    assert page.is_disabled("#ramp-more")
    page.check("#hd")
    page.click("#smooth")
    assert not page.is_checked("#hd")
    assert [page.input_value("#"+k) for k in ("minpps","maxpps","ramp")]==["100","350","800"]
    assert page.is_disabled("#hdspeed-more") and page.is_disabled("#arc-less")
    page.click("#theta-more")
    assert page.input_value("#theta")=="103.1"
    page.click("#theta-less")
    assert page.is_disabled("#passes-less")
    page.click("#passes-more")
    assert page.input_value("#passes")=="2"
    page.set_viewport_size({"width":360,"height":800})
    page.click(".tuning summary")
    page.select_option("#drive","sweep")
    assert page.is_hidden("#turnProfiles")
    assert page.input_value("#arc")=="180" and page.is_enabled("#arc")
    page.select_option("#drive","turn")
    assert not page.is_checked("#background")
    page.select_option("#sweepdir","left")
    page.select_option("#voxel","outdoor")
    assert page.is_checked("#flipZ")
    page.click("#start")
    assert "alespoň 2" in page.inner_text("#error")
    assert page.is_disabled("#test360")
    for profile,voxel in (("indoor360","3"),("outdoor360","outdoor")):
        page.click("#"+profile)
        assert page.input_value("#passes")=="50" and page.is_checked("#hd")
        assert page.input_value("#hdspeed")=="50" and page.input_value("#voxel")==voxel
        assert page.is_visible("#outdoorNote")==(voxel=="outdoor")
        hint=page.get_attribute("#voxel","title")
        assert ("odrazy" if voxel=="outdoor" else "nářadí") in hint
        assert page.text_content("#voxelHint")==hint
        assert page.get_attribute("#"+profile,"aria-pressed")=="true"
        assert page.locator('#turnProfiles [aria-pressed="true"]').count()==1
        assert page.is_checked("#flipZ") and not page.is_checked("#background")
        assert page.input_value("#theta")=="103" and page.input_value("#sweepdir")=="left"
        assert page.evaluate("state.state==='idle' && state.pulses===0")
    page.select_option("#voxel","5")
    assert page.locator('#turnProfiles [aria-pressed="true"]').count()==0
    page.select_option("#voxel","outdoor")
    for profile,turns,base,voxel in (("woodTest360",6,50,"outdoor5"),("wood360",24,50,"outdoor5"),
                                    ("tree360",18,75,"outdoor"),("garden360",12,100,"outdoor")):
        page.click("#"+profile)
        assert page.is_visible("#sceneHint") and page.is_checked("#hd")
        assert page.input_value("#passes")==str(turns) and page.input_value("#hdspeed")==str(base)
        assert page.input_value("#voxel")==voxel and page.input_value("#ramp")=="800"
        assert page.input_value("#sweepdir")=="left" and page.input_value("#theta")=="103"
        assert not page.is_checked("#background") and page.is_checked("#flipZ")
        assert page.get_attribute("#"+profile,"aria-pressed")=="true"
        assert page.locator('#turnProfiles [aria-pressed="true"]').count()==1
        assert page.evaluate("state.state==='idle' && state.pulses===0")
    page.click("#passes-more")
    assert page.is_hidden("#sceneHint")
    page.click("#balanced360")
    assert page.input_value("#passes")=="20" and page.input_value("#hdspeed")=="100"
    assert page.input_value("#voxel")=="outdoor" and page.input_value("#ramp")=="800"
    assert page.input_value("#sweepdir")=="left" and page.is_checked("#flipZ")
    assert page.is_checked("#mirrorY")
    page.uncheck("#flipZ")
    page.click("#shop360")
    assert page.input_value("#sweepdir")=="left"
    assert page.input_value("#voxel")=="outdoor" and not page.is_checked("#flipZ")
    page.fill("#passes","10")
    assert page.get_attribute("#shop360","aria-pressed")=="false"
    page.fill("#hdspeed","200")
    page.click(".tuning summary")
    page.fill("#ramp","70")
    page.check("#background")
    page.click("#start")
    page.wait_for_function("state?.state==='running' && state.pulses>15")
    page.reload()
    page.wait_for_function("state?.state==='running' && state.pulses>200")
    assert page.evaluate("""state.turn_level.turn>=1 && state.turn_level.current.length===72 &&
        document.getElementById('dialPointer').getAttribute('opacity')==='1'""")
    assert page.input_value("#passes")=="10"
    assert page.input_value("#ramp")=="70"
    assert page.input_value("#voxel")=="outdoor" and not page.is_checked("#flipZ")
    assert page.input_value("#sweepdir")=="left"
    assert page.is_disabled("#mirrorY") and page.is_checked("#mirrorY")
    assert page.evaluate("state.sweep.mirror_y && state.mirror_y")
    assert page.is_disabled("#drive") and page.is_checked("#background")
    assert page.is_enabled("#stop")
    assert page.is_disabled("#indoor360") and page.is_disabled("#outdoor360")
    assert page.is_disabled("#bridge360")
    assert page.locator('#turnProfiles button:enabled').count()==0
    assert page.is_disabled("#quick360") and page.is_disabled("#shop360")
    assert page.is_disabled("#passes-more") and page.is_disabled("#smooth")
    page.click("#stop")
    page.wait_for_function("state?.state==='stopped'")
    assert not errors,errors
    page.close()


def run(factory):
    with tempfile.TemporaryDirectory() as root:
        ctrl=factory(root)
        with ThreadingHTTPServer(("127.0.0.1",0),handler(ctrl)) as srv:
            threading.Thread(target=srv.serve_forever,daemon=True).start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
                    check(browser,"http://127.0.0.1:"+str(srv.server_port))
                    browser.close()
            finally:
                ctrl.shutdown()
                srv.shutdown()
    print(factory.__name__, "PASS: mobile selection, START, detached reload, progress and STOP")


if __name__=="__main__":
    run(simulator)
    run(dma_simulator)
