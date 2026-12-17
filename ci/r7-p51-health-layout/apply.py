"""Align desktop Smart Health Monitor with the actual left navigation card."""
from pathlib import Path
import sys

path = Path(sys.argv[1]) / "frontend/index.html"
source = path.read_text()
css_anchor = "/* Compact only the requested tunnel fields, preserving labels and control behavior. */"
css = """/* Desktop dashboard: align health card to the nav and center the power button. */
#page-connect .connect-status{display:contents}
#page-connect #coreHealthCard :is(h2,.statusline,.row strong,.secondary){
  color:var(--muted);
}
@media(min-width:1024px){
  #page-connect.active{
    display:grid;
    grid-template-columns:minmax(0,1fr) minmax(0,1.25fr);
    gap:0 var(--csqtt-sidebar-gap);
    align-items:start;
    padding-top:16px;
  }
  #page-connect .connect-hero{
    display:grid;
    grid-template-rows:minmax(0,1fr) auto minmax(0,1fr);
    justify-items:center;
    align-items:start;
    width:100%;
    height:var(--csqtt-health-menu-height,432px);
    min-height:0;
    min-width:0;
    margin:0;
    padding:0;
  }
  #page-connect .connect-hero>.power{grid-row:2;align-self:center}
  #page-connect .connect-status{display:flex;flex-direction:column;align-items:center;grid-row:3;min-width:0}
  #page-connect #coreHealthCard{
    align-self:start;
    width:100%;
    height:var(--csqtt-health-menu-height,432px);
    min-height:0;
    min-width:0;
    margin-block:0;
    padding:18px 20px;
    overflow-y:auto;
    overflow-wrap:anywhere;
  }
  #page-connect #coreHealthCard h2{margin-bottom:10px}
  #page-connect #coreHealthCard .statusline{margin-bottom:5px}
  #page-connect #coreHealthCard>.row{
    display:grid;
    grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);
    gap:8px;
    padding-block:1px;
    font-size:14px;
    line-height:1.35;
  }
  #page-connect #coreHealthCard>.field{margin:10px 0 0;gap:5px}
  #page-connect #coreHealthCard #healthProbe{min-height:44px;padding:8px 12px}
  #page-connect #coreHealthCard>.field small{line-height:1.35}
}
@media(min-width:1024px) and (max-height:430px){
  #page-connect .connect-hero{display:flex;justify-content:center;min-height:260px;padding-block:12px}
}
"""
assert source.count(css_anchor) == 1
source = source.replace(css_anchor, css + css_anchor, 1)
old_status = '</button><div id="connState" class="bigstate">Проверка состояния…</div><div id="connMessage" class="muted connect-timer">00:00:00</div><div class="metrics"'
new_status = '</button><div class="connect-status"><div id="connState" class="bigstate">Проверка состояния…</div><div id="connMessage" class="muted connect-timer">00:00:00</div></div><div class="metrics"'
assert source.count(old_status) == 1
source = source.replace(old_status, new_status, 1)
old = """ const desktop=window.matchMedia('(min-width:1024px)');
 const place=()=>{const parent=desktop.matches?sidebar:header;if(status.parentElement!==parent)parent.appendChild(status);};
 place();if(desktop.addEventListener)desktop.addEventListener('change',place);else desktop.addListener(place);"""
new = """ const desktop=window.matchMedia('(min-width:1024px)');
 const nav=sidebar.querySelector('.tabs'),health=document.getElementById('coreHealthCard'),connect=document.getElementById('page-connect');
 const alignHealth=()=>{
   if(!health||!nav||!connect)return;
   if(desktop.matches)connect.style.setProperty('--csqtt-health-menu-height',nav.getBoundingClientRect().height+'px');
   else connect.style.removeProperty('--csqtt-health-menu-height');
 };
 const place=()=>{const parent=desktop.matches?sidebar:header;if(status.parentElement!==parent)parent.appendChild(status);alignHealth();};
 place();if(desktop.addEventListener)desktop.addEventListener('change',place);else desktop.addListener(place);
 if(nav&&typeof ResizeObserver==='function')new ResizeObserver(alignHealth).observe(nav);
 window.addEventListener('resize',alignHealth,{passive:true});"""
assert source.count(old) == 1
source = source.replace(old,new,1)
path.write_text(source)
print("R7-P5.1 desktop Health Monitor alignment applied")
