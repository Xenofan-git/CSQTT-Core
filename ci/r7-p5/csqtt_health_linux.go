//go:build linux

package main

import (
 "context"
 "crypto/tls"
 "encoding/json"
 "io"
 "net"
 "net/http"
 "net/url"
 "strings"
 "sync"
 "time"
)

// Read-only telemetry. No health observation is allowed to restart the
// client, create a call, change a route or change provider credentials.
const coreHealthProbeURL = "https://example.com/"
const coreHealthEventPrefix = "__CSQTT_EVENT__|"
const coreHealthProbeInterval = 15 * time.Second

type coreHealthProbeResult struct {
 OK bool `json:"ok"`
 Status string `json:"status"`
 LatencyMS int64 `json:"latencyMs"`
 CheckedAt int64 `json:"checkedAt"`
}
type coreHealthSnapshot struct {
 PID int `json:"pid"`
 Active *int64 `json:"active"`
 BytesUp *int64 `json:"bytesUp"`
 BytesDown *int64 `json:"bytesDown"`
 ServerLimit *int64 `json:"serverLimit"`
 StatsAt int64 `json:"statsAt"`
 StatsFresh bool `json:"statsFresh"`
 Issue string `json:"issue"`
 SocksListening bool `json:"socksListening"`
 SingBoxRunning bool `json:"singBoxRunning"`
 Probe *coreHealthProbeResult `json:"probe"`
}
type coreHealthTracker struct {
 mu sync.Mutex
 state coreHealthSnapshot
 generation uint64
 probeBusy bool
 lastProbe time.Time
}
func enableCoreHealthEvents(env []string) []string {
 result:=make([]string,0,len(env)+1)
 for _, item:=range env {
  if !strings.HasPrefix(item,"CSQTT_EVENTS=") { result=append(result,item) }
 }
 return append(result,"CSQTT_EVENTS=1")
}
func (h *coreHealthTracker) started(pid int) {
 h.mu.Lock(); defer h.mu.Unlock()
 h.generation++
 h.state=coreHealthSnapshot{PID:pid}
}
func (h *coreHealthTracker) stopped(pid int) {
 h.mu.Lock(); defer h.mu.Unlock()
 if h.state.PID==pid {
  h.generation++
  h.state=coreHealthSnapshot{}
 }
}
// Consume all event records, including malformed and future kinds, without
// forwarding raw provider messages, hashes, routes or credentials to UI logs.
func (h *coreHealthTracker) observe(pid int, line string, now time.Time) bool {
 at:=strings.Index(line,coreHealthEventPrefix)
 if at<0 { return false }
 data:=line[at+len(coreHealthEventPrefix):]
 if len(data)>65536 { return true }
 kind,payload,ok:=strings.Cut(data,"|")
 if !ok { return true }
 h.mu.Lock(); defer h.mu.Unlock()
 if pid<=0 || pid!=h.state.PID { return true }
 switch kind {
 case "STATS":
  var p struct {
   Active *int64 `json:"active"`
   Up *int64 `json:"bytes_up"`
   Down *int64 `json:"bytes_down"`
  }
  if json.Unmarshal([]byte(payload),&p)==nil && p.Active!=nil && p.Up!=nil && p.Down!=nil &&
    *p.Active>=0 && *p.Active<=1000 && *p.Up>=0 && *p.Down>=0 {
   h.state.Active=p.Active; h.state.BytesUp=p.Up; h.state.BytesDown=p.Down
   h.state.StatsAt=now.UnixMilli()
  }
 case "WORKERS":
  var p struct { Workers *int64 `json:"workers"` }
  if json.Unmarshal([]byte(payload),&p)==nil && p.Workers!=nil && *p.Workers>=0 && *p.Workers<=1000 {
   h.state.ServerLimit=p.Workers
  }
 case "NETWORK_SUSPECT","TUN_LOST","CALL_UNAVAILABLE","ERROR","SERVER_RESTART","ACTIVE_ZERO":
  h.state.Issue=kind
 case "NETWORK_RECOVERED":
  if h.state.Issue=="NETWORK_SUSPECT" { h.state.Issue="" }
 }
 return true
}
func (h *coreHealthTracker) snapshot(now time.Time) coreHealthSnapshot {
 h.mu.Lock(); defer h.mu.Unlock()
 out:=h.state
 out.StatsFresh=out.PID>0 && out.StatsAt>0 && now.UnixMilli()>=out.StatsAt && now.UnixMilli()-out.StatsAt<=15000
 return out
}
func (h *coreHealthTracker) beginProbe(now time.Time) (uint64,bool) {
 h.mu.Lock(); defer h.mu.Unlock()
 if h.state.PID<=0 || h.probeBusy || (!h.lastProbe.IsZero() && now.Sub(h.lastProbe)<coreHealthProbeInterval) {
  return 0,false
 }
 h.probeBusy=true
 h.lastProbe=now
 return h.generation,true
}
func (h *coreHealthTracker) finishProbe(generation uint64,result coreHealthProbeResult) bool {
 h.mu.Lock(); defer h.mu.Unlock()
 h.probeBusy=false
 if h.generation!=generation || h.state.PID<=0 { return false }
 h.state.Probe=&result
 return true
}
func coreHealthStatus(app *App, singBox *SingBoxManager) coreHealthSnapshot {
 var out coreHealthSnapshot
 if app!=nil {
  out=app.health.snapshot(time.Now())
  if app.socksLocal!=nil {
   s:=app.socksLocal.Status()
   out.SocksListening=s.Listening && s.Address=="127.0.0.1:12500"
  }
 }
 if singBox!=nil { out.SingBoxRunning=singBox.Status().Running }
 return out
}

// Explicit test of actual HTTPS payload via the selected SOCKS server. The
// production caller supplies only the fixed loopback listener and fixed URL.
// No redirects, direct fallback, credentials, response body or error text.
func probeThroughCoreSocks(ctx context.Context, address,target string, tlsConfig *tls.Config) coreHealthProbeResult {
 start:=time.Now()
 result:=coreHealthProbeResult{Status:"transport_error",CheckedAt:start.UnixMilli()}
 host,_,err:=net.SplitHostPort(address)
 if err!=nil || net.ParseIP(host)==nil || !net.ParseIP(host).IsLoopback() {
  result.Status="invalid_proxy";return result
 }
 u,err:=url.Parse(target)
 if err!=nil || u.Scheme!="https" || u.Host=="" || u.User!=nil {
  result.Status="invalid_target";return result
 }
 transport:=&http.Transport{
  Proxy:http.ProxyURL(&url.URL{Scheme:"socks5",Host:address}),
  DialContext:(&net.Dialer{Timeout:4*time.Second}).DialContext,
  TLSClientConfig:tlsConfig, TLSHandshakeTimeout:5*time.Second,
  ResponseHeaderTimeout:5*time.Second, DisableKeepAlives:true,
  MaxResponseHeaderBytes:32768,
 }
 defer transport.CloseIdleConnections()
 client:=&http.Client{Transport:transport,Timeout:10*time.Second,CheckRedirect:func(*http.Request,[]*http.Request)error{return http.ErrUseLastResponse}}
 req,err:=http.NewRequestWithContext(ctx,http.MethodGet,u.String(),nil)
 if err!=nil { return result }
 resp,err:=client.Do(req)
 if err!=nil { return result }
 defer resp.Body.Close()
 if resp.StatusCode!=http.StatusOK { result.Status="http_status";return result }
 var b [1]byte
 if _,err=io.ReadFull(resp.Body,b[:]);err!=nil { result.Status="empty_response";return result }
 result.OK=true
 result.Status="ok"
 result.LatencyMS=time.Since(start).Milliseconds()
 return result
}
func registerCoreHealth(mux *http.ServeMux,app *App,singBox *SingBoxManager) {
 mux.HandleFunc("/health/status",func(w http.ResponseWriter,r *http.Request){
  if !method(w,r,http.MethodGet) {return}
  if !privateClient(r) {http.Error(w,"forbidden",http.StatusForbidden);return}
  writeJSON(w,coreHealthStatus(app,singBox))
 })
 mux.HandleFunc("/health/probe",func(w http.ResponseWriter,r *http.Request){
  if !method(w,r,http.MethodPost) {return}
  if !privateClient(r)||!panelSameOrigin(r) {http.Error(w,"forbidden",http.StatusForbidden);return}
  status:=coreHealthStatus(app,singBox)
  if app==nil||status.PID<=0||!status.SocksListening {
   http.Error(w,"CSQTT SOCKS5 unavailable",http.StatusConflict);return
  }
  generation,ok:=app.health.beginProbe(time.Now())
  if !ok {http.Error(w,"probe busy or recently requested",http.StatusTooManyRequests);return}
  ctx,cancel:=context.WithTimeout(r.Context(),10*time.Second)
  defer cancel()
  result:=probeThroughCoreSocks(ctx,"127.0.0.1:12500",coreHealthProbeURL,nil)
  if !app.health.finishProbe(generation,result) {http.Error(w,"client session changed",http.StatusConflict);return}
  writeJSON(w,result)
 })
}
