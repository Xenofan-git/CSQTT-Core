"""Apply the UI acceptance fix after reconstruction of the pinned baseline."""
import sys
from pathlib import Path
root=Path(sys.argv[1])
p=root/'frontend/index.html'
s=p.read_text()
def repl(a,b,n=1):
 global s
 assert s.count(a)==n,(a,s.count(a))
 s=s.replace(a,b)
repl("async function saveSettings(show=true,requireToken=true)","async function saveSettings(show=true)")
repl("if(requireToken&&s.authMode==='autoVk'&&!state.vk?.hasToken){toast('Для выбранного режима сначала авторизуйтесь в VK',true);return false}","")
repl("saveSettings(false,true)","saveSettings(false)")
repl("set('authMode',s.authMode||'manual');","if(!vkModeDirty)set('authMode',s.authMode||'manual');")
repl("$('authMode').addEventListener('change',applyAuthModeView);","$('authMode').addEventListener('change',()=>{vkModeDirty=true;applyAuthModeView()});")
repl("state.settings=s;state.settingsLoaded=true;if(show)","state.settings=s;state.settingsLoaded=true;vkModeDirty=$('authMode').value!==s.authMode;renderStatus();applyAuthModeView();if(show)")
repl("let autoVkConfigBusy=false,autoVkConfigLoaded=false,autoVkConfigTried=false,autoVkStatus=null;","let vkModeDirty=false,autoVkConfigBusy=false,autoVkConfigLoaded=false,autoVkStatus=null,autoVkPending=null;")
repl("function autoVkRenderConfig(r,replace){","""function selectedAutoVkStatus(){return vkAccounts&&!vkAccountSwitching&&autoVkStatus?.account===vkAccounts.active?autoVkStatus:null;}
function autoVkLabel(r){
 if(!r)return 'Статус входа не подтверждён';
 return ({'permission-unverified':'Токен сохранён · Calls API не подтверждён','expired':'Токен истёк','authorizing':'Вход выполняется','configured':'Вход не выполнен','unconfigured':'Приложение не настроено','error':'Ошибка входа'})[r.stage]||'Статус входа не подтверждён';
}
async function autoVkCardAuthorize(slot){
 if($('authMode').value!=='autoVk'||vkAccountSwitching||vkAccounts?.active!==slot||vkOpening||vkSession)return;
 if(autoVkPending)await autoVkPending;
 if($('authMode').value!=='autoVk'||vkAccounts?.active!==slot||vkAccountSwitching)return;
 await autoVkReadSettings();
 if($('authMode').value!=='autoVk'||vkAccounts?.active!==slot||vkAccountSwitching)return;
 const r=selectedAutoVkStatus();
 if(!r?.canAuthorize){
  $('autoVkSettings').scrollIntoView({block:'nearest'});
  $(r?.stage==='unconfigured'?'autoVkClientId':'autoVkCheckApp').focus();
  return;
 }
 await beginVkBrowserLogin('autoVk','auto-authorize',slot);
}
function autoVkRenderConfig(r,replace){""")
repl("const r=autoVkStatus||{};","const r=selectedAutoVkStatus()||{};")
repl("autoVkConfigBusy||!autoVkConfigLoaded;","autoVkConfigBusy||!autoVkConfigLoaded||vkAccountSwitching||!vkAccounts;")
repl("async function autoVkReadSettings(action='check'){\n if(autoVkConfigBusy)return;","""function autoVkReadSettings(action='check'){
 if(autoVkPending||!vkAccounts||vkAccountSwitching)return autoVkPending;
 autoVkPending=autoVkReadSettingsNow(action).finally(()=>{autoVkPending=null});
 return autoVkPending;
}
async function autoVkReadSettingsNow(action){
 const before=selectedAutoVkStatus();
 if(action==='remove'&&!before?.hasLocalToken||action==='refresh'&&!before?.canRefresh)return;""")
repl("if(r.account!==vkActiveSlot()){autoVkConfigTried=false;return;}\n  autoVkRenderConfig(r,action==='save'||!autoVkConfigLoaded);autoVkConfigLoaded=true;", """if(r.account!==account||vkAccounts?.active!==account||vkAccountSwitching){
   if(vkAccounts?.active===account)autoVkStatus=null;
   return;
  }
  autoVkRenderConfig(r,action==='save'||!autoVkConfigLoaded);autoVkConfigLoaded=true;""")
start=s.index(" }catch(e){if(e.status===403)$('autoVkConfigStatus')")
end=s.index("\n}",start)
s=s[:start]+""" }catch(e){
  if(vkAccounts?.active!==account||vkAccountSwitching)return;
  autoVkStatus=null;
  $('autoVkConfigStatus').textContent=e.status===403?'Откройте защищённую HTTPS-панель в локальной сети.':e.status===409?'Аккаунт или состояние VK изменились. Обновите статус.':'Не удалось подтвердить операцию. Повторите проверку.';
 }finally{
  autoVkConfigBusy=false;field.disabled=false;origin.disabled=false;
  autoVkEnableControls();renderVkAccounts();renderStatus();
 }"""+s[end:]
repl("()=>beginVkBrowserLogin('autoVk','auto-authorize',vkActiveSlot())","()=>autoVkCardAuthorize(vkActiveSlot())")
a="if(m==='autoVk'&&(!autoVkConfigTried||(autoVkStatus&&autoVkStatus.account!==vkActiveSlot()))&&!autoVkConfigBusy){autoVkConfigTried=true;autoVkReadSettings();}renderVkAccounts();"
repl(a,"if(m==='autoVk'&&!selectedAutoVkStatus())void autoVkReadSettings();autoVkEnableControls();renderVkAccounts();")
repl("if(action==='token'){openVkTokenTab(source,slot);return}","if(action==='token'){if(vkAccounts?.active!==slot)return;if(source==='autoVk')await autoVkCardAuthorize(slot);else openVkTokenTab('manual',slot);return}")
repl(" const manual=source==='manual';\n if(!manual)showVkImport(true);"," if(source!=='manual')return;")
repl("!['manual','autoVk'].includes(launch?.source)","launch?.source!=='manual'")
repl("if(action==='login'){await beginVkBrowserLogin(source,action,slot);return}","if(action==='login'){if(vkAccounts?.active===slot)await beginVkBrowserLogin(source,action,slot);return}")
repl("const signature=JSON.stringify([v,source,state.connected,vkAccountSwitching]);","const auth=source==='autoVk'?selectedAutoVkStatus():null;\n const signature=JSON.stringify([v,source,state.connected,vkAccountSwitching,auth?.stage]);")
repl("+(v.tokenAction?'':' Если выдача недоступна, отдельная вкладка объяснит причину.');","+(source==='autoVk'?' Получение токена не подтверждает разрешение на звонки.':v.tokenAction?'':' Если выдача недоступна, отдельная вкладка объяснит причину.');")
repl(":'Отдельный браузерный профиль';",":'Отдельный браузерный профиль';\n  if(account&&source==='autoVk')status.textContent+=' · '+(v.active===slot?autoVkLabel(auth):'Выберите аккаунт для проверки входа');")
repl("b.title='Открыть вкладку для получения и копирования токена';","""b.title=source==='autoVk'?'Войти через VK ID; токен сохраняется автоматически':'Открыть вкладку для получения и копирования токена';
    if(source==='autoVk'){b.setAttribute('aria-controls','vkBrowserOverlay');b.setAttribute('aria-expanded','false');}""")
repl("b.dataset.vkAccountAction===vkLoginAction","(b.dataset.vkAccountAction===vkLoginAction||b.dataset.vkAccountAction==='token'&&vkLoginAction==='auto-authorize')")
repl("vkCardButton(vkLoginAccount,vkLoginAction)","vkCardButton(vkLoginAccount,vkLoginAction==='auto-authorize'?'token':vkLoginAction)")
repl("renderVkAccounts();renderDeploy();","autoVkEnableControls();renderVkAccounts();renderStatus();if(state.settings?.authMode==='autoVk'||$('authMode').value==='autoVk')void autoVkReadSettings();renderDeploy();")
repl("finally{vkAccountSwitching=false;renderVkAccounts()}","finally{vkAccountSwitching=false;autoVkEnableControls();renderVkAccounts();renderStatus();if($('authMode').value==='autoVk')void autoVkReadSettings()}")
repl("$('vkBadge').textContent=state.vk?.hasToken?'Токен есть':'Нет токена';","$('vkBadge').textContent=state.settings?.authMode==='autoVk'?autoVkLabel(selectedAutoVkStatus()):state.manualVk?.local==='stored'?'Ручной токен сохранён':'Ручной VK';")
repl("Авто ВК — существующий вход через защищённое окно панели.","Авто ВК — вход через VK ID в защищённом окне панели.")
repl('id="toggleVkImport" aria-controls="vkImportPanel" aria-expanded="false">Ввести токен вручную','id="toggleVkImport" aria-controls="vkImportPanel" aria-expanded="false">Импорт токена прежней схемы')
repl('id="vkValidate">Проверить наличие токена','id="vkValidate">Проверить токен прежней схемы')
repl('id="vkDelete">Удалить сохранённый токен','id="vkDelete">Удалить токен прежней схемы')
repl("v.hasToken?'VK токен сохранён'","v.hasToken?'Токен прежней схемы сохранён'")
repl(":'Нет активного токена');",":'Токена прежней схемы нет');")
repl("vkAccounts=await req('/vk/browser/accounts','POST',{slot,add:action==='add'});","vkAccounts=await req('/vk/browser/accounts','POST',{slot,add:action==='add'});autoVkStatus=null;")
repl("if(s.action==='auto-authorize')await autoVkReadSettings();","if(s.action==='auto-authorize'){if(autoVkPending)await autoVkPending;await autoVkReadSettings();}")
repl("""if(['closed','expired','error','success'].includes(s.state)){""","""if(s.action==='auto-authorize'&&['closed','expired','error'].includes(s.state))void autoVkReadSettings();
  if(['closed','expired','error','success'].includes(s.state)){""")
repl("const source=vkLoginSource,action=vkLoginAction,slot=vkLoginAccount;if(vkSession)await closeVkBrowser();await beginVkBrowserLogin(source,action,slot)","const source=vkLoginSource,action=vkLoginAction,slot=vkLoginAccount;if(vkSession)await closeVkBrowser();if(action==='auto-authorize')await autoVkCardAuthorize(slot);else await beginVkBrowserLogin(source,action,slot)")
p.write_text(s)
# This new OAuth flow has no approved Calls/TURN contract. Never fall back to
# the prior auto_js runtime after making the local mode persistable.
p=root/'Libs/bridge.go';s=p.read_text()
a=s.index('\tif settings.AuthMode == "autoVk" {')
b=s.index('\n\t}',a)+len('\n\t}')
s=s[:a]+s[b:]
repl('\tif AutoAPIFrozen() && b.Core.GetSettings().AuthMode == "autoApi" {','\tsettings := b.Core.GetSettings()\n\tif settings.AuthMode == "autoVk" {\n\t\tb.Core.AddLog("[АВТО ВК] " + AutoVKCallsUnavailable)\n\t\treturn false\n\t}\n\tif AutoAPIFrozen() && settings.AuthMode == "autoApi" {')
repl('\n\tsettings := b.Core.GetSettings()\n\n\tif settings.AuthMode == "autoApi" {','\n\tif settings.AuthMode == "autoApi" {')
repl('func (b *Bridge) Connect(configId int64) bool {','const AutoVKCallsUnavailable = "Подключение Auto VK недоступно: разрешения Calls API и TURN не подтверждены."\n\nfunc (b *Bridge) Connect(configId int64) bool {')
p.write_text(s)
p=root/'headless_main.go';s=p.read_text()
a='\t\tif app.core != nil && app.core.GetSettings().AuthMode == "autoApi" {'
repl(a,'\t\tif app.core != nil && app.core.GetSettings().AuthMode == "autoVk" {\n\t\t\thttp.Error(w, libs.AutoVKCallsUnavailable, http.StatusConflict)\n\t\t\treturn\n\t\t}\n'+a,2)
p.write_text(s)

# Keep the Manual contract test, replacing only the obsolete Auto dependency.
p=root/'vk_manual_api_linux_test.go';s=p.read_text()
repl('"openVkTokenTab(source,slot)", "initializeVkTokenTab()", "if(!manual)showVkImport(true)"', '''"openVkTokenTab('manual',slot)", "initializeVkTokenTab()", "if(source!=='manual')return;", "await autoVkCardAuthorize(slot)", "id=\\"toggleVkImport\\""''')
a='\n}\n\nfunc TestManualModeExplicitCopyOnly'
repl(a,'\n\tif strings.Contains(html, "if(!manual)showVkImport(true)") {\n\t\tt.Fatal("Auto VK must not open the legacy Manual import from the card")\n\t}'+a)
p.write_text(s)
