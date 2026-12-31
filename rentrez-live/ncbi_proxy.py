"""Minimal, fail-closed CONNECT proxy. Only exact NCBI E-utilities host:443."""
import socket, socketserver, select
ALLOWED = "eutils.ncbi.nlm.nih.gov:443"
class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(15)
        try:
            line=self.rfile.readline(4097)
            if len(line)>4096: return
            parts=line.decode("ascii",errors="strict").strip().split()
            if len(parts)!=3 or parts[0]!="CONNECT" or parts[1].lower()!=ALLOWED or parts[2] not in ("HTTP/1.0","HTTP/1.1"):
                self.wfile.write(b"HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n")
                print("DENY non-allowlisted request",flush=True)
                return
            total=0
            while True:
                header=self.rfile.readline(4097); total+=len(header)
                if len(header)>4096 or total>16384 or not header: return
                if header in (b"\r\n",b"\n"): break
            with socket.create_connection(("eutils.ncbi.nlm.nih.gov",443),timeout=20) as upstream:
                upstream.settimeout(100); self.connection.settimeout(100)
                print("ALLOW NCBI E-utilities TLS tunnel",flush=True)
                self.wfile.write(b"HTTP/1.1 200 Connection established\r\n\r\n"); self.wfile.flush()
                sockets=[self.connection,upstream]
                while True:
                    available,_,_=select.select(sockets,[],[],100)
                    if not available: return
                    for source in available:
                        data=source.recv(65536)
                        if not data: return
                        target=upstream if source is self.connection else self.connection
                        target.sendall(data)
        except (OSError,UnicodeError,ValueError): return
class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address=True
    daemon_threads=True
with Server(("172.29.40.2",8888),Handler) as server:
    print("NCBI-only proxy ready",flush=True)
    server.serve_forever()
