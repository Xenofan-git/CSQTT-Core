#!/usr/bin/env python3
"""P5.1 data-plane acceptance follow-up; refuse new upstream sockets when the kernel policy is incomplete."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/"csqtt_core_socks5_linux.go"
s=p.read_text()
old="""Control: func(_, _ string, rc syscall.RawConn) error {
			var setErr error"""
new="""Control: func(_, _ string, rc syscall.RawConn) error {
			// A bound socket is not proof that table 202 still contains its
			// route. Check the live kernel policy immediately before opening
			// each new upstream TCP, UDP or DNS socket. No fallback on error.
			// Do not run external commands while holding RawConn.Control.
			if err := csqttTunEgressReady(); err != nil { return err }
			if err := verifySocksKernelPolicy(context.Background(), nil); err != nil { return err }
			var setErr error"""
assert s.count(old)==1, "unexpected upstream Control anchor"
p.write_text(s.replace(old,new,1))
print("P5.1 new-socket route-loss guard applied")
