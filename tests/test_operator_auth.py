import json
import os
import tempfile
import unittest
from pathlib import Path
from backend.operator_auth import OperatorAuth, credential
from backend.access import AccessDenied

PASSWORD='temporary-test-operator-password'


class OperatorAuthTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'operator-account.json'
        self.path.write_text(json.dumps(credential(PASSWORD)));self.path.chmod(0o600)
        self.now=0;self.auth=OperatorAuth(self.path,clock=lambda:self.now)

    def tearDown(self):
        self.tmp.cleanup()

    def cookie(self):
        return 'ttrl_operator='+self.auth.login(PASSWORD)

    def test_no_config_fails_closed(self):
        with self.assertRaises(AccessDenied):OperatorAuth().require('')

    def test_unknown_and_missing_cookie_denied(self):
        for value in ['', 'ttrl_operator=guessed', 'other=abc']:
            with self.assertRaises(AccessDenied):self.auth.require(value)

    def test_login_and_logout(self):
        cookie=self.cookie();self.assertTrue(self.auth.require(cookie));self.auth.logout(cookie)
        with self.assertRaises(AccessDenied):self.auth.require(cookie)

    def test_expiry(self):
        cookie=self.cookie();self.now=1800
        with self.assertRaises(AccessDenied):self.auth.require(cookie)

    def test_password_rotation_invalidates_sessions(self):
        cookie=self.cookie();self.path.write_text(json.dumps(credential(PASSWORD+'new')))
        with self.assertRaises(AccessDenied):self.auth.require(cookie)
        with self.assertRaises(AccessDenied):self.auth.login(PASSWORD)

    def test_incorrect_password_never_creates_session(self):
        with self.assertRaises(AccessDenied):self.auth.login(PASSWORD+'bad')
        self.assertEqual(self.auth.sessions,{})

    def test_no_plaintext_saved(self):
        self.assertNotIn(PASSWORD,self.path.read_text())

    def test_missing_or_corrupt_configuration_revokes(self):
        cookie=self.cookie();self.path.write_text('{}')
        with self.assertRaises(AccessDenied):self.auth.require(cookie)

    def test_file_permissions(self):
        if os.name!='posix':self.skipTest('POSIX permissions')
        self.path.chmod(0o644)
        with self.assertRaises(AccessDenied):self.auth.login(PASSWORD)

    def test_restart_does_not_keep_sessions(self):
        with self.assertRaises(AccessDenied):OperatorAuth(self.path).require(self.cookie())

    def test_password_length_bounds(self):
        for value in ['short','x'*257,None]:
            with self.assertRaises(ValueError):credential(value)
