"""Browser acceptance of the exact assembled panel, with no external requests."""
import os,pathlib,sys,urllib.parse
from playwright.sync_api import sync_playwright
html=pathlib.Path(sys.argv[1]).read_text()
dist=pathlib.Path(sys.argv[2]);dist.mkdir(parents=True,exist_ok=True)
for width in (360,390,1280):
 with sync_playwright() as pw:
  executable=os.getenv("CHROMIUM_PATH")
  b=pw.chromium.launch(headless=True,**({"executable_path":executable} if executable else {}))
  c=b.new_context(viewport={"width":width,"height":940})
  errors=[];blocked=[];requests=[]
  page=c.new_page();page.on("pageerror",lambda e: errors.append(str(e)))
  state={"clientId":"","origin":"","redirectURI":"","stage":"unconfigured","reason":"Приложение не настроено","account":1,"canAuthorize":False}
  def route(r):
   u=urllib.parse.urlsplit(r.request.url)
   if u.hostname!="csqtt-vk.test": blocked.append(u.hostname);return r.abort()
   if u.path=="/": return r.fulfill(content_type="text/html; charset=utf-8",body=html)
   if u.path=="/api/vk/browser/accounts":
    return r.fulfill(json={"active":1,"second":False,"tokenAction":False,"accounts":[{"slot":1}]})
   if u.path=="/api/vk/auto-config":
    if r.request.method=="POST":
     d=r.request.post_data_json;requests.append(d)
     assert urllib.parse.parse_qs(u.query)=={"account":["1"]}
     state.update(d,stage="configured",redirectURI=d["origin"]+"/api/vk/auto/callback",canAuthorize=True,reason="Настройки проверены локально")
    return r.fulfill(json=state)
   if u.path=="/api/vk/browser/start":
    q=urllib.parse.parse_qs(u.query)
    requests.append(q)
    return r.fulfill(json={"id":"synthetic-browser"})
   if u.path=="/api/vk/browser/status":
    state.update(stage="permission-unverified",reason="Вход подтверждён; Calls API не подтверждён.",hasLocalToken=True)
    return r.fulfill(json={"state":"success","action":"auto-authorize","message":"Вход подтверждён"})
   return r.fulfill(json={})
  c.route("**/*",route)
  page.goto("https://csqtt-vk.test/")
  page.locator('.tabs button[data-page="settings"]').click()
  page.locator("#authMode").select_option("manual")
  assert page.locator("#autoVkSettings").is_hidden()
  assert page.locator("#manualTokenInput").is_visible()
  page.locator("#authMode").select_option("autoVk")
  page.wait_for_function("!document.getElementById('autoVkSaveApp').disabled")
  assert page.locator("#autoVkAuthorize").is_disabled()
  assert "Приложение не настроено" in page.locator("#autoVkConfigStatus").inner_text()
  page.locator("#autoVkClientId").fill("invalid");page.locator("#autoVkSaveApp").click()
  assert not requests
  page.locator("#autoVkClientId").fill("123456");page.locator("#autoVkOrigin").fill("https://panel.test")
  page.locator("#autoVkSaveApp").click()
  page.wait_for_function("!document.getElementById('autoVkAuthorize').disabled")
  assert page.locator("#autoVkRedirectURI").input_value()=="https://panel.test/api/vk/auto/callback"
  assert "локально" in page.locator("#autoVkConfigStatus").inner_text()
  page.locator("#autoVkCheckApp").click()
  assert len(requests)==1
  page.wait_for_function("!document.getElementById('autoVkAuthorize').disabled")
  for theme in ("light","dark"):
   page.evaluate("theme=>document.documentElement.dataset.theme=theme",theme)
   assert page.locator("#autoVkSettings").bounding_box()["width"] <= width
   assert page.locator("#autoVkSettings").evaluate("e=>e.scrollWidth<=e.clientWidth+1")
   dims=[page.locator(x).bounding_box() for x in ("#autoVkSaveApp","#autoVkCheckApp")]
   assert abs(dims[0]["width"]-dims[1]["width"])<=1 and abs(dims[0]["height"]-dims[1]["height"])<=1,dims
   page.locator("#autoVkSettings").screenshot(path=str(dist/f"auto-vk-{width}-{theme}.png"),animations="disabled")
  page.locator("#autoVkAuthorize").click()
  page.wait_for_function("document.getElementById('autoVkConfigStatus').textContent.includes('Вход подтверждён')")
  assert requests[-1]=={"source":["autoVk"],"action":["auto-authorize"],"account":["1"]}
  assert page.locator("#vkManualResultField").is_hidden()
  assert "не подтверждено" in page.locator("#autoVkSettings").inner_text()
  assert not errors,errors
  b.close()
  print(f"PASS {width}px: configuration, synthetic authorization, redaction, fail-closed status; external network blocked by fixture")
