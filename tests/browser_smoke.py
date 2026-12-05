"""Run Chromium smoke tests. --fixture uses in-memory mathematical test data, never publishes it."""
import argparse, contextlib, functools, http.server, json, os, pathlib, threading, mimetypes
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]

def fixture():
    stages=['Planting','Emergence','Tasseling','Silking','Milk','Dough','Dent','Maturity','Harvest']
    ks=['p.h','p.s','s.h','s.d','d.d','d.m','m.h'];idx=['GDD1030','GDD834','KDD1030','KDD834','CHU','GTI']
    rows=[]
    for year in range(1981,2017):
        for j,loc in enumerate(['IANW','IANC','IANE','IACW','IAC','IACE','IASW','IASC','IASE','IA']):
            v=year-1981+j;d=[150+v,70+v,80,20,20,20,20];s=[110,120,160,180,190,200,220,240,260]
            rows.append({'district':loc,'year':year,'duration':dict(zip(ks,d)),'stages':dict(zip(stages,s)),'heat':{k:{i:dd*10+n for n,i in enumerate(idx)} for k,dd in zip(ks,d)}})
    return {'schema':1,'rows':rows,'provenance':{'record_count':len(rows),'coverage':{},'quality':{},'warnings':[]}}

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def main():
    p=argparse.ArgumentParser();p.add_argument('--fixture',action='store_true');p.add_argument('--screenshot');a=p.parse_args()
    handler=functools.partial(Quiet,directory=str(ROOT/'site'))
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),handler);threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        if a.fixture:
            url='https://corn-dashboard.test/'
            def local_route(route):
                name=route.request.url.split('/')[-1] or 'index.html'
                if name=='data.json':route.fulfill(json=fixture());return
                path=ROOT/'site'/name
                if path.is_file():route.fulfill(body=path.read_bytes(),content_type=mimetypes.guess_type(path)[0] or 'text/plain')
                else:route.fulfill(status=404,body='not found')
            page.route('https://corn-dashboard.test/**',local_route)
        page.goto(url);page.wait_for_function("document.querySelector('#status').textContent.includes('reconstructed')")
        assert page.locator('svg').count()>0
        page.select_option('#interval','p.s');assert 'vegetative' in page.locator('#main').inner_text().lower()
        page.select_option('#chart','bar');page.click('#reset');assert page.input_value('#interval')=='p.h'
        if a.screenshot:page.screenshot(path=a.screenshot,full_page=True)
        page.click('[data-tab=b]');page.select_option('#index','CHU');assert 'CHU' in page.locator('#main').inner_text()
        page.click('[data-tab=c]');page.select_option('#year','2016');page.fill('#date0','May 10');page.locator('#date0').press('Tab');assert 'May 10' in page.locator('#main').inner_text();page.uncheck('#windows')
        page.click('[data-tab=d]');page.select_option('#scope','state' if a.fixture else page.input_value('#scope'));page.locator('#train').evaluate("el=>{el.value=1981;el.dispatchEvent(new Event('input'))}");page.click('#run');assert '2016 holdout' in page.locator('#main').inner_text()
        with page.expect_download() as dl:page.click('#download')
        assert dl.value.suggested_filename.endswith('.csv')
        page.click('[data-tab=e]');assert 'Quality audit' in page.locator('#main').inner_text()
        page.set_viewport_size({'width':390,'height':844});page.click('[data-tab=a]');assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth+1')
        bad=browser.new_page()
        if a.fixture:bad.route('https://corn-dashboard.test/**',local_route)
        bad.route('**/data.json',lambda route:route.fulfill(status=404,body='not found'));bad.goto(url);bad.wait_for_function("document.querySelector('#status').textContent==='Dataset unavailable'");assert 'No synthetic fallback' in bad.locator('#main').inner_text();assert not errors,errors
        browser.close()
    server.shutdown();print('Chromium smoke passed: controls, charts, download, missing data and mobile width.')
if __name__=='__main__':main()
