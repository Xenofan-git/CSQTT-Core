#!/usr/bin/env python3
"""Synthetic local fixtures, launched only inside private test network namespaces."""
import os, socketserver, struct, sys, threading, time
from pathlib import Path
label=sys.argv[1]
folder=Path(sys.argv[2])
assert label in ("TUN","DECOY")
assert os.readlink("/proc/self/ns/net")!=os.readlink("/proc/1/ns/net")
(folder/(label+".ns")).write_text(str(os.getpid()))
deadline=time.monotonic()+25
while not (folder/"configured").exists():
    if time.monotonic()>deadline: raise RuntimeError("configuration timeout")
    time.sleep(.05)
lock=threading.Lock()
def record(kind):
    with lock, (folder/(label+".hits")).open("a") as f: f.write(kind+"\n")
class TCP(socketserver.BaseRequestHandler):
    def handle(self):
        record("TCP")
        self.request.settimeout(4)
        data=self.request.recv(1024)
        if data: self.request.sendall(label.encode()+b":"+data)
class UDP(socketserver.BaseRequestHandler):
    def handle(self):
        record("UDP")
        data,sock=self.request
        sock.sendto(label.encode()+b":"+data,self.client_address)
class DNS(socketserver.BaseRequestHandler):
    def handle(self):
        data,sock=self.request
        record("DNS")
        if len(data)<17:return
        i=12
        while i<len(data) and data[i]:
            if data[i]>63:return
            i+=1+data[i]
        end=i+5
        if end>len(data):return
        qtype,qclass=struct.unpack("!HH",data[i+1:end])
        answer=b""
        if qtype==1 and qclass==1:
            answer=b"\xc0\x0c"+struct.pack("!HHIH",1,1,0,4)+bytes([203,0,113,80])
        reply=data[:2]+struct.pack("!HHHHH",0x8180,1,int(bool(answer)),0,0)+data[12:end]+answer
        sock.sendto(reply,self.client_address)
class TCPServer(socketserver.ThreadingTCPServer):
    daemon_threads=True
    allow_reuse_address=True
class UDPServer(socketserver.ThreadingUDPServer):
    daemon_threads=True
servers=[TCPServer(("203.0.113.80",18080),TCP),
         UDPServer(("203.0.113.80",18081),UDP),
         UDPServer(("203.0.113.53",53),DNS)]
for server in servers:threading.Thread(target=server.serve_forever,daemon=True).start()
(folder/(label+".ready")).write_text("ready")
threading.Event().wait()
