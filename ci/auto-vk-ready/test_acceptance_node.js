const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
async function check(file, old){
 const html=fs.readFileSync(file,'utf8');
 const save=html.split('\n').find(l=>l.startsWith('async function saveSettings('));
 const verifySave=async (hasToken)=>{
  let requests=0;
  const sandbox={$:()=>({value:'autoVk'}),vkModeDirty:true,renderStatus(){},applyAuthModeView(){},settingsPayload:()=>({authMode:'autoVk'}),state:{vk:{hasToken}},autoVkStatus:{stage:'permission-unverified',hasLocalToken:true,account:1},req:async(path,method,payload)=>{assert.equal(path,'/settings');assert.equal(method,'POST');assert.equal(payload.authMode,'autoVk');requests++;return {ok:true}},toast(){}};
  assert.equal(await vm.runInNewContext(save+'\nsaveSettings()',sandbox),!old||hasToken);
  assert.equal(requests,(!old||hasToken)?1:0);
 };
 await verifySave(false);await verifySave(true);
 const start=html.indexOf("$('vkAccountCards').addEventListener('click',async e=>{"),end=html.indexOf('\n});',start);
 assert(start>=0&&end>start);
 let cb,legacy=0,newFlow=0;
 const sandbox={$:id=>id==='vkAccountCards'?{addEventListener:(_,f)=>{cb=f}}:id==='authMode'?{value:'autoVk'}:{value:''},vkAccounts:{active:1},vkAccountSwitching:false,openVkTokenTab:()=>legacy++,autoVkCardAuthorize:async(slot)=>{assert.equal(slot,1);newFlow++}};
 vm.runInNewContext(html.slice(start,end+4),sandbox);
 await cb({target:{closest:()=>({dataset:{vkAccountAction:'token',vkAccountSlot:'1'}})}});
 assert.equal(legacy,old?1:0);assert.equal(newFlow,old?0:1);
 if(!old){sandbox.vkAccounts.active=2;await cb({target:{closest:()=>({dataset:{vkAccountAction:'token',vkAccountSlot:'1'}})}});assert.equal(newFlow,1);}
 console.log(old?'Confirmed both regressions on exact baseline (new token could not save; Auto card opened legacy copy).':'PASS: Auto save does not consult the legacy token; Auto card dispatches new flow and rejects stale slot.');
}
(async()=>{await check(process.argv[2],true);await check(process.argv[3],false);})().catch(e=>{console.error(e);process.exit(1)});
