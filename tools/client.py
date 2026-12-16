"""Reusable authenticated connection. The tunnel is private to the calling PC."""
import json
from urllib.parse import urlencode
from urllib.error import HTTPError
from urllib.request import build_opener,Request,ProxyHandler,HTTPRedirectHandler
from observatory import key,tunnel,local_port

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*_args):
        return None

class Client:
    def __init__(self):
        self.ctx=tunnel(local_port(0))
        self.opener=build_opener(ProxyHandler({}),NoRedirect())
        self.token=key()

    def __enter__(self):
        self.url,self.proc=self.ctx.__enter__()
        return self

    def __exit__(self,*args):
        return self.ctx.__exit__(*args)

    def call(self,op,post=False,raw=False,**params):
        if self.proc.poll() is not None:
            raise OSError('SSH disconnected')
        endpoint=self.url+'/api/'+op+('?' + urlencode(params) if params else '')
        req=Request(endpoint,headers={'Authorization':'Bearer '+self.token},method='POST' if post else 'GET')
        try:
            with self.opener.open(req,timeout=22) as res:
                body=res.read(2*1024**2)
        except HTTPError as exc:
            detail=exc.read(1024)
            raise RuntimeError(f'{op} HTTP {exc.code}: {detail!r}') from exc
        return body if raw else json.loads(body)
