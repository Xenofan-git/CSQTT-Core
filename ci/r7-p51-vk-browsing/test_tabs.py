"""Actual Debian WebKitGTK, isolated HTTPS fixture, GTK click-driven popups."""
import importlib.util,sys,threading,ssl,subprocess,tempfile,time
from http.server import HTTPServer,BaseHTTPRequestHandler
import gi
gi.require_version('Gtk','3.0');gi.require_version('WebKit2','4.1')
from gi.repository import Gtk,WebKit2,GLib,Gio
spec=importlib.util.spec_from_file_location('runtime',sys.argv[1]);runtime=importlib.util.module_from_spec(spec);spec.loader.exec_module(runtime)
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        bodies={'/login': '<button style="width:220px;height:80px" onclick="window.open(\'about:blank\').location=\'/child\'">Open account</button><a href="/next">Next</a>', '/child':'<button style="width:220px;height:80px" onclick="window.close()">Close child</button>', '/next':'<p>Next</p>'}
        self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(bodies.get(self.path,'').encode())
    def log_message(self,*_): pass
with tempfile.TemporaryDirectory() as td:
    cert,key=td+'/cert.pem',td+'/key.pem'
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=127.0.0.1','-addext','subjectAltName=IP:127.0.0.1','-keyout',key,'-out',cert],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    server=HTTPServer(('127.0.0.1',0),Handler);tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);tls.load_cert_chain(cert,key);server.socket=tls.wrap_socket(server.socket,server_side=True)
    threading.Thread(target=server.serve_forever,daemon=True).start();url='https://127.0.0.1:'+str(server.server_port)
    ctx=runtime.browser_context(WebKit2,None,'');ctx.allow_tls_certificate_for_host(Gio.TlsCertificate.new_from_file(cert),'127.0.0.1')
    view=WebKit2.WebView.new_with_context(ctx);window=Gtk.Window();window.set_default_size(1024,768);layout=Gtk.Box(orientation=Gtk.Orientation.VERTICAL);window.add(layout)
    events=[]
    def configure(v):
        def policy(_,decision,kind):
            if kind in (WebKit2.PolicyDecisionType.NAVIGATION_ACTION,WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION) and not runtime.allowed_navigation(decision.get_navigation_action().get_request().get_uri()):
                decision.ignore();return True
            return False
        v.connect('decide-policy',policy)
    tabs=runtime.LoginTabs(Gtk,WebKit2,layout,view,url+'/login',configure,events.append);window.show_all();view.load_uri(url+'/login')
    stage=0;errors=[];started=time.monotonic()
    def click(v):
        # use actual X11 mouse input (a real WebKit user gesture)
        origin=window.get_window().get_origin();x,y=origin[-2:]
        vx,vy=v.translate_coordinates(window,0,0)[-2:]
        subprocess.run(['xdotool','mousemove',str(x+vx+55),str(y+vy+45),'click','1'],check=True)
    def ready(v,path):return v is not None and not v.is_loading() and v.get_uri()==url+path
    def step():
        global stage
        try:
            if time.monotonic()-started>40:raise RuntimeError('timeout stage '+str(stage))
            if stage==0 and ready(view,'/login'):
                click(view);stage=1
            elif stage==1 and len(tabs.pages)==2 and ready(tabs.active(),'/child'):
                assert tabs.active() is not view and tabs.active().get_context()==view.get_context()
                assert tabs.active().get_uri()==url+'/child' and view.get_uri()==url+'/login'
                click(tabs.active());stage=2
            elif stage==2 and len(tabs.pages)==1:
                assert tabs.active() is view;tabs.close(view);assert len(tabs.pages)==1
                view.load_uri(url+'/next');stage=3
            elif stage==3 and ready(view,'/next'):
                assert tabs.back.get_sensitive();tabs.back.clicked();stage=4
            elif stage==4 and ready(view,'/login'):
                assert tabs.forward.get_sensitive();tabs.forward.clicked();stage=5
            elif stage==5 and ready(view,'/next'):
                tabs.home.clicked();stage=6
            elif stage==6 and ready(view,'/login'):
                print('WEBKIT_RELATED_POPUP_CLOSE_HISTORY_PASS',flush=True);Gtk.main_quit();return False
            return True
        except Exception as e:errors.append(repr(e));Gtk.main_quit();return False
    GLib.timeout_add(200,step);Gtk.main();server.shutdown();assert not errors,errors;assert stage==6,stage
