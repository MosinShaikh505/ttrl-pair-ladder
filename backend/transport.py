"""Optional direct TLS listener with mandatory owner-client certificates."""
import os
import ssl
from pathlib import Path


def server_context(certificate,private_key,client_ca):
    if not all((certificate,private_key,client_ca)):
        raise ValueError('Direct TLS requires server certificate, private key and owner client CA')
    key=Path(private_key)
    if os.name=='posix' and key.stat().st_mode&0o077:
        raise ValueError('TLS private key must have private file permissions')
    context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version=ssl.TLSVersion.TLSv1_2
    context.options|=ssl.OP_NO_COMPRESSION
    context.load_cert_chain(certificate,private_key)
    context.load_verify_locations(cafile=client_ca)
    context.verify_mode=ssl.CERT_REQUIRED
    return context
