from pathlib import Path
from playwright.sync_api import sync_playwright
import os, json, math
root=Path(__file__).parent.resolve()
out=root/'out'
out.mkdir(exist_ok=True)
errors=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('R2_BROWSER'),headless=True,args=['--enable-unsafe-swiftshader'])
 a=b.new_page(viewport={'width':1140,'height':980})
 a.context.set_offline(True)
 a.on('pageerror',lambda e:errors.append(str(e)[:160]))
 a.on('console',lambda msg:errors.append(msg.text[:180]) if msg.type=='error' else None)
 a.goto((root/'R2.html').as_uri()+'?photo')
 a.locator('canvas').wait_for(timeout=5000)
 dimensions=json.loads(a.locator('body').get_attribute('data-dimensions'))
 spec=json.loads((root/'spec.json').read_text(encoding='utf-8'))
 for k,v in spec['previewChecksMm'].items():
  assert math.isclose(dimensions[k],v,abs_tol=.00001), (k,dimensions[k],v)
 print('Envelope (mm)', dimensions)
 for k in ('hero','front','side','rear','split','detail','inside'):
  a.locator('#'+k).dispatch_event('click')
  a.wait_for_timeout(280)
  p=out/(k+'.png')
  a.screenshot(path=str(p))
  assert p.stat().st_size>15000,k
 a.set_viewport_size({'width':475,'height':790})
 a.goto((root/'R2.html').as_uri())
 a.locator('#pause').click(timeout=4500)
 a.locator('#hide').click()
 assert '1' in a.locator('#reset').inner_text()
 a.locator('#only').click()
 assert '3' in a.locator('#reset').inner_text()
 a.locator('#reset').click()
 assert '0' in a.locator('#reset').inner_text()
 a.locator('#inside').click()
 assert '3' in a.locator('#reset').inner_text()
 a.locator('#reset').click()
 assert '0' in a.locator('#reset').inner_text()
 a.locator('#hero').click()
 a.locator('#image').click()
 a.wait_for_timeout(200)
 assert '小鱼' in a.locator('#image').inner_text()
 a.screenshot(path=str(out/'mobile.png'))
 assert not errors, errors
 b.close()
 print('OK: offline preview, 7 views, component visibility, scene selection')
