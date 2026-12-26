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
    browser.close()
    print('PASS: EDL strength, depth edges and original render')
