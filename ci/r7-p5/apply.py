#!/usr/bin/env python3
"""Apply the R7-P5 controller overlay to the SHA-verified P3/P4 controller snapshot."""
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()
def edit(path, transform):
    p=root/path
    old=p.read_text()
    new=transform(old)
    if old==new:
        raise RuntimeError(f"unchanged {path}")
    p.write_text(new)
def rep(s,a,b):
    if s.count(a)!=1:
        raise RuntimeError(f"expected unique anchor ({s.count(a)}): {a[:110]}")
    return s.replace(a,b,1)

def browser(s):
    s=rep(s,'\tSource          string \x60json:"source"\x60\n','\tSource          string \x60json:"source"\x60\n\tAction          string \x60json:"action"\x60\n')
    s=rep(s,'func (m *vkBrowserManager) beginForSource(owner, source string) (vkBrowserState, error) {\n','''func (m *vkBrowserManager) beginForSource(owner, source string) (vkBrowserState, error) {
	return m.beginForAction(owner, source, "login")
}

// Login is always login-only. Only a separate, explicit token action may
// begin the registered and approved OAuth flow. Both use the same profile.
func (m *vkBrowserManager) beginForAction(owner, source, action string) (vkBrowserState, error) {
	if action != "login" && action != "token" {
		return vkBrowserState{}, errors.New("Неизвестное действие VK")
	}
	if action == "token" && (m.oauth == nil || !m.callsApproved) {
		return vkBrowserState{}, errors.New("Получение токена недоступно: необходимы зарегистрированное приложение и подтверждённые разрешения VK. Прежний токен сохранён.")
	}
''')
    s=rep(s,'Phase: "login", Source: source}', 'Phase: "login", Source: source, Action: action}')
    s=rep(s,'\tif m.oauth != nil && m.callsApproved {\n\t\tvar err error\n\t\tauthURL, err = m.oauth.Begin(owner)', '\tif action == "token" {\n\t\tvar err error\n\t\tauthURL, err = m.oauth.Begin(owner)')
    a=s.index('\tif m.oauth == nil {',s.index('func (m *vkBrowserManager) browserMessage'))
    b=s.index('\n}',a)
    s=s[:a]+'''\tif s.Action == "token" {
		return "Открывается страница разрешений VK…"
	}
	return "Этап 1: войдите в VK. Закрытие сохраняет браузерную сессию; токен не запрашивается. Состояние входа проверяйте в окне VK."'''+s[b:]
    s=rep(s,'\t\tif m.oauth != nil {\n\t\t\tm.oauth.Cancel(s.owner)', '\t\tif s.Action == "token" && m.oauth != nil {\n\t\t\tm.oauth.Cancel(s.owner)')
    s=rep(s,'s.Phase == "login" && m.oauth != nil && m.callsApproved','s.Phase == "login" && s.Action == "token" && m.oauth != nil && m.callsApproved')
    s=rep(s,'\t\t\t\tif m.oauth == nil || !m.callsApproved {','\t\t\t\tif s.Action != "token" || m.oauth == nil || !m.callsApproved {')
    s=rep(s,'''				permitted := token.ExpiresIn > 0
				if s.Source == "manual" {
					permitted = permitted && token.ExpiresIn <= 10*365*24*3600 && len(token.AccessToken) >= 20 && len(token.AccessToken) <= 4096
				}''','''				permitted := token.ExpiresIn > 0 && token.ExpiresIn <= 10*365*24*3600 &&
					len(token.AccessToken) >= 20 && len(token.AccessToken) <= 4096 &&
					!strings.ContainsAny(token.AccessToken, " \\t\\r\\n")''')
    a=s.index('\t\t\t\tif allowed {\n\t\t\t\t\tif s.Source == "manual"')
    b=s.index('\n\t\t\t\tm.mu.Unlock()',a)
    s=s[:a]+'''				if allowed {
					// Both explicit token actions expose an owner-bound, one-use
					// result in memory; neither overwrites a stored token.
					now := time.Now()
					s.manualResult = token.AccessToken
					s.manualResultExpiry = now.Add(time.Duration(token.ExpiresIn) * time.Second)
					s.manualCopyDeadline = now.Add(vkManualCopyLifetime)
					if s.manualResultExpiry.Before(s.manualCopyDeadline) {
						s.manualCopyDeadline = s.manualResultExpiry
					}
					s.ManualCopyReady = true
					s.State = "success"
					s.Message = "Токен получен. Покажите, скопируйте и сохраните его в выбранном режиме. Автоматического сохранения нет."
					time.AfterFunc(time.Until(s.manualCopyDeadline), func() {
						m.mu.Lock()
						defer m.mu.Unlock()
						m.clearManualResultLocked(s)
					})
				}'''+s[b:]
    s=rep(s,'''				if s.Source == "manual" {
					finish("success", "Токен получен. Требуется ручное сохранение.")
				} else {
					finish("success", "Авторизация VK завершена. Токен сохранён.")
				}''','''				finish("success", "Токен получен. Требуется явное сохранение.")''')
    s=rep(s,'if m.oauth != nil && m.callsApproved {\n\t\tspec["authorize_url"] = authURL','if m.oauth != nil && m.callsApproved && authURL != "" && authURL != vkPublicWebsite {\n\t\tspec["authorize_url"] = authURL')
    s=rep(s,'\tspec := m.browserSpec(authURL)\n','\tspec := m.browserSpec(authURL)\n\tif s.Action == "token" {\n\t\tspec["start_authorization"] = "yes"\n\t}\n')
    s=rep(s,'m.active != s || s.Source != "manual" || s.State != "success" ||','m.active != s || s.Action != "token" || s.State != "success" ||')
    s=rep(s,'\t\t\tstate, err := m.beginForSource(owner, source)\n','''			action := r.URL.Query().Get("action")
			if action == "" {
				action = "login"
			}
			if action != "login" && action != "token" {
				http.Error(w, "Неизвестное действие VK", http.StatusBadRequest)
				return
			}
			state, err := m.beginForAction(owner, source, action)
''')
    return s
edit("vk_browser_linux.go",browser)

def runtime(s):
    s=rep(s,'        if spec.get("start_url"):\n            view.load_uri(spec["start_url"])','''        if spec.get("start_authorization") == "yes" and spec.get("authorize_url"):
            view.load_uri("about:blank")
        elif spec.get("start_url"):
            view.load_uri(spec["start_url"])''')
    s=rep(s,'        emit("ready")\n        def tick():','''        emit("ready")
        if spec.get("start_authorization") == "yes" and spec.get("authorize_url"):
            continue_authorization(None)
        def tick():''')
    return s
edit("vk-browser-runtime.py",runtime)

def browser_tests(s):
    a=s.index('func TestVKBrowserTokenPromotion(')
    b=s.index('func TestVKBrowserRealFiveMinuteLimit(',a)
    piece=s[a:b]
    piece=rep(piece,'state, e := m.begin(o)','state, e := m.beginForAction(o, "autoVk", "token")')
    piece=rep(piece,'if saved != "new-synthetic-token-value" || writes != 1 || m.active.State != "success" {\n\t\t\t\t\tt.Fatal("success not promoted")','if saved != "existing-fixture-token" || writes != 0 || m.active.State != "success" || !m.active.ManualCopyReady {\n\t\t\t\t\tt.Fatal("explicit token request did not retain result without saving")')
    s=s[:a]+piece+s[b:]
    a=s.index('func TestVKBrowserTwoPhaseSpec(');b=s.index('func TestVKBrowserNavigationStatus(',a)
    piece=rep(s[a:b],'if _, err = m.begin(owner); err != nil {','if _, err = m.beginForAction(owner, "autoVk", "token"); err != nil {')
    s=s[:a]+piece+s[b:]
    a=s.index('func TestVKBrowserManualSourceIsolated(');b=s.index('func TestVKBrowserManualSourceHTTP(',a)
    piece=s[a:b]
    piece=rep(piece,'st, err := m.beginForSource(owner, source)','st, err := m.beginForAction(owner, source, "token")')
    piece=rep(piece,'if source == "manual" {\n\t\t\t\tif auto != "" || !m.active.ManualCopyReady {','{\n\t\t\t\tif auto != "" || !m.active.ManualCopyReady {')
    start=piece.index('\n\t\t\t} else {\n\t\t\t\tif auto != token')
    end=piece.index('\n\t\t\t}\n\t\t})',start)
    piece=piece[:start]+piece[end:]
    s=s[:a]+piece+s[b:]
    a=s.index('func TestVKBrowserManualCopyCancelAndExpiry(');b=s.index('func TestVKBrowserPersistentProfileProperties(',a)
    piece=rep(s[a:b],'s.State = "success"\n\t\t\ts.ManualCopyReady', 's.State = "success"\n\t\t\ts.Action = "token" // synthetic result used to test clearing\n\t\t\ts.ManualCopyReady')
    s=s[:a]+piece+s[b:]
    s+='''
func TestVKBrowserSeparateLoginAndTokenActions(t *testing.T) {
	m, owner := browserFixture(t)
	m.fixturePage = false
	m.oauthConfig = vkidoauth.Config{ClientID: "123456", RedirectURI: "https://fixture.invalid/cb", Scope: "synthetic-permission"}
	var err error
	m.oauth, err = vkidoauth.New(m.oauthConfig)
	if err != nil { t.Fatal(err) }
	m.callsApproved = true
	opened := make(chan string, 1)
	m.run = func(ctx context.Context, s *vkBrowserSession, u string, ch chan<- vkBrowserEvent) error {
		opened <- u
		ch <- vkBrowserEvent{Event: "ready"}
		<-ctx.Done()
		return nil
	}
	st, err := m.beginForSource(owner, "manual")
	if err != nil || st.Action != "login" { t.Fatalf("login: %v", err) }
	u := <-opened
	if u != vkPublicWebsite || m.browserSpec(u)["authorize_url"] != "" {
		t.Fatal("login opened OAuth instead of ordinary website")
	}
	waitBrowser(t, m, "ready")
	if !m.stop(owner, st.ID) { t.Fatal("stop") }
	<-m.active.done
	m.callsApproved = false
	if _, err := m.beginForAction(owner, "manual", "token"); err == nil {
		t.Fatal("token action accepted without approved permissions")
	}
	m.callsApproved = true
	st, err = m.beginForAction(owner, "manual", "token")
	if err != nil || st.Action != "token" || st.Source != "manual" { t.Fatalf("token: %v", err) }
	u = <-opened
	if u == vkPublicWebsite || m.browserSpec(u)["authorize_url"] == "" { t.Fatal("missing authorized OAuth page") }
	if !m.stop(owner, st.ID) { t.Fatal("stop token action") }
	<-m.active.done
}

func TestVKBrowserLoginRejectsInjectedCallbackEvenWithApprovedConfig(t *testing.T) {
	m, owner := browserFixture(t)
	m.oauthConfig = vkidoauth.Config{ClientID: "123456", RedirectURI: "https://fixture.invalid/cb", Scope: "synthetic-permission"}
	var err error
	m.oauth, err = vkidoauth.New(m.oauthConfig)
	if err != nil { t.Fatal(err) }
	m.callsApproved = true
	m.complete = func(context.Context, string, url.Values) (vkidoauth.Result, error) {
		t.Error("login action must never exchange a token")
		return vkidoauth.Result{}, errors.New("unexpected exchange")
	}
	m.run = func(ctx context.Context, s *vkBrowserSession, u string, ch chan<- vkBrowserEvent) error {
		ch <- vkBrowserEvent{Event: "ready"}
		ch <- vkBrowserEvent{Event: "callback", Query: "code=fixture"}
		<-ctx.Done()
		return nil
	}
	if _, err := m.beginForSource(owner, "autoVk"); err != nil { t.Fatal(err) }
	<-m.active.done
	waitBrowser(t, m, "error")
}
'''
    return s
edit("vk_browser_linux_test.go",browser_tests)

def html(s):
    s=rep(s,'id="vkLogin" class="secondary" aria-controls="vkBrowserOverlay" aria-expanded="false">Войти через VK</button></div>',
       'id="vkLogin" class="secondary" aria-controls="vkBrowserOverlay" aria-expanded="false">Авторизация</button></div><div class="row"><button type="button" class="secondary block-button" id="vkGetToken">Получить токен</button></div>')
    s=rep(s,'id="manualVkLogin" aria-controls="vkBrowserOverlay" aria-expanded="false">Получить VK-токен</button><small class="muted">Используется то же защищённое окно входа, что и в Авто ВК. После успешной авторизации скопируйте полученный токен и сами вставьте его в поле ниже. Автоматического сохранения нет.</small>',
       'id="manualVkLogin" aria-controls="vkBrowserOverlay" aria-expanded="false">Авторизация</button><button type="button" class="secondary block-button" id="manualVkGetToken">Получить токен</button><small class="muted">Вход сохраняет браузерный профиль этого режима. Запросите токен отдельно, скопируйте его и сохраните ниже. Автоматической замены нет.</small>')
    s=rep(s,"$('vkLogin').textContent=v.hasToken?'Войти через VK заново':'Войти через VK';","$('vkLogin').textContent='Авторизация';")
    s=rep(s,'vkLoginSource="autoVk",vkManualClearTimer=null;', 'vkLoginSource="autoVk",vkLoginAction="login",vkManualClearTimer=null;')
    s=rep(s,"$('vkRemoteTitle').textContent=s.phase==='token'?'Этап 2 — авторизация VK':'Этап 1 — вход в VK';","$('vkRemoteTitle').textContent=s.action==='token'?'Получение токена VK':'Авторизация VK';")
    s=rep(s,"if(s.state==='success'&&s.source==='manual'){","if(s.state==='success'&&s.action==='token'){")
    s=rep(s,'async function beginVkBrowserLogin(source="autoVk"){','async function beginVkBrowserLogin(source="autoVk",action="login"){')
    s=rep(s,'vkLoginSource=source==="manual"?"manual":"autoVk";vkPreviousFocus', 'vkLoginSource=source==="manual"?"manual":"autoVk";vkLoginAction=action==="token"?"token":"login";vkPreviousFocus')
    s=rep(s,"'/vk/browser/start?source='+encodeURIComponent(vkLoginSource),'POST'","'/vk/browser/start?source='+encodeURIComponent(vkLoginSource)+'&action='+encodeURIComponent(vkLoginAction),'POST'")
    s=rep(s,"$('manualVkLogin').addEventListener('click',()=>beginVkBrowserLogin('manual'));","""$('manualVkLogin').addEventListener('click',()=>beginVkBrowserLogin('manual','login'));
$('vkGetToken').addEventListener('click',()=>beginVkBrowserLogin('autoVk','token'));
$('manualVkGetToken').addEventListener('click',()=>beginVkBrowserLogin('manual','token'));""")
    s=rep(s,"if(!id||vkLoginSource!=='manual')return;","if(!id||vkLoginAction!=='token')return;")
    s=rep(s,"vkMessage('Скопируйте токен, закройте окно и вставьте его вручную. Токен не сохранён.');","vkMessage('Скопируйте токен, закройте окно и вставьте его в поле выбранного режима. Токен не сохранён.');")
    s=rep(s,"const source=vkLoginSource;if(vkSession)await closeVkBrowser();await beginVkBrowserLogin(source)","const source=vkLoginSource,action=vkLoginAction;if(vkSession)await closeVkBrowser();await beginVkBrowserLogin(source,action)")
    s=rep(s,'Токен ещё не сохранён. Покажите его, скопируйте, закройте окно и вставьте в поле ручного режима. Не передавайте токен другим людям.','Токен ещё не сохранён. Покажите его, скопируйте, закройте окно и вставьте в поле выбранного режима. Не передавайте токен другим людям.')
    s=rep(s,'id="vkRetry" class="secondary small hidden">Повторить вход','id="vkRetry" class="secondary small hidden">Повторить')
    s=rep(s,'</section>\n<section class="page" id="page-settings">',''' <div class="card" id="coreHealthCard">
  <h2>Smart Health Monitor</h2>
  <div class="statusline"><span id="healthDot" class="dot"></span><span id="healthSummary" role="status">Ожидание данных…</span></div>
  <div class="row"><span class="muted">Rust-клиент</span><strong id="healthProcess">—</strong></div>
  <div class="row"><span class="muted">Активные соединения (Rust)</span><strong id="healthStreams">—</strong></div>
  <div class="row"><span class="muted">Лимит потоков VPS</span><strong id="healthLimit">—</strong></div>
  <div class="row"><span class="muted">Трафик (передано / принято)</span><strong id="healthTraffic">—</strong></div>
  <div class="row"><span class="muted">Локальный SOCKS5</span><strong id="healthSocks">—</strong></div>
  <div class="row"><span class="muted">sing-box</span><strong id="healthSingBox">—</strong></div>
  <div class="row"><span class="muted">Последнее предупреждение</span><strong id="healthIssue">—</strong></div>
  <div class="field"><button type="button" class="secondary block-button" id="healthProbe" disabled>Проверить передачу трафика</button><small class="muted">Один HTTPS-запрос к example.com через выделенный CSQTT SOCKS5. Без автоматических перезапусков.</small><small class="muted" id="healthProbeResult" role="status">Не проверялось</small></div>
 </div>
</section>
<section class="page" id="page-settings">''')
    s=rep(s,'const jobs={configs:req(', 'const jobs={health:req("/health/status"),configs:req(')
    s=rep(s,"if('version'in data)state.version=data.version;renderProfiles();", "if('version'in data)state.version=data.version;renderCoreHealth(data.health||null);renderProfiles();")
    s=rep(s,'async function refreshLogsOnly(){','''let coreHealthProbeBusy=false;
const CORE_HEALTH_ISSUES={NETWORK_SUSPECT:'Подозрение на сетевой сбой',TUN_LOST:'Потерян TUN',CALL_UNAVAILABLE:'Звонок недоступен',ERROR:'Ошибка клиента',SERVER_RESTART:'Перезапуск сервера',ACTIVE_ZERO:'Нет активных соединений'};
function renderCoreHealth(h){
 const v=h||{}, set=(id,x)=>{$(id).textContent=x??'—'};
 const ready=!!v.socksListening&&v.pid>0;
 $('healthDot').className='dot '+(!h?'':(ready&&v.statsFresh&&v.active>0?'ok':(v.pid>0?'':'bad')));
 set('healthSummary',!h?'Данные недоступны':(!v.pid?'Клиент остановлен':(!ready?'Запуск / ожидание SOCKS5':(!v.statsFresh?'Телеметрия отсутствует или устарела':(v.active>0?'Потоки активны':'Нет активных соединений')))));
 set('healthProcess',h?(v.pid>0?'PID '+v.pid:'Остановлен'):'—');
 set('healthStreams',h&&v.statsFresh?v.active:'—');
 set('healthLimit',h?v.serverLimit:'—');
 set('healthTraffic',h&&v.statsFresh?String(v.bytesUp)+' / '+String(v.bytesDown)+' Б':'—');
 set('healthSocks',h?(v.socksListening?'Слушает':'Не слушает'):'—');
 set('healthSingBox',h?(v.singBoxRunning?'Работает':'Не запущен'):'—');
 set('healthIssue',h?(CORE_HEALTH_ISSUES[v.issue]||'—'):'—');
 $('healthProbe').disabled=!ready||coreHealthProbeBusy;
 if(!coreHealthProbeBusy)set('healthProbeResult',!h?'Нет данных':(v.probe?v.probe.ok?'HTTPS: '+v.probe.latencyMs+' мс':'Проверка не прошла ('+v.probe.status+')':'Не проверялось'));
}
$('healthProbe').addEventListener('click',async()=>{
 if(coreHealthProbeBusy)return;coreHealthProbeBusy=true;$('healthProbe').disabled=true;$('healthProbeResult').textContent='Проверка…';
 try{const r=await req('/health/probe','POST');$('healthProbeResult').textContent=r.ok?'HTTPS: '+r.latencyMs+' мс':'Проверка не прошла ('+r.status+')'}
 catch(_){$('healthProbeResult').textContent='Проверка недоступна'}
 finally{coreHealthProbeBusy=false;try{renderCoreHealth(await req('/health/status'))}catch(_){}}
});
async function refreshLogsOnly(){''')
    return s
edit("frontend/index.html",html)

def runner(s):
    s=rep(s,'\tsocksLocal *Socks5Server\n','\tsocksLocal *Socks5Server\n\thealth      coreHealthTracker\n')
    s=rep(s,'\t\tcmd = candidate\n','\t\tcmd = candidate\n\t\tcmd.Env = enableCoreHealthEvents(cmd.Env)\n')
    s=rep(s,'\tr.markCoreStarted(cmd.Process.Pid)\n','\tr.markCoreStarted(cmd.Process.Pid)\n\tr.app.health.started(cmd.Process.Pid)\n')
    s=rep(s,'''					newContent := string(content[lastOffset:])
					lastOffset = int64(len(content))''','''					newContent := string(content[lastOffset:])
					// Only consume complete lines: a structured event may be split
					// across writes. Do not lose the trailing partial record.
					end := strings.LastIndexByte(newContent, '\\n')
					if end < 0 {
						time.Sleep(500 * time.Millisecond)
						continue
					}
					newContent = newContent[:end+1]
					lastOffset += int64(end+1)''')
    s=rep(s,'''						if line == "" || strings.Contains(line, "__CSQTT_EVENT__|STOPPED|") {
							continue
						}
						bridge.Core.AddLog(line)''','''						if line == "" || r.app.health.observe(cmd.Process.Pid, line, time.Now()) {
							continue
						}
						bridge.Core.AddLog(line)''')
    s=rep(s,'\t\tr.markCoreStopped(cmd.Process.Pid)\n','\t\tr.app.health.stopped(cmd.Process.Pid)\n\t\tr.markCoreStopped(cmd.Process.Pid)\n')
    return s
edit("app_linux.go",runner)
edit("headless_main.go",lambda s:rep(s,'\tregisterVKBrowser(mux, app)\n','\tregisterVKBrowser(mux, app)\n\tregisterCoreHealth(mux, app, singBox)\n'))
# Retain the protected-copy UI contract, while explicitly checking both new actions.
def final_ui(s):
    s=rep(s,'id="vkGetToken">Получить токен','id="vkGetToken" aria-controls="vkBrowserOverlay" aria-expanded="false">Получить токен')
    s=rep(s,'id="manualVkGetToken">Получить токен','id="manualVkGetToken" aria-controls="vkBrowserOverlay" aria-expanded="false">Получить токен')
    s=rep(s,"$('manualVkLogin').setAttribute('aria-expanded','false');", "$('manualVkLogin').setAttribute('aria-expanded','false');$('vkGetToken').setAttribute('aria-expanded','false');$('manualVkGetToken').setAttribute('aria-expanded','false');")
    s=rep(s,"$(vkLoginSource==='manual'?'manualVkLogin':'vkLogin').setAttribute('aria-expanded','true');", "$(vkLoginAction==='token'?(vkLoginSource==='manual'?'manualVkGetToken':'vkGetToken'):(vkLoginSource==='manual'?'manualVkLogin':'vkLogin')).setAttribute('aria-expanded','true');$('vkRemoteTitle').textContent=vkLoginAction==='token'?'Получение токена VK':'Авторизация VK';")
    s=rep(s,'Токен ещё не сохранён. Покажите его, скопируйте, закройте окно и вставьте в поле выбранного режима.', 'Автоматического сохранения нет. Покажите токен, скопируйте, закройте окно и вставьте в поле выбранного режима.')
    return s
edit("frontend/index.html",final_ui)
def ui_contract(s):
    s=rep(s,'"beginVkBrowserLogin(\'manual\')", "beginVkBrowserLogin(\'autoVk\')"', '"beginVkBrowserLogin(\'manual\',\'login\')", "beginVkBrowserLogin(\'autoVk\')", "beginVkBrowserLogin(\'manual\',\'token\')", "beginVkBrowserLogin(\'autoVk\',\'token\')", `id="vkGetToken"`, `id="manualVkGetToken"`, "&action="')
    s=rep(s,'if strings.Contains(html, "$(\'manualTokenInput\').value=result.value") {','if strings.Contains(html, "$(\'manualTokenInput\').value=result.value") || strings.Contains(html, "$(\'vkTokenInput\').value=result.value") {')
    return s
edit("vk_manual_api_linux_test.go",ui_contract)
print("R7-P5 overlay applied")
