//go:build linux

package main

import (
 "context"
 "errors"
 "net"
 "strings"
 "testing"
 "time"
)
func TestR7P51RefusesNonTunnelDestinations(t *testing.T) {
 for _, raw := range []string{"::1","2001:db8::1","127.0.0.1","169.254.2.3","224.0.0.1","255.255.255.255","0.0.0.0","192.168.4.5","192.168.5.6"} {
  if _,err:=socksTunnelDestination(net.ParseIP(raw));err==nil{t.Fatalf("allowed non-tunnel destination %s",raw)}
  if socksSafeDNSServer(net.ParseIP(raw)){t.Fatalf("allowed non-tunnel DNS %s",raw)}
 }
 if _,err:=socksTunnelDestination(net.ParseIP("192.0.2.10"));err!=nil{t.Fatal(err)}
 if !socksSafeDNSServer(net.ParseIP("192.0.2.53")){t.Fatal("valid fixture DNS rejected")}
 if _,err:=resolveTCPAddrMarked(context.Background(),"fixture.invalid:443");!errors.Is(err,errSocksDNSUnavailable){t.Fatalf("TCP DNS fallback: %v",err)}
 if _,err:=resolveUDPAddrMarked("fixture.invalid:53");!errors.Is(err,errSocksDNSUnavailable){t.Fatalf("UDP DNS fallback: %v",err)}
}
func TestR7P51GenerationRejectsLateEvents(t *testing.T){
 var h coreHealthTracker
 now:=time.Now()
 old:=h.started(44); current:=h.started(44)
 valid:=`__CSQTT_EVENT__|STATS|{"active":3,"bytes_up":0,"bytes_down":0}`
 if consumed,ready:=h.observeSession(44,old,valid,now);!consumed||ready{t.Fatal("stale event escaped or signalled ready")}
 if h.snapshot(now).Active!=nil{t.Fatal("old event changed new state")}
 if consumed,ready:=h.observeSession(44,current,`__CSQTT_EVENT__|STATS|{"active":3}`,now);!consumed||ready{t.Fatal("incomplete event signalled ready")}
 if consumed,ready:=h.observeSession(44,current,valid,now);!consumed||!ready{t.Fatal("valid event not ready")}
 h.stoppedSession(44,old);if !h.currentSession(44,current){t.Fatal("old stop erased current session")}
}
func TestR7P51OAuthRequiresExplicitScope(t *testing.T){
 env:=map[string]string{"CSQTT_VK_CALLS_APPROVED":"yes"}
 get:=func(k string)string{return env[k]}
 if vkTokenActionApprovedFromEnv(get){t.Fatal("empty scope accepted")}
 env["CSQTT_VK_SCOPE"]="synthetic.one synthetic.two"
 if vkTokenActionApprovedFromEnv(get){t.Fatal("missing approval accepted")}
 env["CSQTT_VK_APPROVED_SCOPE"]="synthetic.one"
 if vkTokenActionApprovedFromEnv(get){t.Fatal("partial approval accepted")}
 env["CSQTT_VK_APPROVED_SCOPE"]="synthetic.one synthetic.two"
 if !vkTokenActionApprovedFromEnv(get){t.Fatal("matching explicit scopes rejected")}
 env["CSQTT_VK_SCOPE"]="synthetic.one synthetic.one"
 if vkTokenActionApprovedFromEnv(get){t.Fatal("duplicate scope accepted")}
}
func TestR7P51ProbeRefusesUnconfirmedPolicy(t *testing.T){
 calls:=0
 query:=func(ctx context.Context,args ...string)(string,error){
  switch strings.Join(args," "){
  case "-4 -o route show table 202 exact 0.0.0.0/0":return "default dev csqtt0 scope link\n",nil
  case "-4 -o rule show pref 22015":return "22015: from all fwmark 0x4d53/0xffff lookup 202\n",nil
  case "-4 -o rule show pref 22016":return "22016: from all fwmark 0x4d53/0xffff unreachable\n",nil
  case "-6 -o rule show pref 22015":return "22015: from all fwmark 0x4d53/0xffff unreachable\n",nil
  default:return "",errors.New("unexpected query")
  }
 }
 probe:=func(context.Context)coreHealthProbeResult{calls++;return coreHealthProbeResult{OK:true,Status:"ok"}}
 missing:=func(context.Context,...string)(string,error){return "",nil}
 if r:=probeWithRouteConfirmation(context.Background(),true,missing,probe);r.OK||calls!=0{t.Fatal("probe used absent policy")}
 if r:=probeWithRouteConfirmation(context.Background(),true,query,probe);!r.OK||r.Path!="policy_confirmed"||calls!=1{t.Fatalf("valid policy not confirmed: %+v",r)}
 if tunDefaultRouteUsable("default dev csqtt0 linkdown\n")||tunDefaultRouteUsable("default dev eth0\n"){t.Fatal("unsafe route accepted")}
}
func TestR7P51PolicyInstallRollbackAndOwnership(t *testing.T){
 logPath:=installTunCommandShims(t,"")
 app:=tunTestApp()
 if err:=app.tun.installSocksPolicyLocked();err!=nil{t.Fatal(err)}
 log:=readTunCommandLog(t,logPath)
 g4,g6,l:=strings.Index(log,"SUDO "+socksRuleGuard4Add),strings.Index(log,"SUDO "+socksRuleGuard6Add),strings.Index(log,"SUDO "+socksRuleLookupAdd)
 if g4<0||g6<=g4||l<=g6||!app.tun.socksPolicyActive.Load(){t.Fatalf("guards must precede lookup: %s",log)}
 if err:=app.tun.removeSocksPolicyLocked();err!=nil{t.Fatal(err)}
 log=readTunCommandLog(t,logPath)
 dl,d4,d6:=strings.Index(log,"SUDO "+socksRuleLookupDel),strings.Index(log,"SUDO "+socksRuleGuard4Del),strings.Index(log,"SUDO "+socksRuleGuard6Del)
 if dl<0||d4<=dl||d6<=dl||app.tun.socksPolicyActive.Load(){t.Fatalf("lookup must be removed before guards: %s",log)}
}
func TestR7P51PolicyPartialFailureRollsBack(t *testing.T){
 logPath:=installTunCommandShims(t,socksRuleLookupAdd)
 app:=tunTestApp()
 if err:=app.tun.installSocksPolicyLocked();err==nil{t.Fatal("partial policy accepted")}
 log:=readTunCommandLog(t,logPath)
 if app.tun.socksPolicyActive.Load()||app.tun.socksGuard4Created||app.tun.socksGuard6Created||app.tun.socksRuleCreated{t.Fatal("ownership left after rollback")}
 if !strings.Contains(log,"SUDO "+socksRuleGuard4Del)||!strings.Contains(log,"SUDO "+socksRuleGuard6Del){t.Fatalf("missing guard rollback: %s",log)}
}
