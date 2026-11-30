"""Disposable local certificate authority for protocol tests only."""
from datetime import datetime,timedelta,timezone
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID,ExtendedKeyUsageOID


def certificates(directory):
    root=Path(directory);root.mkdir(parents=True,exist_ok=True);now=datetime.now(timezone.utc)
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'Disposable test CA')])
    ca=x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=1)).not_valid_after(now+timedelta(days=1)).add_extension(x509.BasicConstraints(ca=True,path_length=0),critical=True).sign(key,hashes.SHA256())
    ca_path=root/'test-ca.pem';ca_path.write_bytes(ca.public_bytes(serialization.Encoding.PEM))
    result={'ca':str(ca_path)}
    for role,usage in [('server',ExtendedKeyUsageOID.SERVER_AUTH),('client',ExtendedKeyUsageOID.CLIENT_AUTH)]:
        private=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        subject=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'localhost' if role=='server' else 'Disposable owner client')])
        builder=x509.CertificateBuilder().subject_name(subject).issuer_name(name).public_key(private.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=1)).not_valid_after(now+timedelta(days=1)).add_extension(x509.ExtendedKeyUsage([usage]),critical=False)
        if role=='server':builder=builder.add_extension(x509.SubjectAlternativeName([x509.DNSName('localhost')]),critical=False)
        cert=builder.sign(key,hashes.SHA256());pem=root/(role+'.pem');pem.write_bytes(cert.public_bytes(serialization.Encoding.PEM));secret=root/(role+'-key.pem');secret.write_bytes(private.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()));secret.chmod(0o600)
        result[role]=str(pem);result[role+'_key']=str(secret)
    return result
