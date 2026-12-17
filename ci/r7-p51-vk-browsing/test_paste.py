"""Browser fixture: real panel markup and CSS, no VK or production API requests."""
import os,sys,pathlib
from playwright.sync_api import sync_playwright
html=pathlib.Path(sys.argv[1]).read_text()
rfb="""export default class RFB extends EventTarget {
 constructor(screen){super();const div=document.createElement('div');div.style.background='#171922';div.style.display='flex';const c=document.createElement('canvas');c.width=1024;c.height=768;c.style.margin='auto';c.style.maxWidth='100%';c.style.maxHeight='100%';div.append(c);screen.append(div);this.screen=div;this.canvas=c;setTimeout(()=>this.dispatchEvent(new Event('connect')),20)}
 set background(s){this.screen.style.background=s}
 set scaleViewport(s){this.canvas.style.width='100%';this.canvas.style.height='100%'}
 sendKey(key){(window.fixtureKeys??=[]).push(key)}
 disconnect(){}
}"""
def route(r):
    path=r.request.url.split('?',1)[0].split('csqtt-vk.test',1)[1]
    if path=='/':return r.fulfill(status=200,content_type='text/html; charset=utf-8',body=html)
    if path.endswith('/rfb.js'):return r.fulfill(status=200,content_type='application/javascript',body=rfb)
    if path.endswith('/vk/browser/accounts'):return r.fulfill(json={'active':1,'second':False,'tokenAction':False,'accounts':[{'slot':1}]})
    if path.endswith('/vk/browser/start'):return r.fulfill(json={'id':'fixture'})
    if path.endswith('/vk/browser/status'):return r.fulfill(json={'state':'ready','action':'login','message':'Готово'})
    return r.fulfill(json={})
def rects(page,selector):
    return page.locator(selector).evaluate("""e=>({box:e.getBoundingClientRect().toJSON(),buttons:[...e.querySelectorAll(':scope>button')].map(b=>({id:b.id, ...b.getBoundingClientRect().toJSON()}))})""")
def assert_grid(page,selector,n):
    r=rects(page,selector); b=r['buttons'];box=r['box']
    assert len(b)==n,(selector,r)
    for x in b:
        assert x['width']>0 and x['height']>0 and abs(x['width']-b[0]['width'])<.2 and abs(x['height']-b[0]['height'])<.2,r
        assert x['left']>=box['left']-.2 and x['right']<=box['right']+.2,r
    assert all(abs(x['top']-b[0]['top'])<.2 for x in b[:3]),r
    assert all(abs(x['top']-b[3]['top'])<.2 for x in b[3:]),r
    assert b[3]['top']>=b[0]['bottom'],r
    if n==5:assert abs((b[3]['left']+b[4]['right'])/2-(box['left']+box['right'])/2)<.3,r
    print(selector,n,'buttons',round(b[0]['width'],1),'x',round(b[0]['height'],1),flush=True)
with sync_playwright() as pw:
    executable=os.getenv('CHROMIUM_PATH')
    browser=pw.chromium.launch(headless=True,args=['--no-sandbox'],**({'executable_path':executable} if executable else {}))
    for w,h in [(1536,1000),(1280,720),(1024,768),(390,844),(360,640)]:
        page=browser.new_page(viewport={'width':w,'height':h})
        page.route('http://csqtt-vk.test/**',route)
        page.goto('http://csqtt-vk.test/',wait_until='domcontentloaded')
        page.evaluate("""() => {document.querySelectorAll('.page.active').forEach(e=>e.classList.remove('active'));document.getElementById('page-settings').classList.add('active');document.getElementById('manualTokenBlock').classList.remove('hidden')}""")
        page.wait_for_timeout(120)
        # Re-show the manual group after the stub refresh; state change is presentation-only.
        page.locator('#manualTokenBlock').evaluate("e=>e.classList.remove('hidden')")
        assert_grid(page,'#page-settings .manual-actions',5)
        assert_grid(page,'#page-settings .tunnel-session-actions',6)
        page.locator('#vkAccountCards button[data-vk-account-action=login]').click()
        page.locator('#vkRemoteScreen>div>canvas').wait_for()
        page.wait_for_timeout(200)
        page.locator('#vkPaste').wait_for()
        page.evaluate("Object.defineProperty(navigator,'clipboard',{value:{readText:async()=> 'AbЯ9'}})")
        page.locator('#vkPaste').click()
        page.wait_for_function("window.fixtureKeys?.length===4")
        assert page.evaluate('window.fixtureKeys')==[65,98,0x0100042f,57]
        # Escape while browsing does not dismiss the whole panel.
        page.locator('#vkPaste').press('Escape')
        assert page.locator('#vkBrowserOverlay').is_visible()
        for theme in ['light','dark']:
            page.evaluate("theme=>document.documentElement.dataset.theme=theme",theme)
            d=page.locator('#vkRemoteScreen').evaluate("""s=>{const c=s.firstElementChild,b=c.getBoundingClientRect(),r=s.getBoundingClientRect();return {w:b.width,h:b.height,left:b.left,top:b.top,right:b.right,bottom:b.bottom,slot:r.toJSON(),bg:getComputedStyle(s).backgroundColor,inner:getComputedStyle(c).backgroundColor}}""")
            assert abs(d['w']/d['h']-4/3)<.01,(w,h,d)
            assert d['bg']=='rgba(0, 0, 0, 0)' and d['inner']=='rgba(0, 0, 0, 0)',d
            assert d['left']>=d['slot']['left']-.5 and d['right']<=d['slot']['right']+.5 and d['top']>=d['slot']['top']-.5 and d['bottom']<=d['slot']['bottom']+.5,d
            assert abs((d['left']+d['right'])/2-(d['slot']['left']+d['slot']['right'])/2)<.5,d
            print(f'{w}x{h} {theme}: fitted {d["w"]:.1f}x{d["h"]:.1f}, transparent letterbox')
        page.locator('#vkRemoteClose').click()
        page.close()
    browser.close()
print('VK_WINDOW_LAYOUT_PASS')
