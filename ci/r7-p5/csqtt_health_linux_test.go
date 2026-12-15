//go:build linux

package main

import (
 "context"
 "encoding/json"
 "net"
 "net/http"
 "net/http/httptest"
 "strings"
 "sync/atomic"
 "testing"
 "time"
)
func TestCoreHealthTelemetryIsSessionScoped(t *testing.T) {
 var h coreHealthTracker
 now:=time.Now()
 h.started(42)
 if h.observe(42,"ordinary log",now){t.Fatal("ordinary log consumed")}
 for _, line:=range []string{
  `__CSQTT_EVENT__|STATS|{"active":4,"bytes_up":123,"bytes_down":456}`,
  `__CSQTT_EVENT__|WORKERS|{"workers":10}`,
  `__CSQTT_EVENT__|CALL_UNAVAILABLE|{"hash":"synthetic-private-hash","code":951}`,
  `__CSQTT_EVENT__|ERROR|{"message":"synthetic-private-message"}`,
 } {
  if !h.observe(42,line,now){t.Fatal("event not consumed")}
 }
 if !h.observe(42,coreHealthEventPrefix+"invalid",now){t.Fatal("malformed event not consumed")}
 h.observe(41,`__CSQTT_EVENT__|STATS|{"active":100,"bytes_up":0,"bytes_down":0}`,now)
 h.observe(42,`__CSQTT_EVENT__|STATS|{"active":-1,"bytes_up":0,"bytes_down":0}`,now)
 s:=h.snapshot(now)
 if s.Active==nil||*s.Active!=4||s.ServerLimit==nil||*s.ServerLimit!=10||!s.StatsFresh||s.Issue!="ERROR"{t.Fatalf("bad snapshot: %+v",s)}
 if h.snapshot(now.Add(16*time.Second)).StatsFresh {t.Fatal("stale stats considered fresh")}
 b,_:=json.Marshal(s);if strings.Contains(string(b),"synthetic-private"){t.Fatal("secret leaked")}
 h.stopped(41);if h.snapshot(now).PID!=42{t.Fatal("foreign stop")}
 h.stopped(42);if h.snapshot(now).PID!=0||h.snapshot(now).Active!=nil{t.Fatal("old session retained")}
}
func TestCoreHealthProbeSingleFlightAndGeneration(t *testing.T) {
 var h coreHealthTracker
 now:=time.Now()
 if _,ok:=h.beginProbe(now);ok{t.Fatal("probe without client")}
 h.started(1);gen,ok:=h.beginProbe(now);if !ok{t.Fatal("probe not admitted")}
 if _,ok=h.beginProbe(now.Add(time.Minute));ok{t.Fatal("parallel probe")}
 h.stopped(1);h.started(2)
 if h.finishProbe(gen,coreHealthProbeResult{OK:true}){t.Fatal("stale result accepted")}
 if h.snapshot(now).Probe!=nil{t.Fatal("stale result leaked")}
 if _,ok=h.beginProbe(now);ok{t.Fatal("cooldown ignored")}
 gen,ok=h.beginProbe(now.Add(coreHealthProbeInterval));if !ok{t.Fatal("new probe refused")}
 if !h.finishProbe(gen,coreHealthProbeResult{OK:true}){t.Fatal("current result discarded")}
}
func TestCoreHealthHTTPSProbeReallyUsesSOCKS(t *testing.T) {
 var requests,dials atomic.Int32
 target:=httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter,r *http.Request){
  requests.Add(1);w.Write([]byte("synthetic HTTPS response"))
 }))
 defer target.Close()
 socks:=NewSocks5Server("127.0.0.1:0")
 socks.dialTCPOverride=func(addr string)(net.Conn,error){dials.Add(1);return net.DialTimeout("tcp",addr,time.Second)}
 if err:=socks.Start();err!=nil{t.Fatal(err)}
 defer socks.Stop()
 address:=socks.Status().Address
 tlsConfig:=target.Client().Transport.(*http.Transport).TLSClientConfig.Clone()
 ctx,cancel:=context.WithTimeout(context.Background(),5*time.Second);defer cancel()
 result:=probeThroughCoreSocks(ctx,address,target.URL,tlsConfig)
 if !result.OK||requests.Load()!=1||dials.Load()!=1{t.Fatalf("probe failed: %+v requests=%d dials=%d",result,requests.Load(),dials.Load())}
 socks.Stop()
 result=probeThroughCoreSocks(ctx,address,target.URL,tlsConfig)
 if result.OK||requests.Load()!=1{t.Fatal("direct fallback after SOCKS stop")}
}
func TestCoreHealthAPIRefusesOfflineAndRemoteProbe(t *testing.T) {
 mux:=http.NewServeMux();registerCoreHealth(mux,&App{},nil)
 for _,tc:=range []struct{method,path,remote,origin string; want int}{
  {"GET","/health/status","127.0.0.1:1000","",200},
  {"GET","/health/probe","127.0.0.1:1000","",405},
  {"POST","/health/probe","127.0.0.1:1000","http://panel",409},
  {"POST","/health/probe","127.0.0.1:1000","http://evil",403},
  {"GET","/health/status","8.8.8.8:1000","",403},
 } {
  r:=httptest.NewRequest(tc.method,"http://panel"+tc.path,nil);r.RemoteAddr=tc.remote;r.Header.Set("Origin",tc.origin)
  w:=httptest.NewRecorder();mux.ServeHTTP(w,r)
  if w.Code!=tc.want{t.Fatalf("%s %s: %d want %d",tc.method,tc.path,w.Code,tc.want)}
 }
}
