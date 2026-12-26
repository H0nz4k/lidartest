"""Optional WebGL smoke test. Run with Playwright and Chromium, no HUB2 needed."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

html = (Path(__file__).parent / 'potree/detail.html').read_text().replace(
    'SCAN_IDENTIFIER', '20260101T000000Z-00000001')
# Two adjacent planes separated by a 20 cm depth step.
points = [f'{x/100} {0 if x<0 else .2} {z/100}' for x in range(-50,51) for z in range(-40,41)]
ply = f"""ply
format ascii 1.0
element vertex {len(points)}
property float x
property float y
property float z
end_header
""" + '\n'.join(points)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),
        args=['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader'])
    page = browser.new_page(viewport={'width':960,'height':720})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    def reply(route):
        if route.request.url.endswith('scan.ply'):
            route.fulfill(body=ply)
        elif route.request.url.endswith('metadata.json'):
            route.fulfill(json={})
        else:
            route.fulfill(body=html,content_type='text/html')
    page.route('**/*',reply)
    stored=[]
    def fits(route):
        req=route.request.post_data_json
        if req['op']=='save':
            stored.insert(0,dict(req['fit'],saved=1,version=len(stored)+1))
        route.fulfill(json={'items':stored})
    page.route('**/lidar/zahrada/fits',fits)
    page.on('dialog',lambda dialog:dialog.accept('Test'))
    page.goto('http://localhost/studio')
    page.locator('#wait').wait_for(state='hidden',timeout=8000)
    page.get_by_text('Zepředu',exact=True).click()
    result = page.evaluate("""() => {
      const canvas=document.querySelector('canvas'), gl=canvas.getContext('webgl2');
      const edl=document.querySelector('#edl'),power=document.querySelector('#power');
      function sample(value) {
        power.value=value;power.dispatchEvent(new Event('input'));
        const buf=new Uint8Array(canvas.width*4);
        gl.readPixels(0,canvas.height>>1,canvas.width,1,gl.RGBA,gl.UNSIGNED_BYTE,buf);
        return buf.reduce((sum,c)=>sum+c,0)
      }
      const baseline=sample(100);edl.click();
      const low=sample(20),high=sample(180);edl.click();
      return [baseline,low,high,sample(100),gl.getError()]
    }""")
    baseline,low,high,restored,error = result
    assert not errors and not error, (errors,error)
    assert baseline == restored and baseline > low > high, result
    # Known 4 x 3 x 2.5 m room. Pick real vertices via the same pointer handlers.
    points = [f'{x} {y} {z}' for x,y,z in [(0,0,0),(4,0,0),(4,3,0),(0,3,0),(0,0,2.5)]]
    ply = ply.split('element vertex')[0]+'element vertex 5\nproperty float x\nproperty float y\nproperty float z\nend_header\n'+'\n'.join(points)
    page.reload()
    page.locator('#wait').wait_for(state='hidden')
    page.locator('#measure').click()
    kind = page.locator('#kind')
    def camera(text):
        page.get_by_text(text,exact=True).click()
        page.wait_for_timeout(120)
    def pick(x,y):
        r = page.locator('canvas').bounding_box()
        scale = .95*min(r['width'],r['height'])/(4*1.28)
        page.mouse.click(r['x']+r['width']/2+x*scale,r['y']+r['height']/2-y*scale)
    def check(text):
        actual = page.locator('#result').inner_text()
        assert text in actual, actual
    camera('Shora')
    pick(-2,-1.5);pick(2,1.5)
    check('5,59 m')
    kind.select_option('plane')
    pick(2,-1.5);pick(2,1.5);pick(-2,1.5)
    page.locator('#applyPlane').click()
    camera('Zepředu')
    pick(-2,-1.25);pick(-2,1.25)
    check('2,50 m')
    kind.select_option('plan')
    camera('Shora')
    for corner in [(-2,-1.5),(2,-1.5),(2,1.5),(-2,1.5)]:
        pick(*corner)
    check('12,00 m²');check('14,00 m');check('30,00 m³')
    page.locator('#clear').click()
    for corner in [(-2,-1.5),(2,1.5),(2,-1.5),(-2,1.5)]:
        pick(*corner)
    check('překřížené')
    assert not errors, errors
    print('PASS: selected points, plane, height, area, perimeter, volume and crossed edges')
    # Two passes of a synthetic surface with a known 8 mm displacement.
    def plane(dx):
        return [f'{x/20+dx} {x*z/500} {z/20}' for x in range(-10,11) for z in range(-8,9)]
    pts=plane(0)+plane(.008)
    ply=ply.split('element vertex')[0]+f'element vertex {len(pts)}\nproperty float x\nproperty float y\nproperty float z\nend_header\n'+'\n'.join(pts)
    page.route('**/metadata.json',lambda route:route.fulfill(json={'pass_counts':[len(pts)//2]*2}))
    page.reload()
    page.locator('#wait').wait_for(state='hidden')
    camera('Zepředu')
    page.locator('#local').click()
    r=page.locator('canvas').bounding_box()
    page.mouse.move(r['x']+r['width']*.38,r['y']+r['height']*.25)
    page.mouse.down()
    page.mouse.move(r['x']+r['width']*.62,r['y']+r['height']*.75)
    page.mouse.up()
    page.locator('#local').click()
    page.locator('#split').select_option('turn')
    page.locator('#solve').click()
    page.locator('#compare').wait_for(state='visible',timeout=8000)
    assert '8 mm → 0 mm' in page.locator('#quality').inner_text()
    def export():
        with page.expect_download() as file:page.locator('#export').click()
        return file.value.path().read_bytes().split(b'end_header\n')[1]
    page.locator('#before').click()
    old=export()
    page.locator('#after').click()
    new=export()
    assert len(old)==len(new)<12*len(pts)
    assert old[:len(old)//2]==new[:len(new)//2] and old!=new
    page.locator('#saveFit').click()
    page.get_by_text('Uloženo na HUB2',exact=False).wait_for(timeout=4000)
    page.reload()
    page.locator('#versions').select_option('0',timeout=8000)
    page.locator('#compare').wait_for(state='visible',timeout=4000)
    assert export()==new
    page.locator('#restore').click()
    assert old==export()
    page.locator('#local').click()
    page.locator('#undo').click()
    assert len(export())==12*len(pts)
    assert not errors,errors
    print('PASS: local ICP selection, preview, export and exact restore')
    browser.close()
    print('PASS: EDL strength, depth edges and original render')
