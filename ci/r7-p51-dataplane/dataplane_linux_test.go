//go:build linux

package main

import (
 "context"
 "encoding/binary"
 "fmt"
 "io"
 "net"
 "os"
 "os/exec"
 "path/filepath"
 "strings"
 "testing"
 "time"
)
func TestR7P51DataPlaneIsolated(t *testing.T) {
 if os.Getenv("CSQTT_P51_DATA_PLANE")!="1" {t.Skip("requires disposable private network namespaces")}
 self,err:=os.Readlink("/proc/self/ns/net");if err!=nil{t.Fatal(err)}
 init,err:=os.Readlink("/proc/1/ns/net");if err!=nil{t.Fatal(err)}
 if self==init{t.Fatal("refusing host network")}
 ifaces,err:=net.Interfaces();if err!=nil{t.Fatal(err)}
 if len(ifaces)!=3{t.Fatalf("unexpected interfaces: %v",ifaces)}
 for _,iface:=range ifaces{if iface.Name!="lo"&&iface.Name!="csqtt0"&&iface.Name!="decoy0"{t.Fatal("unexpected interface")}}
 ip:=func(args ...string){t.Helper();out,err:=exec.Command("ip",args...).CombinedOutput();if err!=nil{t.Fatalf("ip %v: %v %s",args,err,out)}}
 for _,rule:=range []string{socksRuleGuard4Add,socksRuleGuard6Add,socksRuleLookupAdd}{ip(strings.Fields(rule)[1:]...)}
 if err:=verifySocksKernelPolicy(context.Background(),nil);err!=nil{t.Fatal(err)}
 const tcpTarget="203.0.113.80:18080"
 const udpTarget="203.0.113.80:18081"
 const hostname="fixture.p51.test."
 echo:=func(c net.Conn,want string){t.Helper();defer c.Close();c.SetDeadline(time.Now().Add(4*time.Second));if _,e:=c.Write([]byte("hello"));e!=nil{t.Fatal(e)};b:=make([]byte,len(want));if _,e:=io.ReadFull(c,b);e!=nil||string(b)!=want{t.Fatalf("echo: %q, %v, want %q",b,e,want)}}
 direct,err:=net.DialTimeout("tcp4",tcpTarget,3*time.Second);if err!=nil{t.Fatal(err)};echo(direct,"DECOY:hello")
 fixtureDir:=os.Getenv("CSQTT_P51_FIXTURE_DIR")
 hits:=func(label string)string{b,e:=os.ReadFile(filepath.Join(fixtureDir,label+".hits"));if e!=nil&&!os.IsNotExist(e){t.Fatal(e)};return string(b)}
 decoyBefore:=hits("DECOY")
 if decoyBefore!="TCP\n"{t.Fatalf("decoy control path not established: %q",decoyBefore)}
 s:=NewSocks5Server("127.0.0.1:0")
 if s.SetTunnelDNS([]net.IP{net.ParseIP("203.0.113.53")})!=1{t.Fatal("fixture DNS refused")}
 if err=s.Start();err!=nil{t.Fatal(err)}
 defer s.Stop()
 clientAddr:=s.Status().Address
 handshake:=func()net.Conn{t.Helper();c,e:=net.DialTimeout("tcp4",clientAddr,3*time.Second);if e!=nil{t.Fatal(e)};c.SetDeadline(time.Now().Add(20*time.Second));socks5Handshake(t,c);return c}
 request:=func(host string,port int)[]byte{var b []byte;if v:=net.ParseIP(host).To4();v!=nil{b=append([]byte{1},v...)}else if v:=net.ParseIP(host);v!=nil{b=append([]byte{4},v.To16()...)}else{b=append([]byte{3,byte(len(host))},[]byte(host)...)};return append(b,byte(port>>8),byte(port))}
 connect:=func(host string,want bool)net.Conn{t.Helper();c:=handshake();p:=append([]byte{5,1,0},request(host,18080)...);if _,e:=c.Write(p);e!=nil{c.Close();t.Fatal(e)};b:=make([]byte,10);if _,e:=io.ReadFull(c,b);e!=nil{c.Close();t.Fatal(e)};if (b[1]==0)!=want{c.Close();t.Fatalf("CONNECT %s: %v, success wanted %v",host,b,want)};if !want{c.Close();return nil};return c}
 echo(connect("203.0.113.80",true),"TUN:hello")
 echo(connect(hostname,true),"TUN:hello")
 // Exercise the real RFC1928 UDP association and domain resolution.
 control:=handshake()
 defer control.Close()
 if _,err=control.Write([]byte{5,3,0,1,0,0,0,0,0,0});err!=nil{t.Fatal(err)}
 b:=make([]byte,10);if _,err=io.ReadFull(control,b);err!=nil||b[1]!=0{t.Fatalf("UDP ASSOCIATE: %v %v",b,err)}
 relayIP:=net.IP(b[4:8]);if relayIP.IsUnspecified(){relayIP=net.ParseIP("127.0.0.1").To4()}
 relay,err:=net.DialUDP("udp4",nil,&net.UDPAddr{IP:relayIP,Port:int(binary.BigEndian.Uint16(b[8:10]))});if err!=nil{t.Fatal(err)}
 defer relay.Close()
 relay.SetDeadline(time.Now().Add(5*time.Second))
 packet:=append(append([]byte{0,0,0},request(hostname,18081)...),[]byte("hello")...)
 if _,err=relay.Write(packet);err!=nil{t.Fatal(err)}
 got:=make([]byte,1024);n,err:=relay.Read(got);if err!=nil||n<10||string(got[10:n])!="TUN:hello"{t.Fatalf("UDP domain echo %q: %v",got[:n],err)}
 if h:=hits("TUN");!strings.Contains(h,"DNS\n")||!strings.Contains(h,"TCP\n")||!strings.Contains(h,"UDP\n"){t.Fatalf("missing actual tunnel fixture traffic: %q",h)}
 if hits("DECOY")!=decoyBefore{t.Fatal("packet escaped tunnel before route loss")}
 t.Log("TCP, UDP and DNS via tunnel fixture PASS; decoy not contacted")
 // No resolver means no hostname fallback.
 s.SetTunnelDNS(nil)
 connect(hostname,false)
 if hits("DECOY")!=decoyBefore{t.Fatal("DNS fell back outside tunnel")}
 s.SetTunnelDNS([]net.IP{net.ParseIP("203.0.113.53")})
 connect("2001:db8::80",false)
 ip("route","del","default","dev","csqtt0","table","202")
 if err:=verifySocksKernelPolicy(context.Background(),nil);err==nil{t.Fatal("missing route considered confirmed")}
 for _,args:=range [][]string{{"route","get","203.0.113.80","mark","0x4d53"},{"route","get","203.0.113.80","mark","0x4d53","oif","csqtt0"}}{
  out,e:=exec.Command("ip",args...).CombinedOutput();t.Logf("route-loss diagnostic %v: %v %s",args,e,out)
 }
 tunBeforeLoss:=hits("TUN")
 connect("203.0.113.80",false)
 connect(hostname,false)
 relay.SetDeadline(time.Now().Add(2*time.Second))
 literal:=append(append([]byte{0,0,0},request("203.0.113.80",18081)...),[]byte("after-loss")...)
 if _,err=relay.Write(literal);err!=nil{t.Fatal(err)}
 if n,err=relay.Read(got);err==nil{t.Fatalf("UDP leaked after route loss: %q",got[:n])}
 if hits("DECOY")!=decoyBefore{t.Fatalf("traffic escaped after route loss: %q",hits("DECOY"))}
 if hits("TUN")!=tunBeforeLoss{t.Fatalf("new requests reached fixture despite absent policy: %q",hits("TUN"))}
 t.Log("Route-loss TCP/UDP/DNS fail-closed and IPv6 refusal PASS")
 // The unmarked control route is still usable: not a global network block.
 direct,err=net.DialTimeout("tcp4",tcpTarget,3*time.Second);if err!=nil{t.Fatal(err)};echo(direct,"DECOY:hello")
 ip("route","add","default","dev","csqtt0","table","202")
 echo(connect("203.0.113.80",true),"TUN:hello")
 t.Log("Route restoration and unmarked coexistence PASS")
 decoyAfterControl:=hits("DECOY")
 tunBeforeFault:=hits("TUN")
 ip(strings.Fields(socksRuleGuard4Del)[1:]...)
 connect("203.0.113.80",false)
 connect(hostname,false)
 if hits("TUN")!=tunBeforeFault||hits("DECOY")!=decoyAfterControl{t.Fatal("request sent with incomplete guard")}
 ip(strings.Fields(socksRuleGuard4Add)[1:]...)
 ip("link","set","csqtt0","down")
 connect("203.0.113.80",false)
 connect(hostname,false)
 if hits("DECOY")!=decoyAfterControl{t.Fatal("request escaped down interface")}
 ip("link","set","csqtt0","up")
 // A Linux link down/up cycle may delete its policy-table route.
 // The controller must not report it ready until the route is restored.
 if err:=verifySocksKernelPolicy(context.Background(),nil);err!=nil{
  connect("203.0.113.80",false)
  connect(hostname,false)
  t.Log("Interface up without restored route correctly refused")
 }
 ip("route","replace","default","dev","csqtt0","table","202")
 if err:=verifySocksKernelPolicy(context.Background(),nil);err!=nil{t.Fatal(err)}
 echo(connect("203.0.113.80",true),"TUN:hello")
 echo(connect(hostname,true),"TUN:hello")
 if hits("DECOY")!=decoyAfterControl{t.Fatal("request escaped during recovery")}
 t.Log("Incomplete policy, interface down and recovery PASS")
 _=fmt.Sprint(udpTarget)
}
