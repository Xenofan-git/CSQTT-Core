"""Static exact-panel browser fixture: layout is tested, no backend calls are made."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

before = Path(sys.argv[1]).read_text()
after = Path(sys.argv[2]).read_text()
def fixture(page, html):
    def handle(route):
        if route.request.url == "http://csqtt-layout.test/":
            route.fulfill(status=200,content_type="text/html; charset=utf-8",body=html)
        else:
            route.fulfill(status=200,content_type="application/json",body="{}")
    page.route("http://csqtt-layout.test/**",handle)
    page.goto("http://csqtt-layout.test/",wait_until="domcontentloaded")
    page.wait_for_timeout(350)
    page.evaluate("""() => {
        document.querySelectorAll('.toast').forEach(x=>x.remove());
        document.getElementById('connState').textContent='Отключено';
        document.getElementById('healthSummary').textContent='Клиент остановлен';
        document.getElementById('healthDot').classList.add('bad');
        document.getElementById('healthProcess').textContent='Остановлен';
        document.getElementById('healthSocks').textContent='Не слушает';
        document.getElementById('healthSingBox').textContent='Работает';
        document.getElementById('apiStatus').textContent='API онлайн';
    }""")
    page.wait_for_timeout(100)

def rects(page):
    return page.evaluate("""() => {
      const n=document.querySelector('.sidebar-stack>.tabs'),h=document.getElementById('coreHealthCard'),
            p=document.querySelector('#page-connect .connect-hero');
      const r=e=>{const b=e.getBoundingClientRect();return {top:b.top,bottom:b.bottom,left:b.left,right:b.right,width:b.width,height:b.height}};
      return {nav:r(n),health:r(h),hero:r(p),power:r(document.getElementById("power")),state:r(document.getElementById("connState")),clientHeight:h.clientHeight,scrollHeight:h.scrollHeight,
        pageWidth:document.documentElement.scrollWidth, viewport:innerWidth, property:document.getElementById('page-connect').style.getPropertyValue('--csqtt-health-menu-height')};
    }""")
def assert_aligned(page,w,h):
    r=rects(page)
    assert abs(r['nav']['top']-r['health']['top'])<1.1,(w,h,r)
    assert abs(r['nav']['bottom']-r['health']['bottom'])<1.1,(w,h,r)
    assert r['health']['right']<=w+1 and r['health']['left']>=r['nav']['right'],(w,h,r)
    if h>430:
        power=r['power']; nav=r['nav']; health=r['health']
        assert abs((power['left']+power['right'])/2-(nav['right']+health['left'])/2)<1.1,(w,h,r)
        assert abs((power['top']+power['bottom'])/2-(nav['top']+nav['bottom'])/2)<1.1,(w,h,r)
        assert r['state']['top']>=power['bottom'],(w,h,r)
    if w>=1280 and h>=720: assert r["scrollHeight"]<=r["clientHeight"]+1,(w,h,r)
    print(f"{w}x{h}: top={r['health']['top']:.1f}, bottom={r['health']['bottom']:.1f}, nav_height={r['nav']['height']:.1f}, card_content={r['scrollHeight']}/{r['clientHeight']}, card_scroll={r['scrollHeight']>r['clientHeight']}")
    return r
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,args=["--no-sandbox"])
    for w,h in [(1536,1000),(1440,900),(1280,720),(1024,768),(1024,520)]:
        page=browser.new_page(viewport={"width":w,"height":h},device_scale_factor=1)
        fixture(page,after)
        r=assert_aligned(page,w,h)
        if (w,h)==(1536,1000):page.screenshot(path="health-layout-desktop.png")
        page.evaluate("document.documentElement.dataset.theme='dark'")
        page.wait_for_timeout(100)
        assert_aligned(page,w,h)
        if (w,h)==(1440,900):page.screenshot(path="health-layout-dark.png")
        page.close()
    for w,h in [(390,844),(360,800),(800,900)]:
        pages=[browser.new_page(viewport={"width":w,"height":h},device_scale_factor=1) for _ in range(2)]
        for p,html in zip(pages,(before,after)): fixture(p,html)
        a,b=map(rects,pages)
        for key in ("nav","health","hero","power","state"):
            assert a[key]==b[key],(w,h,key,a,b)
        assert not b["property"],b
        print(f"{w}x{h}: mobile/tablet geometry unchanged")
        for p in pages:p.close()
    page=browser.new_page(viewport={"width":1440,"height":900})
    fixture(page,after)
    for w,h in [(1100,600),(390,844),(1440,900)]:
        page.set_viewport_size({"width":w,"height":h});page.wait_for_timeout(150)
        if w>=1024:assert_aligned(page,w,h)
        else: assert not rects(page)["property"]
    page.close();browser.close()
print("LAYOUT_PASS")
