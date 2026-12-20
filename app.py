import http.client, ipaddress, json, os, secrets, socket, ssl, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlencode, urlsplit, urljoin

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get('ULTIMATRIX_DATA', Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'Ultimatrix'))
DATA.mkdir(parents=True, exist_ok=True)
KEY = secrets.token_hex(24)
lock = threading.Lock()
search_lock = threading.Lock()
cache = {}
last = 0
tags = dict(Restaurants='amenity=restaurant', Cafes='amenity=cafe', Dentists='amenity=dentist',
            Hotels='tourism=hotel', Salons='shop=hairdresser', Gyms='leisure=fitness_centre',
            Bakeries='shop=bakery', Lawyers='office=lawyer', Realtors='office=estate_agent',
            Pharmacies='amenity=pharmacy', Mechanics='shop=car_repair', Florists='shop=florist')

def fetch(url, limit=1500000, timeout=9):
    for _ in range(5):
        u = urlsplit(url)
        if u.scheme not in ('http','https') or not u.hostname or u.username or u.port not in (None,80,443):
            raise ValueError('Use a public HTTP or HTTPS website.')
        host = u.hostname.encode('idna').decode()
        port = u.port or (443 if u.scheme == 'https' else 80)
        ips = [ipaddress.ip_address(r[4][0]) for r in socket.getaddrinfo(host,port,type=socket.SOCK_STREAM)]
        if not ips or any(not ip.is_global or ip.is_multicast or getattr(ip,'ipv4_mapped',None) for ip in ips):
            raise ValueError('Only public sites are supported.')
        ip = min(ips,key=lambda x:x.version)
        conn = (http.client.HTTPSConnection if u.scheme=='https' else http.client.HTTPConnection)(host,port,timeout=timeout)
        conn._create_connection = lambda *a,**kw: socket.create_connection((str(ip),port),timeout)
        try:
            conn.request('GET',(u.path or '/') + ('?'+u.query if u.query else ''),headers={'User-Agent':'UltimatrixDesktop/1.0 (interactive business lookup)','Accept':'text/html,application/json'})
            res = conn.getresponse()
            if res.status in (301,302,303,307,308):
                url=urljoin(url,res.getheader('Location',''))
                continue
            if res.status != 200:
                raise ValueError(f'{host} returned HTTP {res.status}. Try later or use manual entry.')
            if res.headers.get_content_type() not in ('text/html','application/xhtml+xml','application/json','text/plain'):
                raise ValueError('This page is not HTML or JSON.')
            return url,res.read(limit).decode(res.headers.get_content_charset() or 'utf-8','replace')
        finally:
            conn.close()
    raise ValueError('Too many redirects.')

def discover(city,sector):
    global last
    key=(city.casefold(),sector)
    with search_lock:
        if key in cache and time.time()-cache[key][0]<3600:
            return cache[key][1]
        time.sleep(max(0,1.2-(time.monotonic()-last)))
        last=time.monotonic()
        loc=json.loads(fetch('https://nominatim.openstreetmap.org/search?'+urlencode(dict(q=city,format='jsonv2',limit=1)))[1])
        if not loc: raise ValueError('Place not found. Include a city and country.')
        place=loc[0]
        import math
        lat,lon=float(place['lat']),float(place['lon'])
        dx=0.058/max(0.15,math.cos(math.radians(lat)))
        box=f"{lon-dx:.5f},{lat+.058:.5f},{lon+dx:.5f},{lat-.058:.5f}"
        kind=tags[sector].split('=')[1]
        time.sleep(max(0,1.2-(time.monotonic()-last)))
        last=time.monotonic()
        params=dict(q=kind.replace('_',' '),viewbox=box,bounded=1,format='jsonv2',limit=40,extratags=1)
        rows=json.loads(fetch('https://nominatim.openstreetmap.org/search?'+urlencode(params))[1])
        items=[]
        for row in rows:
            if not row.get('name') or row.get('type')!=kind: continue
            r=dict(type=row['osm_type'],id=row['osm_id'])
            t=dict(row.get('extratags') or {},name=row['name'])
            def val(k): return t.get('contact:'+k) or t.get(k,'')
            items.append(dict(name=t['name'],city=city,sector=sector,site=val('website') or val('url'),email=val('email'),phone=val('phone'),
                              source='https://www.openstreetmap.org/'+r['type']+'/'+str(r['id']),address=row.get('display_name','').split(', ',1)[-1][:100]))
        result=dict(place=place['display_name'],items=items)
        cache[key]=time.time(),result
        return result

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def send(self,data,html=False,status=200):
        body=(data if html else json.dumps(data)).encode()
        self.send_response(status)
        self.send_header('Content-Type',('text/html' if html else 'application/json')+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.headers.get('Host')!=addr or self.path!='/': return self.send({},status=404)
        self.send((ROOT/'index.html').read_text(encoding='utf-8-sig').replace('__KEY__',KEY).replace('__TAGS__',json.dumps(list(tags))),True)
    def do_POST(self):
        if self.headers.get('Host')!=addr or self.headers.get('X-App')!=KEY or self.headers.get('Origin')!='http://'+addr:
            return self.send({},status=403)
        try:
            size=int(self.headers['Content-Length'])
            if size>12000000: raise ValueError('Workspace exceeds 12 MB. Export a backup.')
            b=json.loads(self.rfile.read(size))
            if self.path=='/search':
                city=b['city'].strip()
                if not 2<=len(city)<=100: raise ValueError('Enter a city and country.')
                return self.send(discover(city,b['sector']))
            if self.path=='/audit':
                url,html=fetch(b['url'])
                return self.send(dict(url=url,html=html))
            if self.path not in ('/load','/save'): raise ValueError('Unknown request.')
            with lock:
                path=DATA/'workspace.json'
                current=json.loads(path.read_text('utf8')) if path.exists() else {'rev':0}
                if self.path=='/load': return self.send(current)
                if b['rev']!=current['rev']: raise ValueError('Another window changed the data. Reload before editing.')
                b['rev']+=1
                tmp=path.with_suffix('.tmp')
                tmp.write_text(json.dumps(b,ensure_ascii=False),'utf8')
                if path.exists(): path.with_suffix('.bak').write_bytes(path.read_bytes())
                tmp.replace(path)
                self.send({'rev':b['rev']})
        except Exception as e: self.send({'error':str(e) or 'Request failed'},status=400)

if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    addr='127.0.0.1:'+str(server.server_port)
    print('Ultimatrix  |  http://'+addr+'\nKeep this window open while working. Close it to stop.',flush=True)
    if '--test' not in sys.argv: webbrowser.open('http://'+addr)
    server.serve_forever()
