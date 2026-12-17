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
        page = browser.new_page(viewport={"width": width, "height": 940})
        errs, calls = [], []
        fixture = {"active": 1, "second": False, "tokenAction": False,
                   "accounts": [{"slot": 1, "manualProfile": True, "autoProfile": False}]}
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
            if u.path.endswith("/vk/browser/start"):
                calls.append(urllib.parse.parse_qs(u.query))
                return r.fulfill(status=409,json={"error":"Синтетическое окно"})
            return r.fulfill(json={})
        page.route("https://csqtt-vk.test/**", route)
        page.goto("https://csqtt-vk.test/", wait_until="domcontentloaded")
        page.locator('.tabs button[data-page="settings"]').click()
        cards = page.locator("#vkAccountCards .vk-account")
        cards.nth(1).get_by_text("Добавить аккаунт").wait_for()
        assert "Профиль сохранён" in cards.nth(0).inner_text()
        assert cards.nth(0).get_by_text("Получить токен").is_disabled()
        cards.nth(1).get_by_text("Добавить аккаунт").click()
        page.wait_for_function("document.getElementById('vkRemoteTitle').textContent.includes('Аккаунт 2')")
        assert calls == [{"source": ["manual"], "action": ["login"], "account": ["2"]}], calls
        page.locator("#vkRemoteClose").click()
        cards.nth(0).get_by_text("Выбрать аккаунт").click()
        page.wait_for_function("document.querySelector('.vk-account').dataset.active==='true'")
        for theme in ("light", "dark"):
            page.evaluate("t=>document.documentElement.dataset.theme=t",theme)
            bounds = [cards.nth(i).bounding_box() for i in range(2)]
            assert abs(bounds[0]["width"]-bounds[1]["width"]) < .5, bounds
            assert bounds[1]["x"] + bounds[1]["width"] <= width, bounds
        assert not errs, errs
        browser.close()
        print(f"VK account cards, selection, stale-free handoff and layout {width}px PASS")
