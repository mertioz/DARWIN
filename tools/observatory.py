"""Launch a private SSH tunnel. The bearer itself never appears in argv."""
from contextlib import contextmanager
import hmac
from http.server import BaseHTTPRequestHandler,HTTPServer
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
import urllib.request
import urllib.error
import webbrowser
from pi import ssh_command,ROOT,ssh

def local_port(preferred=18635):
    with socket.socket() as test:
        if os.name=='nt':
            test.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        try:
            test.bind(('127.0.0.1',preferred))
        except OSError:
            test.bind(('127.0.0.1',0))
        return test.getsockname()[1]

def key():
    path=ROOT/'private/access.key'
    token=path.read_text('ascii').strip() if path.is_file() else ssh('cat /opt/darwin/access.key').decode().strip()
    if len(token)!=43 or not all(c.isalnum() or c in '-_' for c in token):
        raise ValueError('Cle DARWIN incorrecte')
    return token

@contextmanager
def tunnel(port,timeout=22):
    base=ssh_command()
    cmd=[*base[:-1],'-N','-T','-o','ExitOnForwardFailure=yes','-o','ServerAliveCountMax=3',
         '-L',f'127.0.0.1:{port}:127.0.0.1:18635',base[-1]]
    proc=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    url=f'http://127.0.0.1:{port}'
    try:
        until=time.monotonic()+timeout
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        while time.monotonic()<until:
            if proc.poll() is not None:
                raise RuntimeError("Connexion SSH au Pi impossible. Verifiez le reseau local ou le VPN.")
            try:
                opener.open(url+'/api/status',timeout=1.5).close()
            except urllib.error.HTTPError as e:
                if e.code==401 and e.read(80)==b'{"error":"auth"}' and proc.poll() is None:
                    break
            except OSError:
                pass
            time.sleep(.25)
        else:
            raise TimeoutError("Le service DARWIN ne repond pas.")
        yield url,proc
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=4)

def launch(url):
    ticket='/'+secrets.token_urlsafe(22)
    class Entry(BaseHTTPRequestHandler):
        def log_message(self,*_):
            pass
        def do_GET(self):
            if not hmac.compare_digest(self.path,ticket):
                self.send_error(404)
                return
            self.send_response(302)
            self.send_header('Cache-Control','no-store')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Location',url+'/#'+key())
            self.end_headers()
            self.server.sent=True
    with HTTPServer(('127.0.0.1',0),Entry) as entry:
        entry.timeout=2
        entry.sent=False
        webbrowser.open(f'http://127.0.0.1:{entry.server_port}{ticket}',new=2)
        until=time.monotonic()+30
        while not entry.sent and time.monotonic()<until:
            entry.handle_request()
        if not entry.sent:
            raise TimeoutError('Le navigateur ne s’est pas ouvert. Relancez Observatoire.cmd.')

def main():
    port=local_port()
    first=True
    print('Connexion securisee au Raspberry Pi...',flush=True)
    while True:
        try:
            with tunnel(port) as (url,proc):
                print('Connecte. Laissez cette fenetre ouverte pendant la consultation.',flush=True)
                print("Ctrl+C ferme le tunnel. L'experience continue sur le Pico.",flush=True)
                if first:
                    launch(url)
                    first=False
                proc.wait()
        except (RuntimeError,OSError) as exc:
            if first:
                raise
            print(exc)
        print('Tunnel interrompu. Reconnexion dans 10 secondes.',flush=True)
        time.sleep(10)

if __name__=='__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('Tunnel ferme.')
    except Exception as exc:
        print(str(exc),file=sys.stderr)
        raise SystemExit(1)
