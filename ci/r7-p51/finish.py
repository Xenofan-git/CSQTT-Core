from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(path, old, new):
 p=root/path
 s=p.read_text()
 assert s.count(old)==1, (path, old[:80], s.count(old))
 p.write_text(s.replace(old,new,1))
edit("csqtt_core_socks5_linux.go",
 'setErr = syscall.SetsockoptInt(int(fd), syscall.SOL_SOCKET, syscall.SO_MARK, laluneSocksMark)',
 '''setErr = syscall.SetsockoptInt(int(fd), syscall.SOL_SOCKET, syscall.SO_MARK, laluneSocksMark)
				if setErr == nil {
					setErr = syscall.SetsockoptString(int(fd), syscall.SOL_SOCKET, syscall.SO_BINDTODEVICE, "csqtt0")
				}''')
edit("csqtt_core_socks5_linux.go",
 'return append(net.IP(nil), v4...), nil',
 '''for _, lan := range socksLANExceptions {
		if lan.Contains(v4) { return nil, errSocksDestinationRefused }
	}
	return append(net.IP(nil), v4...), nil''')
edit("csqtt_core_socks5_linux.go",
 'resolver, _ := s.tunnelResolver() // nil => hostnames refused\n\t\t\tdst, resolveErr',
 'if s.dialUDPOverride == nil { if err := s.egressReady(); err != nil { return } }\n\t\t\tresolver, _ := s.tunnelResolver() // nil => hostnames refused\n\t\t\tdst, resolveErr')
edit("csqtt_socks_policy_linux.go",
 'socksPolicyPreflight = `test -z "$(ip -o rule show pref 22015 2>/dev/null)" && test -z "$(ip -o rule show pref 22016 2>/dev/null)" && test -z "$(ip -6 -o rule show pref 22015 2>/dev/null)"`',
 'socksPolicyPreflight = `sh -c \'r=$(ip -o rule show pref 22015) && test -z "$r" && r=$(ip -o rule show pref 22016) && test -z "$r" && r=$(ip -6 -o rule show pref 22015) && test -z "$r"\'`')
edit("frontend/index.html","const ready=!!v.socksListening&&v.pid>0;","const ready=!!v.socksListening&&v.pid>0;const routeReady=v.route==='policy_installed';")
edit("frontend/index.html","ready&&v.statsFresh&&v.active>0?'ok'","ready&&routeReady&&v.statsFresh&&v.active>0?'ok'")
edit("frontend/index.html","set('healthSocks',h?(v.socksListening?'Слушает':'Не слушает'):'—');","set('healthSocks',h?(v.socksListening?(routeReady?'Слушает · политика установлена':'Слушает · маршрут не подтверждён'):'Не слушает'):'—');")
edit("frontend/index.html","'HTTPS: '+v.probe.latencyMs+' мс'","'HTTPS: '+v.probe.latencyMs+' мс · политика проверена'")
edit("frontend/index.html","'HTTPS: '+r.latencyMs+' мс'","'HTTPS: '+r.latencyMs+' мс · политика проверена'")
print("P5.1 review applied")
