#!/usr/bin/env python3
"""Overlay on the accepted desktop-layout controller, not an OAuth change."""
import hashlib, pathlib, sys
root=pathlib.Path(sys.argv[1])
def read(path,sha):
    b=path.read_bytes()
    assert hashlib.sha256(b).hexdigest()==sha, f"unexpected input: {path}"
    return b.decode()
def once(s,old,new):
    assert s.count(old)==1, repr(old[:80])
    return s.replace(old,new,1)
p=root/'frontend/index.html'
s=read(p,'e12a070fe6fbe031d311dc374f0fac5529cdef4a4f1ad234974c60ee18781088')
# Retain original DOM IDs, labels, order, enabled/disabled states and actions.
s=once(s,'<div class="row"><button id="saveVkSettings">','<div class="row tunnel-session-actions"><button id="saveVkSettings">')
s=once(s,'</button></div><div class="row tunnel-session-actions"><button id="saveSettings"','</button><button id="saveSettings"')
css= """
/* Equal three-column tunnel controls; manual group uses centered 3+2. */
#page-settings .tunnel-session-actions,
#page-settings .manual-token .manual-actions{
 display:grid;grid-template-columns:repeat(6,minmax(0,1fr));grid-auto-rows:1fr;
 gap:10px;width:100%;min-width:0;margin:10px 0 0;align-items:stretch;
}
#page-settings .tunnel-session-actions>button,
#page-settings .manual-token .manual-actions>button{
 grid-column:span 2;box-sizing:border-box;width:100%;max-width:100%;
 min-width:0;min-height:54px;height:100%;margin:0;padding:8px 8px;
 border-radius:999px;font-size:14px;line-height:1.25;white-space:normal;
 overflow-wrap:anywhere;display:flex;align-items:center;justify-content:center;text-align:center;
}
#page-settings .tunnel-session-actions>:is(#saveVkSettings,#checkVkCalls){width:100%;min-width:0;max-width:100%;flex:none}
#page-settings .manual-token .manual-actions>button:nth-child(4){grid-column:2/span 2}
#page-settings .manual-token .manual-actions>button:nth-child(5){grid-column:4/span 2}
@media(max-width:700px){
 #page-settings .tunnel-session-actions,#page-settings .manual-token .manual-actions{gap:6px}
 #page-settings .tunnel-session-actions>button,#page-settings .manual-token .manual-actions>button{
  padding:7px 4px;font-size:clamp(10px,2.8vw,13px);min-height:60px;
 }
}
/* Fixed 4:3 Xvfb frame remains undistorted; the unused region is the modal
   surface, not a black noVNC letterbox. The inner screen is fitted below. */
#vkRemoteScreen{background:transparent}
#vkRemoteScreen>div{inset:auto;left:50%;top:50%;transform:translate(-50%,-50%);border-radius:10px;overflow:hidden}
"""
s=once(s,'</style>',css+'</style>')
s=once(s,'vkRemote=remote;remote.resizeSession=false;remote.clipViewport=false;remote.scaleViewport=true;',
       "vkRemote=remote;remote.resizeSession=false;remote.clipViewport=false;remote.background='transparent';remote.scaleViewport=true;")
s=once(s,"const viewport=screen.firstElementChild;if(viewport){viewport.style.width=w+'px';viewport.style.height=h+'px'}",
       "const viewport=screen.firstElementChild;if(viewport){const scale=Math.min(w/1024,h/768);viewport.style.width=(1024*scale)+'px';viewport.style.height=(768*scale)+'px'}")
p.write_text(s)
p=root/'vk-browser-runtime.py'
s=read(p,'be985f165cf245edf3a77cbedc5e1fdc77efd7e8ad7eb35f6f54a05ed17ac9d0')
s=once(s,'        return WebKit2.WebContext.new_ephemeral()',
       '        context = WebKit2.WebContext.new_ephemeral()\n        context.set_preferred_languages(["ru-RU", "ru", "en"])\n        return context')
s=once(s,'    return context\n\n\ndef main():',
       '    context.set_preferred_languages(["ru-RU", "ru", "en"])\n    return context\n\n\ndef main():')
s=once(s,'def main():',"""def install_navigation(Gtk, view, layout, spec):
    # Native navigation controls, independent of the site's markup.
    # Login can return to its configured entry without clearing data.
    # OAuth is never restarted by a history fallback.
    navigation = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    navigation.set_border_width(4)
    back = Gtk.Button(label="← Назад")
    navigation.pack_start(back, False, False, 0)
    def return_to_previous(_):
        if view.can_go_back():
            view.go_back()
        elif spec.get("start_url") and not spec.get("authorize_url"):
            view.load_uri(spec["start_url"])
    back.connect("clicked", return_to_previous)
    layout.pack_start(navigation, False, False, 0)
    layout.reorder_child(navigation, 0)
    def update_navigation(*_):
        back.set_sensitive(view.can_go_back() or bool(spec.get("start_url") and not spec.get("authorize_url")))
    view.connect("load-changed", update_navigation)
    update_navigation()
    return back


def main():""")
s=once(s,'        authorization_started = False\n        if spec.get("authorize_url"):',
       '        authorization_started = False\n        install_navigation(Gtk, view, layout, spec)\n        if spec.get("authorize_url"):')
p.write_text(s)
