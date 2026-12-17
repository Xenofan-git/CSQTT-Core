"""Local WebKitGTK fixture using actual language negotiation and native history."""
import importlib.util,sys,threading,os,tempfile
from http.server import HTTPServer,BaseHTTPRequestHandler
import gi
gi.require_version("Gtk","3.0");gi.require_version("WebKit2","4.1")
from gi.repository import Gtk,WebKit2,GLib
spec=importlib.util.spec_from_file_location('runtime',sys.argv[1])
runtime=importlib.util.module_from_spec(spec);spec.loader.exec_module(runtime)
seen=[]
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        seen.append((self.path,self.headers.get('Accept-Language','')))
        self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(b'<html>fixture</html>')
    def log_message(self,*_): pass
server=HTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)
ctx=runtime.browser_context(WebKit2,None,'')
view=WebKit2.WebView.new_with_context(ctx)
window=Gtk.Window();layout=Gtk.Box(orientation=Gtk.Orientation.VERTICAL);window.add(layout);layout.pack_start(view,True,True,0)
button=runtime.install_navigation(Gtk,view,layout,{'start_url':url+'/login'})
window.show_all()
stages=[];errors=[]
def loaded(v,event):
    if event!=WebKit2.LoadEvent.FINISHED:return
    try:
        path=v.get_uri().split(url,1)[-1]
        stages.append(path)
        if stages==['/login']: v.load_uri(url+'/languages')
        elif stages==['/login','/languages']:
            assert v.can_go_back() and button.get_sensitive()
            button.clicked()
        elif stages==['/login','/languages','/login']:
            assert seen[0][1].lower().startswith('ru'),seen
            Gtk.main_quit()
        else: raise RuntimeError(stages)
    except Exception as e: errors.append(repr(e));Gtk.main_quit()
view.connect('load-changed',loaded)
GLib.timeout_add_seconds(20,lambda:(errors.append('timeout'),Gtk.main_quit(),False)[-1])
view.load_uri(url+'/login');Gtk.main()
server.shutdown()
assert not errors,errors
assert stages==['/login','/languages','/login'],stages
print('WEBKIT_LANGUAGE_AND_HISTORY_PASS',seen[0][1],stages)
