import runpy,sys
m=runpy.run_path(sys.argv[1])
p=m["allowed_auto_oauth_navigation"]
for url in ("https://id.vk.com/authorize","https://id.vk.ru/authorize","https://vk.com/","https://login.vk.com:443/","about:blank"):
 assert p(url),url
for url in ("http://id.vk.com/","https://id.vk.com.example.test/","https://id.vk.com:9999/","https://other.example.test/","https://user@id.vk.com/","https://id.vk.com:bad/"):
 assert not p(url),url
assert m["allowed_navigation"]("https://example.test/"),"ordinary/Manual navigation changed"
print("PASS: fixed HTTPS VK authority for Auto VK, ordinary/Manual navigation unchanged")
