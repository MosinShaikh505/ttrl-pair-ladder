"""Single-operator password login and expiring, revocable in-memory sessions."""
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from http.cookies import SimpleCookie, CookieError
from pathlib import Path
from .access import AccessDenied, strict_json

COOKIE = 'ttrl_operator'


def credential(password):
    if not isinstance(password, str) or not 16 <= len(password) <= 256:
        raise ValueError('Operator password must contain 16–256 characters')
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=32768, r=8, p=1,
                            maxmem=64*1024*1024, dklen=32)
    return dict(schema=1, salt=salt.hex(), digest=digest.hex())


class OperatorAuth:
    def __init__(self, path=None, clock=time.monotonic):
        self.path = Path(path) if path else None
        self.clock = clock
        self.lock = threading.Lock()
        self.slots = threading.BoundedSemaphore(2)
        self.sessions = {}

    @classmethod
    def from_env(cls):
        return cls(os.environ.get('TTRL_OPERATOR_FILE'))

    def configuration(self):
        try:
            if not self.path or self.path.stat().st_size > 4096:
                raise ValueError('Missing operator credentials')
            if os.name == 'posix' and self.path.stat().st_mode & 0o077:
                raise ValueError('Operator credentials require private file permissions')
            raw = self.path.read_bytes()
            config = strict_json(raw)
            salt, digest = bytes.fromhex(config['salt']), bytes.fromhex(config['digest'])
            if config.get('schema') != 1 or len(salt) != 16 or len(digest) != 32:
                raise ValueError('Invalid operator credentials')
            return salt, digest, hashlib.sha256(raw).digest()
        except Exception as exc:
            raise AccessDenied('Operator access is not provisioned') from exc

    def login(self, password):
        if not isinstance(password, str) or not 16 <= len(password) <= 256:
            raise AccessDenied('Invalid operator credentials')
        if not self.slots.acquire(blocking=False):
            raise AccessDenied('Login capacity reached; retry later')
        try:
            salt, expected, version = self.configuration()
            actual = hashlib.scrypt(password.encode(), salt=salt, n=32768, r=8, p=1,
                                    maxmem=64*1024*1024, dklen=32)
            if not hmac.compare_digest(actual, expected):
                raise AccessDenied('Invalid operator credentials')
            # Rotation during password verification must invalidate this login.
            if self.configuration()[2] != version:
                raise AccessDenied('Operator credentials changed; sign in again')
            token = secrets.token_urlsafe(32)
            now = self.clock()
            with self.lock:
                self.sessions = {k:v for k,v in self.sessions.items() if v[0] > now and v[1] == version}
                if len(self.sessions) >= 64:
                    self.sessions.pop(next(iter(self.sessions)))
                self.sessions[hashlib.sha256(token.encode()).digest()] = (now + 1800, version)
            return token
        finally:
            self.slots.release()

    @staticmethod
    def token(header):
        try:
            jar = SimpleCookie()
            jar.load(header or '')
            return jar[COOKIE].value if COOKIE in jar else ''
        except CookieError:
            return ''

    def require(self, header):
        _, _, version = self.configuration()
        key = hashlib.sha256(self.token(header).encode()).digest()
        with self.lock:
            session = self.sessions.get(key)
            if not session or session[0] <= self.clock() or session[1] != version:
                self.sessions.pop(key, None)
                raise AccessDenied('Operator sign-in required')
        return True

    def logout(self, header):
        key = hashlib.sha256(self.token(header).encode()).digest()
        with self.lock:
            self.sessions.pop(key, None)

    def clear(self):
        with self.lock:
            self.sessions.clear()
