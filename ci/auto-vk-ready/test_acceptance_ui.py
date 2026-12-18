"""Exercise the actual card and both save buttons with a no-provider UI fixture."""
import os,pathlib,sys,urllib.parse
from playwright.sync_api import sync_playwright,expect
html=pathlib.Path(sys.argv[1]).read_text()
out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
for width in (360,390,1280):
 with sync_playwright() as pw:
  exe=os.getenv("CHROMIUM_PATH")
  b=pw.chromium.launch(headless=True,**({"executable_path":exe} if exe else {}))
  c=b.new_context(viewport={"width":width,"height":940})
  p=c.new_page();errors=[];external=[];starts=[];saves=[];mut=[]
  c.on("page",lambda pg:pg.on("pageerror",lambda e:errors.append(str(e))))
  p.on("pageerror",lambda e:errors.append(str(e)))
  state=dict(active=1,settings={"authMode":"manual"},configured=False,legacy=True,mismatch=False,flow="success")
  slots={1:"unconfigured",2:"unconfigured"}
  labels={"unconfigured":"Приложение не настроено","configured":"Вход не выполнен","permission-unverified":"Вход подтверждён; Calls API не подтверждён","expired":"Токен истёк","error":"Ошибка входа"}
  def route(r):
   u=urllib.parse.urlsplit(r.request.url)
   q=urllib.parse.parse_qs(u.query)
   if u.hostname!="csqtt-vk.test":external.append(u.hostname);return r.abort()
   if u.path=="/":return r.fulfill(content_type="text/html; charset=utf-8",body=html)
   if u.path=="/api/settings":
    if r.request.method=="POST":
     state["settings"]=r.request.post_data_json;saves.append(state["settings"]["authMode"])
     return r.fulfill(json={"ok":True})
    return r.fulfill(json=state["settings"])
   if u.path=="/api/vk/browser/accounts":
    if r.request.method=="POST":state["active"]=r.request.post_data_json["slot"]
    return r.fulfill(json={"active":state["active"],"second":True,"tokenAction":False,"accounts":[{"slot":1},{"slot":2}]})
   if u.path=="/api/vk/state":return r.fulfill(json={"hasToken":state["legacy"]})
   if u.path in ("/api/vk/auto-config","/api/vk/auto-refresh"):
    slot=state["active"]
    if r.request.method=="POST":
     assert q=={"account":[str(slot)]}
     mut.append((u.path,slot))
     if u.path.endswith("auto-refresh"):slots[slot]="permission-unverified"
     elif r.request.post_data_json.get("remove"):slots[slot]="configured"
     else:
      state["configured"]=True
      slots.update({1:"configured",2:"configured"})
    if state["mismatch"]:slot=3-slot
    stage=slots[slot];ready=state["configured"]
    return r.fulfill(json={"clientId":"123456" if ready else "","origin":"https://panel.test" if ready else "",
     "redirectURI":"https://panel.test/api/vk/auto/callback" if ready else "",
     "account":slot,"stage":stage,"canAuthorize":ready,"canRefresh":stage=="expired",
     "hasLocalToken":stage in ("permission-unverified","expired"),"reason":labels[stage]})
   if u.path=="/api/vk/browser/start":
    starts.append(q)
    if q["account"]!=[str(state["active"])]:return r.fulfill(status=409,json={"error":"Аккаунт изменился"})
    return r.fulfill(json={"id":"local-browser-fixture"})
   if u.path=="/api/vk/browser/status":
    if state["flow"]=="success":
     slots[state["active"]]="permission-unverified"
     return r.fulfill(json={"state":"success","action":"auto-authorize","message":"Вход подтверждён"})
    slots[state["active"]]="error"
    return r.fulfill(json={"state":"error","action":"auto-authorize","message":"Ошибка входа"})
   if u.path in ("/api/vk/browser/manual-copy","/api/vk/import","/api/vk/delete"):
    errors.append("unexpected legacy token operation")
    return r.abort()
   return r.fulfill(json={})
  c.route("**/*",route)
  def tunnel():
   p.locator('.tabs button[data-page="settings"]').click()
  p.goto("https://csqtt-vk.test/")
  tunnel()
  mode=p.locator("#authMode")
  mode.select_option("autoVk")
  card=p.locator('#vkAccountCards [data-active="true"]')
  get=card.get_by_role("button",name="Получить токен")
  cfg=p.locator("#autoVkConfigStatus")
  expect(cfg).to_contain_text("Приложение не настроено")
  get.click()
  expect(p.locator("#autoVkClientId")).to_be_focused()
  assert not starts and len(c.pages)==1
  # Old credentials do not satisfy the new badge or obstruct local settings.
  p.locator("#saveVkSettings").click()
  expect(p.locator("#vkBadge")).to_contain_text("Приложение не настроено")
  assert saves==["autoVk"]
  state["legacy"]=False
  p.locator("#autoVkClientId").fill("123456")
  p.locator("#autoVkOrigin").fill("https://panel.test")
  p.locator("#autoVkSaveApp").click()
  expect(cfg).to_contain_text("Вход не выполнен")
  for slot in (1,2):
   if slot==2:
    p.locator('#vkAccountCards [data-active="false"]').get_by_role("button",name="Выбрать аккаунт").click()
    expect(card).to_contain_text("Аккаунт 2")
    expect(card).to_contain_text("Вход не выполнен")
   get.click()
   expect(cfg).to_contain_text("Вход подтверждён")
   expect(p.locator("#vkBrowserOverlay")).to_be_hidden()
   expect(p.locator("#vkManualResultField")).to_be_hidden()
   assert starts[-1]=={"source":["autoVk"],"action":["auto-authorize"],"account":[str(slot)]}
   assert len(c.pages)==1
   expect(card).to_contain_text("Calls API не подтверждён")
   expect(p.locator("#vkBadge")).to_contain_text("Calls API не подтверждён")
   for selector in ("#saveVkSettings","#saveSettings"):
    with p.expect_response(lambda r:r.url.endswith("/api/settings") and r.request.method=="POST"):
     p.locator(selector).click()
   p.reload();tunnel()
   expect(mode).to_have_value("autoVk");expect(card).to_contain_text(f"Аккаунт {slot}")
   expect(cfg).to_contain_text("Вход подтверждён")
  state["mismatch"]=True
  get.click()
  expect(card).to_contain_text("Статус входа не подтверждён")
  assert len(starts)==2
  state["mismatch"]=False
  slots[2]="expired";p.locator("#autoVkCheckApp").click()
  expect(cfg).to_contain_text("Токен истёк")
  expect(card).to_contain_text("Токен истёк")
  p.locator("#autoVkRefresh").click();expect(cfg).to_contain_text("Вход подтверждён")
  assert mut[-1]==("/api/vk/auto-refresh",2)
  p.once("dialog",lambda d:d.accept())
  p.locator("#autoVkForget").click();expect(cfg).to_contain_text("Вход не выполнен")
  assert mut[-1]==("/api/vk/auto-config",2) and slots[1]=="permission-unverified"
  state["flow"]="error";get.click()
  expect(cfg).to_contain_text("Ошибка входа")
  p.locator("#vkRemoteClose").click()
  for theme in ("light","dark"):
   p.evaluate("t=>document.documentElement.dataset.theme=t",theme)
   cards=p.locator("#vkAccountCards")
   assert cards.evaluate("e=>e.scrollWidth<=e.clientWidth+1")
   cards.screenshot(path=str(out/f"acceptance-cards-{width}-{theme}.png"),animations="disabled")
  mode.select_option("manual")
  expect(p.locator("#manualTokenInput")).to_be_visible()
  expect(p.locator("#autoVkSettings")).to_be_hidden()
  with p.expect_popup() as pp:get.click()
  tab=pp.value
  expect(tab.get_by_text("Выдача токена недоступна:",exact=False)).to_be_visible()
  tab.close()
  assert saves==["autoVk"]*5 and not errors and not external,(saves,errors,external)
  b.close()
  print(f"PASS {width}px: both account cards, both save buttons, reload, stale slot, expiry/error, selected refresh/removal, no automatic copy, Manual popup")
