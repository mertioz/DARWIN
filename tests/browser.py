"""Exercise the actual SSH/API and rendered UI. Read only unless explicitly requested."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from observatory import key,tunnel,local_port

def run(preview=False,controls=False):
    results=ROOT/'build/browser' if preview else ROOT/('results/v2/browser' if '--v2' in sys.argv else 'results/browser')
    results.mkdir(parents=True,exist_ok=True)
    errors=[]
    checks=[]
    with tunnel(local_port()) as (url,proc),sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        ctx=browser.new_context(viewport={'width':1440,'height':1000},locale='fr-FR',
                                timezone_id='Europe/Paris',device_scale_factor=1,accept_downloads=True)
        ctx.set_default_timeout(12000)
        page=ctx.new_page()
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.on('console',lambda msg: errors.append(msg.text) if msg.type=='error' else None)
        if preview:
            types={'index.html':'text/html; charset=utf-8','app.js':'text/javascript; charset=utf-8',
                   'style.css':'text/css','mono.woff2':'font/woff2','manrope.woff2':'font/woff2'}
            def local(route):
                name=route.request.url.split('/')[-1].split('#')[0] or 'index.html'
                if name in types:
                    return route.fulfill(path=ROOT/'host'/'web'/name,content_type=types[name],
                      headers={'Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'"})
                return route.continue_()
            page.route(url+'/**',local)
        def snap(label,full=True):
            page.evaluate("document.fonts.ready")
            page.wait_for_timeout(160)
            overflow=page.evaluate("document.documentElement.scrollWidth-window.innerWidth")
            heading=page.locator('main h1').inner_text()
            checks.append([label,heading,overflow])
            if overflow>1:
                errors.append(f'{label} overflow {overflow}')
            page.screenshot(path=results/(label+'.png'),full_page=full,animations='disabled')
        def choose(section,expect):
            if page.locator('#menu').is_visible():
                page.locator('#menu').click()
            page.locator(f'aside [data-page="{section}"]').click()
            page.locator('main h1').filter(has_text=expect).wait_for()
        def get_download(action,name):
            with page.expect_download() as grab:
                page.locator(action).first.click()
            grab.value.save_as(results/name)
            return (results/name).read_bytes()
        try:
            page.goto(url+'/',wait_until='domcontentloaded')
            page.locator('#key').fill(key())
            page.locator('#auth button').click()
            page.locator('#plot svg').wait_for()
            assert 'darwin' not in page.locator('body').inner_text().lower()
            assert page.locator('img').count()==0
            assert page.locator('.card,.metric').evaluate_all("""els=>els.every(el=>{
              let s=getComputedStyle(el);return s.boxShadow==='none'&&s.borderRadius==='0px'&&s.backgroundColor==='rgba(0, 0, 0, 0)'})""")
            snap('01-overview')
            page.locator('#signal').select_option('unique')
            page.locator('#signal').select_option('ood')
            page.locator('#plot').hover()
            page.locator('#plot').press('ArrowLeft')
            page.locator('#plot').press('Enter')
            page.locator('main h1').filter(has_text='Architectures').wait_for()
            assert page.get_by_text('Relevé archivé',exact=False).count()
            page.locator('[data-action="latest"]').click()
            page.locator('[data-action="live"]').click()
            page.get_by_text('Lecture ponctuelle',exact=False).wait_for()
            page.locator('[data-gate]').first.click()
            page.locator('#gateInfo h3').wait_for()
            snap('02-architectures')
            data=json.loads(get_download('[data-action=exportGenome]','genome.json'))
            assert data['format']=='darwin.genome.v1' and data['cell']['id']>0
            page.locator('#zoom').click()
            page.locator('#zoom').click()
            page.locator('#bench summary').click()
            page.locator('#localTask').select_option('3')
            page.locator('[data-bit="0"]').click()
            page.locator('#step').click()
            page.locator('[data-bit="4"]').click()
            page.locator('#step').click()
            rows=page.locator('#localLog tbody tr').all_inner_texts()
            assert len(rows)==2 and '10001' in rows[0] and '10000' in rows[1]
            assert rows[0].split()[2]==rows[1].split()[-1]
            snap('02-bench')
            page.locator('#clear').click()
            assert page.locator('#localLog tr').count()==0
            choose('lineage','Lignées')
            snap('03-lineage')
            page.locator('#focus').select_option('1')
            page.locator('[data-arm="1"]').click()
            choose('experiments','Expériences')
            snap('04-experiments')
            data=get_download('[data-action=exportSeries]','transfer.csv')
            assert b'a_novel' in data
            choose('archive','Archives')
            page.locator('#phase').select_option('128')
            page.wait_for_timeout(500)
            snap('05-archives')
            page.locator('[data-mode=discoveries]').click()
            page.get_by_text('Contrôles de fin de cycle',exact=True).wait_for()
            snap('05-discoveries')
            page.locator('[data-mode=best]').click()
            page.locator('[data-best]').first.wait_for()
            page.locator('[data-best]').first.click()
            page.get_by_text('Record archivé',exact=False).wait_for()
            choose('archive','Archives')
            page.locator('[data-mode=backups]').click()
            page.locator('[data-backup]').first.wait_for()
            snap('06-backups')
            raw=get_download('[data-backup]','recovery.dwn')
            assert len(raw)==(100456 if '--v2' in sys.argv else 89688)
            print('Snapshot download SHA256',hashlib.sha256(raw).hexdigest())
            choose('system','Système')
            page.locator('#soundPanel').wait_for()
            if controls:
                try:
                    for mode in ('off','quiet','strong','on'):
                        page.locator(f'[data-sound="{mode}"]').click()
                        page.locator(f'[data-sound="{mode}"][aria-pressed=true]').wait_for()
                        page.wait_for_timeout(300)
                finally:
                    for mode in ('strong','on'):
                        page.evaluate("async m=>{await api('sound-'+m,'POST')}",mode)
                    page.evaluate('async ()=>await refresh(true)')
                page.locator('#toast').wait_for(state='hidden')
            snap('07-system')
            choose('protocol','Protocole')
            snap('08-protocol')
            choose('overview','Vue d’ensemble')
            page.locator('[data-arm="0"]').click()
            page.locator('#toggle').click()
            page.locator('#modal').wait_for()
            page.locator('[data-action=cancel]').click()
            page.locator('#save').click()
            if controls:
                page.locator('[data-action=do-save]').click()
                page.locator('#toast').filter(has_text='État enregistré').wait_for(timeout=22000)
            else:
                page.locator('[data-action=cancel]').click()
            for width,height in ((1140,820),(820,900),(390,844),(320,690)):
                page.set_viewport_size({'width':width,'height':height})
                snap('overview-'+str(width))
            page.set_viewport_size({'width':390,'height':844})
            for section,heading in (('architectures','Architectures'),('lineage','Lignées'),
                                   ('experiments','Expériences'),('archive','Archives'),('system','Système')):
                choose(section,heading)
                snap('mobile-'+section)
            page.locator('#menu').click()
            page.locator('#logout').click()
            assert page.locator('#login').is_visible()
            assert not page.evaluate("sessionStorage.getItem('darwin-auth')")
        except Exception:
            page.screenshot(path=results/'error.png',full_page=True)
            print(page.locator('body').inner_text()[:750])
            raise
        finally:
            print('Views',checks)
            print('Errors',errors)
            (results/'ui.json').write_text(json.dumps({'views':checks,'errors':errors},ensure_ascii=False,indent=2),encoding='utf-8')
            browser.close()
        if errors:
            raise RuntimeError('Browser check failed')

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--preview',action='store_true')
    args.add_argument('--v2',action='store_true')
    args.add_argument('--save',action='store_true')
    options=args.parse_args()
    run(options.preview,options.save)
