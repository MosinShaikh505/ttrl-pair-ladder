"""Local single-operator server with password sessions. Shared multi-user RBAC is out of scope."""
from __future__ import annotations
import argparse,csv,io,json,mimetypes,os,secrets,threading,time,urllib.parse,socket,ssl,sys
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from .engine import Engine,Rejected,encode
from .access import AccessPolicy,AccessDenied,strict_json
from .deployment import DeploymentLicense
from .operator_auth import OperatorAuth, COOKIE
from .firewall import RequestGuard
from .research import ResearchService,SOURCES
from .wallet import authorize_wallet
from .exchanges import authorized_binance_snapshot
from .performance import PublicSnapshotHub
from .replay import replay
from .raw_archive import list_runs,verify_run
from .live_paper import ObservedPaper
from .paper_strategy import PaperStrategy
from .market_rotation import MarketRotation
from .transport import server_context
from .health import HealthMonitor
from .strategy_lab import demo
from .strategy_evaluation import demo as evaluate_demo
from .evaluation_store import EvaluationStore
from .spot_research import universe,candles
ROOT=Path(__file__).resolve().parent.parent
TOKEN=secrets.token_urlsafe(32)
class Server(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,address,engine,policy=None,deployment=None,operator=None):
        super().__init__(address,Handler);self.tls_context=None;self.operator=operator or OperatorAuth.from_env();self.engine=engine;self.policy=policy or AccessPolicy.from_env();self.research=ResearchService(engine,self.policy);self.observed_paper=ObservedPaper(engine,self.policy);self.evaluations=EvaluationStore(engine,self.policy);self.paper_strategy=PaperStrategy(self.observed_paper);self.rotation=MarketRotation(self.research,self.paper_strategy);self.public_feed=PublicSnapshotHub(engine,self.policy);self.stream_slots=threading.BoundedSemaphore(16);self.safety=HealthMonitor(engine,self.research);self.deployment=deployment or DeploymentLicense.from_env();self.guard=RequestGuard();self.require_https=os.environ.get('TTRL_REQUIRE_HTTPS')=='1';self.trusted_proxies=set(os.environ.get('TTRL_TRUSTED_PROXY_IPS','127.0.0.1,::1').split(','));self.request_slots=threading.BoundedSemaphore(32)
    def get_request(self):
        connection,address=super().get_request()
        if self.tls_context:
            try:
                connection.settimeout(10)
                connection=self.tls_context.wrap_socket(connection,server_side=True,do_handshake_on_connect=False)
            except Exception:
                connection.close();raise
        return connection,address
    def handle_error(self,request,client_address):
        if isinstance(sys.exc_info()[1],ssl.SSLError):return
        super().handle_error(request,client_address)
    def enforce_deployment(self):
        try:self.deployment.check();return True
        except AccessDenied:
            self.rotation.pause('Owner deployment license unavailable');self.paper_strategy.pause('Owner deployment license unavailable');self.research.stop.set();self.operator.clear()
            with self.research.lock:
                self.research.job=None;self.research.generation+=1;self.research.reader.books={};self.research.status='LOCKED'
            if self.engine.lock.acquire(timeout=.05):
                try:
                    if self.engine.s['running']:
                        self.engine.s['running']=False;self.engine.s['killed']=True;self.engine.log('LICENSE_LOCK',dict(reason='Owner deployment license unavailable'));self.engine._persist()
                finally:self.engine.lock.release()
            return False
    def process_request(self,request,client_address):
        if not self.request_slots.acquire(blocking=False):
            request.close();return
        try:super().process_request(request,client_address)
        except Exception:self.request_slots.release();raise
    def process_request_thread(self,request,client_address):
        try:super().process_request_thread(request,client_address)
        finally:self.request_slots.release()
    def server_close(self):
        self.rotation.pause('Server stopping');self.rotation.stop.set();self.paper_strategy.pause('Server stopping');self.paper_strategy.stop.set();self.research.stop.set();self.safety.stop.set();super().server_close()
class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    server_version='TTRL'
    sys_version=''
    def setup(self):
        super().setup();self.connection.settimeout(10)
    def secure_transport(self):
        return isinstance(self.connection,ssl.SSLSocket) or self.client_address[0] in self.server.trusted_proxies and self.headers.get('X-Forwarded-Proto')=='https'
    def gate(self):
        if len(self.path)>2048 or len(self.headers.get_all('Host',[]))!=1 or not self.server.guard.allowed_host(self.headers.get('Host')):
            self.close_connection=True;self.out(dict(error='Host/request rejected'),400);return False
        if (self.server.require_https or self.client_address[0] not in ('127.0.0.1','::1')) and not self.secure_transport():
            self.close_connection=True;self.out(dict(error='HTTPS through the trusted TLS proxy is required'),426);return False
        if self.path.startswith('/api/') and self.headers.get('Sec-Fetch-Site')=='cross-site':
            self.close_connection=True;self.out(dict(error='Cross-site API request rejected'),403);return False
        if not self.server.guard.allow(self.client_address[0],self.command):
            self.close_connection=True;self.out(dict(error='Rate limit reached'),429);return False
        try:self.server.deployment.check();return True
        except AccessDenied as exc:
            self.close_connection=True;self.out(dict(error=str(exc),mode='LOCKED',live_execution=False),423);return False
    def log_message(self,*args):pass
    @property
    def engine(self):return self.server.engine
    def headers_common(self,content_type):
        self.send_header('Content-Type',content_type);self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','same-origin')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        if self.secure_transport():self.send_header('Strict-Transport-Security','max-age=31536000')
        self.send_header('Permissions-Policy','camera=(), microphone=(), geolocation=()')
    def out(self,body,status=200,content_type='application/json',cookie=None):
        raw=body if isinstance(body,bytes) else (encode(body) if content_type=='application/json' else body)
        if isinstance(raw,str):raw=raw.encode()
        self.send_response(status);self.headers_common(content_type)
        if cookie:self.send_header('Set-Cookie',cookie)
        self.send_header('Content-Length',str(len(raw)));self.end_headers()
        try:self.wfile.write(raw)
        except (BrokenPipeError,ConnectionResetError,TimeoutError):pass
    def origin_ok(self):
        origin=self.headers.get('Origin');host=self.headers.get('Host','')
        if not origin:return True
        try:
            parsed=urllib.parse.urlsplit(origin)
            return parsed.scheme in ('http','https') and parsed.netloc==host and not parsed.path and not parsed.query and not parsed.fragment
        except ValueError:return False
    def public_snapshot(self):
        data=self.engine.snapshot()
        data['live']=dict(status='FOUNDER APPROVAL REQUIRED',error=None,market=None,books={},execution='DISABLED',separate_from_paper=True)
        data['access']=self.server.policy.public()
        return data
    def research_credentials(self):
        return self.headers.get('X-Client-Key',''),self.headers.get('X-Founder-Grant','')
    def do_GET(self):
        if not self.gate():return
        path=urllib.parse.urlsplit(self.path).path
        if path=='/api/health':return self.out(dict(ok=True,execution='paper-only',version='1.0.0'))
        if path.startswith('/api/'):
            try:self.server.operator.require(self.headers.get('Cookie'))
            except AccessDenied as exc:return self.out(dict(error=str(exc)),401)
        if path=='/api/session':
            if self.headers.get('Sec-Fetch-Site')=='cross-site':return self.out(dict(error='Cross-site blocked'),403)
            return self.out(dict(token=TOKEN))
        if path=='/api/access':return self.out(dict(**self.server.policy.public(),sources=SOURCES))
        if path=='/api/research':
            try:return self.out(self.server.research.snapshot(*self.research_credentials()))
            except AccessDenied as exc:return self.out(dict(error=str(exc),mode='DEMO'),403)
        if path in ('/api/research/rotation','/api/research/strategy','/api/research/paper'):
            try:
                values=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
                if any(len(v)!=1 for v in values.values()):raise ValueError('Duplicate read query fields refused')
                slug=values.get('slug',[None])[0];account=values.get('account',[None])[0]
                if path=='/api/research/rotation':return self.out(self.server.rotation.snapshot(*self.research_credentials()))
                if path=='/api/research/strategy':return self.out(self.server.paper_strategy.snapshot(*self.research_credentials(),slug,account))
                return self.out(self.server.observed_paper.snapshot(*self.research_credentials(),slug,account))
            except AccessDenied as exc:return self.out(dict(error=str(exc)),403)
            except (ValueError,TypeError,KeyError) as exc:return self.out(dict(error=str(exc)),422)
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
                    try:self.server.operator.require(self.headers.get('Cookie'))
                    except AccessDenied:
                        self.wfile.write(b'event: operator_locked\ndata: {"locked":true}\n\n');self.wfile.flush();break
                    try:self.server.deployment.check()
                    except AccessDenied:
                        self.wfile.write(b'event: license_locked\ndata: {"locked":true}\n\n');self.wfile.flush();break
                    frame,revision=self.server.public_feed.frame_and_revision()
                    wire=b'data: '+frame+b'\n\n' if frame!=previous else b': heartbeat\n\n'
                    self.wfile.write(wire);self.wfile.flush();previous=frame
                    with self.engine.changed:
                        self.engine.changed.wait_for(lambda:self.engine._revision!=revision or self.server.research.stop.is_set(),timeout=1)
                    if self.server.research.stop.is_set():
                        try:self.server.deployment.check()
                        except AccessDenied:self.wfile.write(b'event: license_locked\ndata: {"locked":true}\n\n');self.wfile.flush()
                        break
            except (BrokenPipeError,ConnectionResetError,TimeoutError):pass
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
        if not self.gate():return
        self.close_connection=True # never reuse a rejected/unread request body
        path=urllib.parse.urlsplit(self.path).path
        if not self.origin_ok():return self.out(dict(error='Invalid origin'),403)
        if path!='/api/operator/login':
            try:self.server.operator.require(self.headers.get('Cookie'))
            except AccessDenied as exc:return self.out(dict(error=str(exc)),401)
            if not secrets.compare_digest(self.headers.get('X-Terminal-Token',''),TOKEN):return self.out(dict(error='Invalid operator token'),403)
        try:
            if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[]))!=1:raise Rejected('Ambiguous request framing rejected')
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=16384:raise Rejected('Request body must be 1–16384 bytes')
            if self.headers.get('Content-Type','').split(';')[0]!='application/json':raise Rejected('JSON required')
            payload=strict_json(self.rfile.read(length))
            if not isinstance(payload,dict):raise Rejected('JSON object required')
            path=urllib.parse.urlsplit(self.path).path
            if path=='/api/operator/login':
                try:session=self.server.operator.login(payload.get('password'))
                except AccessDenied as exc:return self.out(dict(error=str(exc)),401)
                # Remote service is supported only through a TLS proxy configured to overwrite this header.
                secure='; Secure' if self.secure_transport() else ''
                if self.client_address[0] not in ('127.0.0.1','::1') and not secure:
                    self.server.operator.clear();return self.out(dict(error='Remote operator login requires HTTPS proxy'),403)
                return self.out(dict(ok=True,token=TOKEN,expires_in=1800),cookie=f'{COOKIE}={session}; HttpOnly; SameSite=Strict; Path=/api/; Max-Age=1800'+secure)
            if path=='/api/operator/logout':
                self.server.operator.logout(self.headers.get('Cookie'));self.server.rotation.pause('Operator signed out');self.server.paper_strategy.pause('Operator signed out')
                return self.out(dict(ok=True),cookie=f'{COOKIE}=; HttpOnly; SameSite=Strict; Path=/api/; Max-Age=0'+('; Secure' if self.secure_transport() else ''))
            if path=='/api/research/evaluations':
                store=self.server.evaluations;credentials=self.research_credentials();symbol=payload.get('symbol');action=payload.get('action')
                if action=='list':return self.out(store.list(*credentials,symbol))
                if action=='load':return self.out(store.load(*credentials,symbol,payload.get('id')))
                if action=='verify':return self.out(store.reproduce(*credentials,symbol,payload.get('id')))
                raise Rejected('Unknown evaluation archive action')
            if path=='/api/lab/evaluate':return self.out(evaluate_demo(payload.get('asset','SOL')))
            if path=='/api/research/evaluate':return self.out(self.server.evaluations.run(*self.research_credentials(),payload.get('symbol'),payload.get('interval','5m')))
            if path=='/api/lab/demo':return self.out(demo(payload.get('asset','SOL'),payload.get('strategy','ema_trend')))
            if path=='/api/research/universe':return self.out(universe(self.server.policy,*self.research_credentials(),payload.get('after',''),payload.get('limit',100)))
            if path=='/api/research/candles':return self.out(candles(self.server.policy,*self.research_credentials(),payload.get('symbol'),payload.get('interval','5m'),payload.get('strategy','ema_trend')))
            if path=='/api/command':
                if payload.get('action') in ('run','order') and self.server.safety.late():raise Rejected('Paper worker heartbeat stale; action blocked')
                if payload.get('mode','DEMO')!='DEMO' or payload.get('action') in ('activate_live','set_mode','promote'):
                    raise AccessDenied('Demo commands cannot promote execution mode')
                return self.out(self.engine.command(self.headers.get('Idempotency-Key'),payload))
            if path=='/api/live':
                if self.server.rotation.active():raise Rejected('Pause approved rotation before manual observer changes')
                principal=self.server.research.start(*self.research_credentials(),payload.get('slug'),reference_spot=payload.get('reference_spot') is True,reference_binance=payload.get('reference_binance') is True,stream=payload.get('stream') is True,record_raw=payload.get('record_raw') is True)
                threading.Thread(target=self.server.research.poll_once,daemon=True).start()
                return self.out(dict(ok=True,status='CONNECTING',mode='RESEARCH_READ_ONLY',expires_at=principal['expires_at']),202)
            if path=='/api/research/rotation':
                if payload.get('mode','RESEARCH_READ_ONLY')!='RESEARCH_READ_ONLY':raise AccessDenied('Rotation is read-only; real execution cannot be enabled')
                rotation=self.server.rotation;credentials=self.research_credentials();action=payload.get('action')
                if action=='pause':rotation.pause();return self.out(dict(ok=True,status='PAUSED',execution='DISABLED'))
                if action=='state':return self.out(rotation.snapshot(*credentials))
                if action=='start':
                    cookie=self.headers.get('Cookie')
                    def rotation_guard():self.server.operator.require(cookie);self.server.deployment.check()
                    return self.out(rotation.start(*credentials,payload.get('markets'),rotation_guard))
                raise Rejected('Unknown approved rotation action')
            if path=='/api/research/strategy':
                if payload.get('mode','PAPER')!='PAPER':raise AccessDenied('Only virtual paper strategies are available')
                strategy=self.server.paper_strategy;credentials=self.research_credentials();slug=payload.get('slug');account=payload.get('account');action=payload.get('action')
                if action=='pause':strategy.pause();return self.out(dict(ok=True,status='PAUSED',execution='DISABLED'))
                if action=='state':return self.out(strategy.snapshot(*credentials,slug,account))
                if action=='start':
                    cookie=self.headers.get('Cookie')
                    def guard():
                        self.server.operator.require(cookie);self.server.deployment.check()
                        if self.server.safety.late():raise AccessDenied('Paper worker heartbeat stale')
                        observed=self.server.research.job
                        if not observed or observed['slug']!=slug or observed['client_key']!=credentials[0] or self.server.research.status!='OBSERVING':raise AccessDenied('Matching approved observer is not active')
                    return self.out(strategy.start(*credentials,slug,account,guard))
                raise Rejected('Unknown paper strategy action')
            if path=='/api/research/paper':
                if payload.get('mode','PAPER')!='PAPER':raise AccessDenied('Observed paper accounts cannot enable real execution')
                paper=self.server.observed_paper;credentials=self.research_credentials();slug=payload.get('slug');action=payload.get('action')
                if action=='create':return self.out(paper.create(*credentials,slug))
                if action=='state':return self.out(paper.snapshot(*credentials,slug,payload.get('account')))
                if action=='order' and self.server.paper_strategy.active(payload.get('account')):raise Rejected('Pause automated paper strategy before manual orders')
                if action=='order':return self.out(paper.order(*credentials,slug,payload.get('account'),self.headers.get('Idempotency-Key'),payload.get('order')))
                raise Rejected('Unknown observed paper action')
            if path=='/api/research/raw/runs':return self.out(list_runs(self.engine,self.server.policy,*self.research_credentials(),payload.get('slug')))
            if path=='/api/research/raw/verify':return self.out(verify_run(self.engine,self.server.policy,*self.research_credentials(),payload.get('slug'),payload.get('run_id')))
            if path=='/api/research/replay':
                return self.out(replay(self.engine,self.server.policy,*self.research_credentials(),payload.get('slug'),payload.get('after',0),payload.get('through'),payload.get('limit',100)))
            if path=='/api/binance/read':
                return self.out(authorized_binance_snapshot(self.server.policy,*self.research_credentials()))
            if path=='/api/wallet/authorize':
                return self.out(authorize_wallet(self.server.policy,*self.research_credentials(),payload.get('address'),payload.get('chain_id')))
            if path=='/api/research/stop':
                self.server.rotation.pause('Research observer stopped');self.server.research.stop_job(*self.research_credentials());self.server.paper_strategy.pause('Research observer stopped');return self.out(dict(ok=True,status='LOCKED'))
            if path in ('/api/mode','/api/execute','/api/orders/live'):
                raise AccessDenied('Live execution is not implemented and cannot be activated')
            return self.out(dict(error='Not found'),404)
        except AccessDenied as exc:return self.out(dict(error=str(exc),mode='DEMO'),403)
        except (ValueError,TypeError,KeyError) as exc:return self.out(dict(error=str(exc)),422)
        except Exception:
            return self.out(dict(error='Internal error; operation not confirmed. Check journal before retrying.'),500)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--host',default='127.0.0.1');parser.add_argument('--port',type=int,default=8787);parser.add_argument('--db',default=str(ROOT/'data/terminal.sqlite3'));parser.add_argument('--tls-cert');parser.add_argument('--tls-key');parser.add_argument('--tls-client-ca');args=parser.parse_args()
    tls=None
    if any((args.tls_cert,args.tls_key,args.tls_client_ca)):
        try:tls=server_context(args.tls_cert,args.tls_key,args.tls_client_ca)
        except Exception as exc:raise SystemExit('Direct TLS configuration failed: '+str(exc))
    deployment=DeploymentLicense.from_env()
    try:deployment.check()
    except AccessDenied as exc:raise SystemExit(str(exc))
    operator=OperatorAuth.from_env()
    try:operator.configuration()
    except AccessDenied as exc:raise SystemExit(str(exc))
    engine=Engine(args.db);worker=threading.Thread(target=engine.worker,daemon=True);worker.start()
    server=Server((args.host,args.port),engine,deployment=deployment,operator=operator)
    if tls:server.tls_context=tls
    def license_watch():
        while not server.safety.stop.wait(.5):server.enforce_deployment()
    license_worker=threading.Thread(target=license_watch,daemon=True);license_worker.start()
    watchdog=threading.Thread(target=server.safety.worker,daemon=True);watchdog.start()
    observer=threading.Thread(target=server.research.worker,daemon=True);observer.start()
    strategy_worker=threading.Thread(target=server.paper_strategy.worker,daemon=True);strategy_worker.start()
    rotation_worker=threading.Thread(target=server.rotation.worker,daemon=True);rotation_worker.start()
    print(f'TTRL research terminal listening on {args.host}:{args.port}; synthetic paper execution only',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        server.rotation.pause('Server stopping');server.rotation.stop.set();rotation_worker.join();server.paper_strategy.pause('Server stopping');server.paper_strategy.stop.set();strategy_worker.join();server.research.stop.set();server.safety.stop.set();engine.stop.set();worker.join();observer.join();watchdog.join();license_worker.join();server.server_close();engine.close()
if __name__=='__main__':main()
