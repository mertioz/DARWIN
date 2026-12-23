"""DARWIN observatory. One bounded process on IPv4 loopback, via SSH only."""
from pathlib import Path
import hmac
from http.server import BaseHTTPRequestHandler,HTTPServer
import os
import re
import signal
import socketserver
import sys
import time
from urllib.parse import urlsplit,parse_qs

RELEASE=Path(__file__).resolve().parent
sys.path.insert(0,str(RELEASE))
import schema
from collector import Observer,ERRORS

BIND=('127.0.0.1',18635)
HOST=re.compile(r'^(?:127\.0\.0\.1|localhost)(?::[0-9]{1,5})?$')
STATIC={'/':('index.html','text/html; charset=utf-8'),
        '/app.js':('app.js','application/javascript; charset=utf-8'),
        '/style.css':('style.css','text/css; charset=utf-8'),
        '/mono.woff2':('mono.woff2','font/woff2'),
        '/manrope.woff2':('manrope.woff2','font/woff2')}
CSP=("default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self' data:; "
     "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'")

class Loopback(HTTPServer):
    request_queue_size=8
    allow_reuse_address=True
    def server_bind(self):
        socketserver.TCPServer.server_bind(self)
        self.server_name,self.server_port=self.server_address

class Handler(BaseHTTPRequestHandler):
    server_version='DARWIN'
    sys_version=''
    protocol_version='HTTP/1.0'
    timeout=2
    def log_message(self,*_):
        pass
    def respond(self,code,body,kind='application/json',download=None):
        data=body if isinstance(body,bytes) else schema.compact(body)
        self.send_response(code)
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control','no-store')
        self.send_header('Connection','close')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Content-Security-Policy',CSP)
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('X-Frame-Options','DENY')
        if download:
            self.send_header('Content-Disposition',f'attachment; filename="{download}"')
        self.end_headers()
        if self.command!='HEAD':
            self.wfile.write(data)
        self.close_connection=True

    def dispatch(self):
        host=self.headers.get('Host','')
        origin=self.headers.get('Origin')
        if (len(self.path)>384 or not HOST.fullmatch(host) or
            (origin and origin!='http://'+host) or len(self.headers.get_all('Host',[]))!=1 or
            self.headers.get('Transfer-Encoding') or self.headers.get('Content-Length','0')!='0'):
            return self.respond(400,{'error':'request'})
        url=urlsplit(self.path)
        if url.scheme or url.netloc:
            return self.respond(400,{'error':'path'})
        route=url.path
        if self.command in ('GET','HEAD') and route in STATIC:
            name,mime=STATIC[route]
            file=RELEASE/'web'/name
            if file.is_file() and file.stat().st_size<=512*1024:
                return self.respond(200,file.read_bytes(),mime)
        auth=self.headers.get('Authorization','')
        if not hmac.compare_digest(auth.encode('latin1'),self.server.auth):
            return self.respond(401,{'error':'auth'})
        if not route.startswith('/api/'):
            return self.respond(404,{'error':'route'})
        op=route[5:]
        app=self.server.observer
        db=app.archive
        if self.command=='POST':
            if op not in ('pause','resume','save','sound-on','sound-off','sound-stop',
                          'sound-strong','sound-standard','sound-quiet'):
                return self.respond(404,{'error':'action'})
            result=app.control(op)
            return self.respond(200 if result.get('ok') else 409,result)
        query=parse_qs(url.query,max_num_fields=6)
        def number(key,default=None,maximum=(1<<63)-1):
            if key not in query:
                return default
            return schema.integer(int(query[key][0]),maximum)
        if op=='status':
            body=app.info()
            body['release']=RELEASE.name
        elif op=='legacy' and schema.V2 and (RELEASE/'seal.py').is_file():
            from seal import piece
            return self.respond(200,piece(db.home,number('offset',0)),'application/octet-stream')
        elif op=='record':
            body=db.audit(number('serial',app.cursor))
        elif op=='live':
            body=app.live()
        elif op=='series':
            body=db.series(number('limit',120,512),number('phase'),number('after'),number('before'))
        elif op=='archive':
            body=db.highlights()
        elif op=='discoveries':
            body=app.discoveries.list(number('limit',40,64),number('before',(1<<63)-1))
        elif op=='reviews':
            body=db.rows('SELECT serial,utc,side,score,cost,outcome FROM reviews WHERE serial<? ORDER BY serial DESC LIMIT ?',
                         (number('before',(1<<63)-1),number('limit',100,512)))
        elif op=='backups':
            body=db.snapshots()
        elif op=='daily':
            body=db.rows('SELECT * FROM diary ORDER BY day DESC LIMIT 366')[::-1]
        elif op=='events':
            body=db.rows('SELECT * FROM events ORDER BY id DESC LIMIT ?',(number('limit',60,300),))
        elif op=='health':
            body=db.rows('SELECT * FROM health ORDER BY id DESC LIMIT ?',(number('limit',288,512),))[::-1]
        elif op=='snapshot':
            name=query.get('name',[''])[0]
            raw=db.read_snapshot(name)
            if raw:
                return self.respond(200,raw,'application/octet-stream','darwin-'+name)
            body=None
        elif op=='records':
            after=number('after',0)
            seq=db.db.execute('SELECT serial FROM raw WHERE serial>? ORDER BY serial LIMIT ?',
                              (after,number('limit',8,16))).fetchall()
            body=[db.audit(i[0]) for i in seq]
        else:
            body=None
        if body is None:
            return self.respond(404,{'error':'missing'})
        return self.respond(200,body)
    def do_GET(self):
        try:
            self.dispatch()
        except (BrokenPipeError,ConnectionResetError,TimeoutError):
            self.close_connection=True
        except ERRORS:
            try:
                self.respond(400,{'error':'invalid_or_unavailable'})
            except OSError:
                self.close_connection=True
    do_POST=do_HEAD=do_GET

def main():
    os.umask(0o077)
    base=Path('/opt/darwin')
    key=(base/'access.key').read_bytes().strip()
    if not re.fullmatch(rb'[A-Za-z0-9_-]{43}',key):
        raise SystemExit('Missing DARWIN access key')
    running=True
    def stop(*_):
        nonlocal running
        running=False
    signal.signal(signal.SIGTERM,stop)
    signal.signal(signal.SIGINT,stop)
    home=Path('/var/lib/darwin-lab')
    observer=Observer(home/'v2' if schema.V2 else home,base)
    try:
        with Loopback(BIND,Handler) as server:
            server.auth=b'Bearer '+key
            server.observer=observer
            server.timeout=1.0
            next_check=0
            while running:
                if time.monotonic()>=next_check:
                    if (base/'current').resolve()!=RELEASE:
                        observer.note('upgrade')
                        break
                    next_check=time.monotonic()+3
                observer.tick()
                server.handle_request()
    finally:
        observer.close()

if __name__=='__main__':
    main()
