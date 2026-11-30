"""Local single-operator server. Default loopback; shared production auth is out of scope."""
from __future__ import annotations
import argparse,csv,io,json,mimetypes,os,secrets,threading,time,urllib.parse
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from .engine import Engine,Rejected,encode
from .access import AccessPolicy,AccessDenied
from .research import ResearchService,SOURCES
from .wallet import authorize_wallet
from .exchanges import authorized_binance_snapshot
from .performance import PublicSnapshotHub
from .replay import replay
from .health import HealthMonitor
from .strategy_lab import demo
from .spot_research import universe,candles
ROOT=Path(__file__).resolve().parent.parent
TOKEN=secrets.token_urlsafe(32)
class Server(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,address,engine,policy=None):
        super().__init__(address,Handler);self.engine=engine;self.policy=policy or AccessPolicy.from_env();self.research=ResearchService(engine,self.policy);self.public_feed=PublicSnapshotHub(engine,self.policy);self.stream_slots=threading.BoundedSemaphore(16);self.safety=HealthMonitor(engine,self.research)
    def server_close(self):
        self.research.stop.set();self.safety.stop.set();super().server_close()
class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(self,*args):pass
    @property
    def engine(self):return self.server.engine
    def headers_common(self,content_type):
        self.send_header('Content-Type',content_type);self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','same-origin')
        self.send_header('X-Frame-Options','SAMEORIGIN')
    def out(self,body,status=200,content_type='application/json'):
        raw=body if isinstance(body,bytes) else (encode(body) if content_type=='application/json' else body)
        if isinstance(raw,str):raw=raw.encode()
        self.send_response(status);self.headers_common(content_type);self.send_header('Content-Length',str(len(raw)));self.end_headers()
        try:self.wfile.write(raw)
        except (BrokenPipeError,ConnectionResetError):pass
    def origin_ok(self):
        origin=self.headers.get('Origin');host=self.headers.get('Host','')
        return not origin or urllib.parse.urlsplit(origin).netloc==host
    def public_snapshot(self):
        data=self.engine.snapshot()
        data['live']=dict(status='FOUNDER APPROVAL REQUIRED',error=None,market=None,books={},execution='DISABLED',separate_from_paper=True)
        data['access']=self.server.policy.public()
        return data
    def research_credentials(self):
        return self.headers.get('X-Client-Key',''),self.headers.get('X-Founder-Grant','')
    def do_GET(self):
        path=urllib.parse.urlsplit(self.path).path
        if path=='/api/health':return self.out(dict(ok=True,execution='paper-only',version='1.0.0'))
        if path=='/api/session':
            if self.headers.get('Sec-Fetch-Site')=='cross-site':return self.out(dict(error='Cross-site blocked'),403)
            return self.out(dict(token=TOKEN))
        if path=='/api/access':return self.out(dict(**self.server.policy.public(),sources=SOURCES))
        if path=='/api/research':
            try:return self.out(self.server.research.snapshot(*self.research_credentials()))
            except AccessDenied as exc:return self.out(dict(error=str(exc),mode='DEMO'),403)
        if path=='/api/performance':
            if not secrets.compare_digest(self.headers.get('X-Terminal-Token',''),TOKEN):return self.out(dict(error='Operator token required'),403)
            return self.out(dict(public_snapshots=self.server.public_feed.stats(),research=self.server.research.performance(),max_sse_clients=16))
        if path=='/api/health/detail':
            if not secrets.compare_digest(self.headers.get('X-Terminal-Token',''),TOKEN):return self.out(dict(error='Operator token required'),403)
            return self.out(self.server.safety.snapshot())
        if path=='/api/state':return self.out(self.server.public_feed.frame())
        if path=='/api/events':
            if not self.server.stream_slots.acquire(blocking=False):return self.out(dict(error='Stream capacity reached'),503)
            try:
                self.send_response(200);self.headers_common('text/event-stream');self.send_header('Connection','close');self.end_headers()
                previous=None
                for _ in range(600):
                    frame,revision=self.server.public_feed.frame_and_revision()
                    wire=b'data: '+frame+b'\n\n' if frame!=previous else b': heartbeat\n\n'
                    self.wfile.write(wire);self.wfile.flush();previous=frame
                    with self.engine.changed:
                        self.engine.changed.wait_for(lambda:self.engine._revision!=revision or self.server.research.stop.is_set(),timeout=1)
                    if self.server.research.stop.is_set():break
            except (BrokenPipeError,ConnectionResetError):pass
            finally:self.server.stream_slots.release();self.close_connection=True
            return
        if path=='/api/audit':
            with self.engine.lock:return self.out(self.engine.audit())
        if path=='/api/export':
            with self.engine.lock:
                rows=list(self.engine.db.execute('SELECT seq,session,kind,payload,prev,hash FROM events WHERE session=? ORDER BY seq',(self.engine.s['id'],)))
            output=io.StringIO();writer=csv.writer(output);writer.writerow(['sequence','session','kind','payload_json','previous_sha256','sha256']);writer.writerows([tuple(r) for r in rows])
            return self.out(output.getvalue(),content_type='text/csv; charset=utf-8')
        if path=='/api/sessions':
            with self.engine.lock:
                rows=self.engine.db.execute('SELECT id,created,state FROM sessions ORDER BY created DESC LIMIT 50')
                return self.out([dict(id=r['id'],created=r['created'],cash=json.loads(r['state'])['cash'],realized=json.loads(r['state'])['realized']) for r in rows])
        if path.startswith('/api/'):return self.out(dict(error='Not found'),404)
        target=(ROOT/'dist/client'/urllib.parse.unquote(path).lstrip('/')).resolve()
        directory=(ROOT/'dist/client').resolve()
        if not target.is_relative_to(directory):return self.out(dict(error='Not found'),404)
        if path=='/':target=directory/'index.html'
        if not target.is_file():return self.out('Run npm install and npm run build, or use npm run dev.',404,'text/plain')
        return self.out(target.read_bytes(),content_type=mimetypes.guess_type(target)[0] or 'application/octet-stream')
    def do_POST(self):
        if not self.origin_ok() or not secrets.compare_digest(self.headers.get('X-Terminal-Token',''),TOKEN):return self.out(dict(error='Invalid operator token / origin'),403)
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=16384:raise Rejected('Request body must be 1–16384 bytes')
            if self.headers.get('Content-Type','').split(';')[0]!='application/json':raise Rejected('JSON required')
            payload=json.loads(self.rfile.read(length),parse_constant=lambda _:(_ for _ in ()).throw(Rejected('Non-finite JSON')))
            if not isinstance(payload,dict):raise Rejected('JSON object required')
            path=urllib.parse.urlsplit(self.path).path
            if path=='/api/lab/demo':return self.out(demo(payload.get('asset','SOL'),payload.get('strategy','ema_trend')))
            if path=='/api/research/universe':return self.out(universe(self.server.policy,*self.research_credentials(),payload.get('after',''),payload.get('limit',100)))
            if path=='/api/research/candles':return self.out(candles(self.server.policy,*self.research_credentials(),payload.get('symbol'),payload.get('interval','5m'),payload.get('strategy','ema_trend')))
            if path=='/api/command':
                if payload.get('action') in ('run','order') and self.server.safety.late():raise Rejected('Paper worker heartbeat stale; action blocked')
                if payload.get('mode','DEMO')!='DEMO' or payload.get('action') in ('activate_live','set_mode','promote'):
                    raise AccessDenied('Demo commands cannot promote execution mode')
                return self.out(self.engine.command(self.headers.get('Idempotency-Key'),payload))
            if path=='/api/live':
                principal=self.server.research.start(*self.research_credentials(),payload.get('slug'),reference_spot=payload.get('reference_spot') is True,reference_binance=payload.get('reference_binance') is True,stream=payload.get('stream') is True)
                threading.Thread(target=self.server.research.poll_once,daemon=True).start()
                return self.out(dict(ok=True,status='CONNECTING',mode='RESEARCH_READ_ONLY',expires_at=principal['expires_at']),202)
            if path=='/api/research/replay':
                return self.out(replay(self.engine,self.server.policy,*self.research_credentials(),payload.get('slug'),payload.get('after',0),payload.get('through'),payload.get('limit',100)))
            if path=='/api/binance/read':
                return self.out(authorized_binance_snapshot(self.server.policy,*self.research_credentials()))
            if path=='/api/wallet/authorize':
                return self.out(authorize_wallet(self.server.policy,*self.research_credentials(),payload.get('address'),payload.get('chain_id')))
            if path=='/api/research/stop':
                self.server.research.stop_job(*self.research_credentials());return self.out(dict(ok=True,status='LOCKED'))
            if path in ('/api/mode','/api/execute','/api/orders/live'):
                raise AccessDenied('Live execution is not implemented and cannot be activated')
            return self.out(dict(error='Not found'),404)
        except AccessDenied as exc:return self.out(dict(error=str(exc),mode='DEMO'),403)
        except (ValueError,TypeError,KeyError) as exc:return self.out(dict(error=str(exc)),422)
        except Exception:
            return self.out(dict(error='Internal error; operation not confirmed. Check journal before retrying.'),500)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--host',default='127.0.0.1');parser.add_argument('--port',type=int,default=8787);parser.add_argument('--db',default=str(ROOT/'data/terminal.sqlite3'));args=parser.parse_args()
    engine=Engine(args.db);worker=threading.Thread(target=engine.worker,daemon=True);worker.start()
    server=Server((args.host,args.port),engine)
    watchdog=threading.Thread(target=server.safety.worker,daemon=True);watchdog.start()
    observer=threading.Thread(target=server.research.worker,daemon=True);observer.start()
    print(f'TTRL research terminal listening on {args.host}:{args.port}; synthetic paper execution only',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        server.research.stop.set();server.safety.stop.set();engine.stop.set();worker.join();observer.join();watchdog.join();server.server_close();engine.close()
if __name__=='__main__':main()
