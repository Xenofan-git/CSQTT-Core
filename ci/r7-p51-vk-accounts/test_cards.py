"""Render exact panel in Chromium with synthetic account/API/WebKit fixtures."""
import os
import pathlib
import sys
import urllib.parse
from playwright.sync_api import sync_playwright

html = pathlib.Path(sys.argv[1]).read_text()
for width in (360, 390, 1280):
    with sync_playwright() as pw:
        executable = os.getenv("CHROMIUM_PATH")
        browser = pw.chromium.launch(headless=True, **({"executable_path": executable} if executable else {}))
        context = browser.new_context(viewport={"width": width, "height": 940})
        page = context.new_page()
        errs, calls = [], []
        fixture = {"active": 1, "second": False, "tokenAction": False,
                   "accounts": [{"slot": 1, "manualProfile": True, "autoProfile": False}]}
        context.on("page", lambda pg: pg.on("pageerror", lambda exc: errs.append(str(exc))))
        page.on("pageerror", lambda exc: errs.append(str(exc)))
        def route(r):
            u = urllib.parse.urlsplit(r.request.url)
            if u.path == "/":
                return r.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)
            if u.path.endswith("/vk/browser/accounts"):
                if r.request.method == "POST":
                    b = r.request.post_data_json
                    fixture["active"] = b["slot"]
                    if b["add"] and not fixture["second"]:
                        fixture["second"] = True
                        fixture["accounts"].append({"slot": 2, "manualProfile": False, "autoProfile": False})
                return r.fulfill(json=fixture)
            if u.path.endswith("/vk/auto-config"):
                return r.fulfill(json={"account":fixture["active"],"clientId":"","stage":"unconfigured","reason":"Приложение не настроено"})
            if u.path.endswith("/vk/browser/start"):
                q = urllib.parse.parse_qs(u.query)
                calls.append(q)
                if q.get("action") == ["token"]:
                    return r.fulfill(json={"id":"synthetic-session"})
                return r.fulfill(status=409,json={"error":"Синтетическое окно"})
            if u.path.endswith("/vk/browser/status"):
                return r.fulfill(json={"state":"success","action":"token","manualCopyReady":True})
            if u.path.endswith("/vk/browser/manual-copy"):
                assert r.request.method == "POST"
                return r.fulfill(json={"value":"synthetic-vk-token-for-tests-only"})
            assert not u.path.endswith(("/vk/manual/save","/vk/import"))
            return r.fulfill(json={})
        context.route("https://csqtt-vk.test/**", route)
        page.goto("https://csqtt-vk.test/", wait_until="domcontentloaded")
        page.locator('.tabs button[data-page="settings"]').click()
        cards = page.locator("#vkAccountCards .vk-account")
        cards.nth(1).get_by_text("Добавить аккаунт").wait_for()
        assert "Профиль сохранён" in cards.nth(0).inner_text()
        assert page.locator("#vkLogin,#manualVkLogin,#vkGetToken,#manualVkGetToken").count()==0
        get_token=cards.nth(0).get_by_text("Получить токен")
        assert get_token.is_enabled()
        with page.expect_popup() as opened:
            get_token.click()
        tab = opened.value
        tab.get_by_text("Выдача токена недоступна:", exact=False).wait_for()
        assert tab.evaluate("window.opener === null")
        assert tab.locator("#vkManualResultField").is_hidden()
        tab.close()
        assert not calls and not page.locator("#vkBrowserOverlay").is_visible()
        page.locator("#authMode").select_option("autoVk")
        get_token.click()
        page.wait_for_function("document.activeElement.id === 'autoVkClientId'")
        assert len(context.pages)==1 and not calls
        page.locator("#toggleVkImport").click()
        assert page.locator("#vkTokenInput").is_visible()
        direct = context.new_page()
        direct.goto("https://csqtt-vk.test/#vk-token-copy")
        direct.get_by_text("Откройте эту вкладку кнопкой", exact=False).wait_for()
        assert not calls
        direct.close()
        page.locator("#authMode").select_option("manual")
        with page.expect_response(lambda r: "/vk/browser/start?" in r.url):
            cards.nth(1).get_by_text("Добавить аккаунт").click()
        page.wait_for_function("document.getElementById('vkRemoteTitle').textContent.includes('Аккаунт 2')")
        assert calls == [{"source": ["manual"], "action": ["login"], "account": ["2"]}], calls
        page.locator("#vkRemoteClose").click()
        cards.nth(0).get_by_text("Выбрать аккаунт").click()
        page.wait_for_function("document.querySelector('.vk-account').dataset.active==='true'")
        fixture["tokenAction"]=True
        with page.expect_popup() as opened:
            get_token.click()
        tab=opened.value
        tab.get_by_text("Получение токена VK · Аккаунт 1", exact=True).wait_for()
        assert calls[-1]=={"source":["manual"],"action":["token"],"account":["1"]},calls
        assert tab.locator("#vkManualResultField").is_hidden()
        tab.locator("#vkManualReveal").click()
        tab.locator("#vkManualResultField").wait_for()
        assert tab.locator("#vkManualResult").input_value()=="synthetic-vk-token-for-tests-only"
        assert "synthetic" not in tab.url
        assert tab.evaluate("sessionStorage.getItem('csqtt-vk-token-request') === null")
        assert page.locator("#manualTokenInput").input_value()==""
        tab.locator("#vkRemoteClose").click()
        assert tab.locator("#vkManualResult").input_value()==""
        tab.close()
        for theme in ("light", "dark"):
            page.evaluate("t=>document.documentElement.dataset.theme=t",theme)
            bounds = [cards.nth(i).bounding_box() for i in range(2)]
            assert abs(bounds[0]["width"]-bounds[1]["width"]) < .5, bounds
            assert bounds[1]["x"] + bounds[1]["width"] <= width, bounds
        assert not errs, errs
        browser.close()
        print(f"VK account cards, selection, stale-free handoff and layout {width}px PASS")
