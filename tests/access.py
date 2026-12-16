"""Check the launcher's local redirect, authorization and read-only route policy."""
from pathlib import Path
import json
import sys
import urllib.request
from urllib.error import HTTPError
import threading
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import observatory
from client import Client, NoRedirect

def run():
    report={}
    with Client() as client:
        res=[]; threads=[]
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
        def intercept(url,new=0):
            def attempt():
                try:opener.open(url,timeout=5)
                except HTTPError as r:
                    res.append(r.code==302 and r.headers['Location']==client.url+'/#'+client.token)
                    r.close()
            th=threading.Thread(target=attempt)
            threads.append(th)
            th.start()
            return True
        with patch.object(observatory.webbrowser,'open',intercept):
            observatory.launch(client.url)
        for th in threads:
            th.join(timeout=6)
        assert res==[True]
        report['local_redirect']=True
        for label,request,expect in (
            ('private_status',urllib.request.Request(client.url+'/api/status'),401),
            ('no_cross_origin',urllib.request.Request(client.url+'/api/status',
                   headers={'Origin':'https://example.invalid','Authorization':'Bearer '+client.token}),400),
            ('read_only_get',urllib.request.Request(client.url+'/api/pause',
                   headers={'Authorization':'Bearer '+client.token}),404),
            ('no_arbitrary_action',urllib.request.Request(client.url+'/api/test',
                   method='POST',headers={'Authorization':'Bearer '+client.token}),404),
            ('public_shell',urllib.request.Request(client.url+'/'),200)):
            try:
                reply=opener.open(request,timeout=6)
            except HTTPError as e:
                reply=e
            with reply:
                code=reply.code
                assert code==expect,(label,code)
                assert reply.headers.get('Cache-Control')=='no-store'
                assert "frame-ancestors 'none'" in reply.headers['Content-Security-Policy']
                assert client.token.encode() not in reply.read()
                report[label]=code
        report['authenticated_status']=client.call('status')['online']
        assert report['authenticated_status']
        print(report)
    (ROOT/'results/access.json').write_text(json.dumps(report,indent=2)+'\n',encoding='ascii')

if __name__=='__main__':run()
