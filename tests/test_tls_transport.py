import json
import ssl
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from backend.engine import Engine
from backend.server import Server
from backend.operator_auth import OperatorAuth,credential
from backend.transport import server_context
from tests.deployment_fixture import DeploymentFixture
from tests.tls_fixture import certificates


class TLSTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();root=Path(self.tmp.name);self.c=certificates(root/'tls');self.f=DeploymentFixture(root/'activation');self.e=Engine(root/'paper.sqlite')
        path=root/'operator-account.json';path.write_text(json.dumps(credential('temporary-operator-password')));path.chmod(0o600)
        self.server=Server(('127.0.0.1',0),self.e,deployment=self.f.policy,operator=OperatorAuth(path));self.server.require_https=True
        self.server.tls_context=server_context(self.c['server'],self.c['server_key'],self.c['ca'])
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.base='https://localhost:'+str(self.server.server_port)
        self.context=ssl.create_default_context(cafile=self.c['ca']);self.context.load_cert_chain(self.c['client'],self.c['client_key'])

    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.e.close();self.tmp.cleanup()

    def test_real_mtls_login_and_encrypted_authenticated_state(self):
        req=urllib.request.Request(self.base+'/api/operator/login',data=b'{"password":"temporary-operator-password"}',headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(req,context=self.context,timeout=3) as response:
            self.assertIn('; Secure',response.headers['Set-Cookie']);self.assertIn('max-age',response.headers['Strict-Transport-Security']);cookie=response.headers['Set-Cookie'].split(';')[0]
        with urllib.request.urlopen(urllib.request.Request(self.base+'/api/state',headers={'Cookie':cookie}),context=self.context,timeout=3) as response:self.assertEqual(json.load(response)['cash'],10000)

    def test_missing_client_certificate_refused(self):
        context=ssl.create_default_context(cafile=self.c['ca'])
        with self.assertRaises((ssl.SSLError,urllib.error.URLError,ConnectionError,OSError)):
            urllib.request.urlopen(self.base+'/api/health',context=context,timeout=3)

    def test_untrusted_server_certificate_refused(self):
        context=ssl.create_default_context();context.load_cert_chain(self.c['client'],self.c['client_key'])
        with self.assertRaises(urllib.error.URLError):urllib.request.urlopen(self.base+'/api/health',context=context,timeout=3)

    def test_partial_configuration_refused(self):
        with self.assertRaises(ValueError):server_context(self.c['server'],None,self.c['ca'])

    def test_idle_tcp_client_does_not_block_tls_accept_loop(self):
        import socket
        idle=socket.create_connection(('127.0.0.1',self.server.server_port),timeout=2)
        try:
            with urllib.request.urlopen(self.base+'/api/health',context=self.context,timeout=3) as response:self.assertTrue(json.load(response)['ok'])
        finally:idle.close()
