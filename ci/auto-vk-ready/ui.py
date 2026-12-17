import re,sys
from pathlib import Path
p=Path(sys.argv[1]); s=p.read_text()
html='''<fieldset id="autoVkSettings" class="hidden" style="min-width:0;margin:12px 0;padding:12px;border:1px solid var(--border,currentColor);border-radius:8px">
<legend>Настройки API VK</legend>
<p class="muted">Зарегистрируйте собственное веб-приложение VK ID. Укажите его Client ID и добавьте точный адрес возврата в настройках VK ID. Вход не подтверждает разрешение на звонки или работу туннеля.</p>
<div class="field"><label for="autoVkClientId">Client ID веб-приложения</label><input id="autoVkClientId" type="text" inputmode="numeric" autocomplete="off" maxlength="20"></div>
<div class="field"><label for="autoVkOrigin">Доверенный HTTPS-адрес панели</label><input id="autoVkOrigin" type="url" autocomplete="off" maxlength="253" placeholder="https://panel.example.org"></div>
<div class="field"><label for="autoVkRedirectURI">Точный адрес возврата (Redirect URI)</label><input id="autoVkRedirectURI" type="text" readonly autocomplete="off" placeholder="Сначала сохраните HTTPS-адрес" style="min-width:0;width:100%;box-sizing:border-box"><button type="button" class="secondary" id="autoVkCopyURI" disabled>Копировать адрес</button></div>
<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px">
<button type="button" id="autoVkSaveApp" style="white-space:normal;height:100%" disabled>Сохранить</button>
<button type="button" id="autoVkCheckApp" class="secondary" style="white-space:normal;height:100%">Проверить API VK</button>
<button type="button" id="autoVkAuthorize" style="white-space:normal;height:100%" disabled>Авторизоваться в VK</button>
<button type="button" id="autoVkForget" class="secondary" style="white-space:normal;height:100%" disabled>Удалить локальный вход</button>
</div>
<button type="button" id="autoVkRefresh" class="secondary hidden" style="white-space:normal">Обновить токен VK</button>
<p id="autoVkConfigStatus" class="muted" role="status" aria-live="polite" style="overflow-wrap:anywhere">Приложение не настроено</p>
<ul class="muted" style="padding-inline-start:20px;overflow-wrap:anywhere"><li id="autoVkBrowserStage">Вход в браузере: не проверен</li><li id="autoVkTokenStage">Токен: не проверен</li><li>Разрешение на Calls API: не подтверждено</li><li>Работа туннеля через VK: не проверена</li></ul></fieldset>'''
s,n=re.subn(r'(<div\b[^>]*\bid="autoVkBlock"[^>]*>)',lambda m:m[0]+html,s,count=1);assert n==1
js=r'''let autoVkConfigBusy=false,autoVkConfigLoaded=false,autoVkConfigTried=false,autoVkStatus=null;
function autoVkRenderConfig(r,replace){
 autoVkStatus=r;
 if(replace){$('autoVkClientId').value=r.clientId;$('autoVkOrigin').value=r.origin||'';}
 const uri=r.redirectURI||'';$('autoVkRedirectURI').value=uri;$('autoVkCopyURI').disabled=!uri;
 $('autoVkConfigStatus').textContent=r.reason||'Состояние настроек не подтверждено.';
 const authorized=r.stage==='permission-unverified';
 $('autoVkBrowserStage').textContent='Вход в браузере: '+(authorized?'подтверждён сервером':r.stage==='authorizing'?'выполняется':'не подтверждён');
 $('autoVkTokenStage').textContent='Токен: '+(authorized?'сохранён на устройстве':r.stage==='expired'?'срок действия истёк':'не подтверждён');
}
function autoVkEnableControls(){
 const r=autoVkStatus||{};
 $('autoVkSaveApp').disabled=autoVkConfigBusy||!autoVkConfigLoaded;
 $('autoVkCheckApp').disabled=autoVkConfigBusy;
 $('autoVkAuthorize').disabled=autoVkConfigBusy||!r.canAuthorize||r.account!==vkActiveSlot();
 $('autoVkForget').disabled=autoVkConfigBusy||!r.hasLocalToken||r.account!==vkActiveSlot();
 $('autoVkRefresh').classList.toggle('hidden',!r.canRefresh);
 $('autoVkRefresh').disabled=autoVkConfigBusy||!r.canRefresh||r.account!==vkActiveSlot();
}
async function autoVkReadSettings(action='check'){
 if(autoVkConfigBusy)return;
 const field=$('autoVkClientId'),origin=$('autoVkOrigin'),clientId=field.value.trim(),account=vkActiveSlot();
 if(action==='save'&&clientId&&!/^[1-9][0-9]{0,19}$/.test(clientId)){$('autoVkConfigStatus').textContent='Client ID должен быть положительным числом.';field.focus();return;}
 autoVkConfigBusy=true;field.disabled=true;origin.disabled=true;autoVkEnableControls();
 try{
  let r;
  if(action==='save'||action==='remove')r=await req(vkAccountPath('/vk/auto-config',account),'POST',action==='save'?{clientId,origin:origin.value.trim()}:{remove:true});
  else if(action==='refresh')r=await req(vkAccountPath('/vk/auto-refresh',account),'POST');
  else r=await req('/vk/auto-config');
  if(!r||typeof r.clientId!=='string')throw new Error('Не удалось прочитать настройки панели.');
  if(r.account!==vkActiveSlot()){autoVkConfigTried=false;return;}
  autoVkRenderConfig(r,action==='save'||!autoVkConfigLoaded);autoVkConfigLoaded=true;
 }catch(e){if(e.status===403)$('autoVkConfigStatus').textContent='Откройте защищённую HTTPS-панель в локальной сети.';else $('autoVkConfigStatus').textContent=(typeof e.data?.error==='string'&&e.data.error.length<250)?e.data.error:'Не удалось подтвердить операцию. Повторите проверку.';}
 finally{autoVkConfigBusy=false;field.disabled=false;origin.disabled=false;autoVkEnableControls();}
}
$('autoVkSaveApp').addEventListener('click',()=>autoVkReadSettings('save'));
$('autoVkCheckApp').addEventListener('click',()=>autoVkReadSettings());
$('autoVkAuthorize').addEventListener('click',()=>beginVkBrowserLogin('autoVk','auto-authorize',vkActiveSlot()));
$('autoVkForget').addEventListener('click',()=>{if(confirm('Удалить локальный вход Auto VK для выбранного аккаунта? Сеанс на сайте VK не изменится.'))autoVkReadSettings('remove')});
$('autoVkRefresh').addEventListener('click',()=>autoVkReadSettings('refresh'));
$('autoVkCopyURI').addEventListener('click',async()=>{const f=$('autoVkRedirectURI');if(!f.value)return;try{await navigator.clipboard.writeText(f.value);toast('Адрес возврата скопирован');}catch(_){f.focus();f.select();toast('Адрес выделен. Скопируйте его вручную.');}});
'''
anchor='function applyAuthModeView(){'; assert s.count(anchor)==1
s=s.replace(anchor,js+anchor,1)
a="$('autoVkBlock').classList.toggle('hidden',m!=='autoVk');";assert s.count(a)==1
s=s.replace(a,a+"$('autoVkSettings').classList.toggle('hidden',m!=='autoVk');if(m==='autoVk'&&(!autoVkConfigTried||(autoVkStatus&&autoVkStatus.account!==vkActiveSlot()))&&!autoVkConfigBusy){autoVkConfigTried=true;autoVkReadSettings();}",1)
a='vkLoginAction=action==="token"?"token":"login";';assert s.count(a)==1
s=s.replace(a,'vkLoginAction=action==="token"||action==="auto-authorize"?action:"login";',1)
a="if(s.state==='success'){await closeVkBrowser();await refreshAll(true);toast('Авторизация VK завершена')}"
assert a in s
s=s.replace(a,"if(s.state==='success'){await closeVkBrowser();await refreshAll(true);if(s.action==='auto-authorize')await autoVkReadSettings();toast('Авторизация VK завершена')}",1)
p.write_text(s)
