"""Provision or rotate the local operator password without storing plaintext."""
import argparse
import getpass
import json
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.operator_auth import credential


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    password = getpass.getpass('Operator password (16–256 characters): ')
    if password != getpass.getpass('Repeat operator password: '):
        raise SystemExit('Passwords do not match')
    value = credential(password)
    # New file only: rotate by provisioning another path, then updating the service.
    fd = os.open(args.out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as output:
        json.dump(value, output)
        output.flush()
        os.fsync(output.fileno())
    print('Operator password hash provisioned; keep this file outside the repository.')


if __name__ == '__main__':
    main()
