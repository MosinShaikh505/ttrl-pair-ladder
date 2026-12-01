import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from scripts.configure_binance_testnet import save_credentials
from backend.binance_testnet import load_credentials,TestnetError
class TestnetSetupTests(unittest.TestCase):
    def test_private_file_loads_and_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'credentials.json';save_credentials(path,'K'*64,'S'*64)
            self.assertEqual(load_credentials(path).environment,'BINANCE_SPOT_TESTNET')
            if os.name=='posix':self.assertEqual(path.stat().st_mode&0o777,0o600)
            before=path.read_bytes()
            with self.assertRaises(FileExistsError):save_credentials(path,'L'*64,'T'*64)
            self.assertEqual(path.read_bytes(),before)
    def test_repo_destination_refused_before_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'credentials.json'
            with patch('scripts.configure_binance_testnet.ROOT',Path(tmp)):
                with self.assertRaises(TestnetError):save_credentials(path,'K'*64,'S'*64)
            self.assertFalse(path.exists())
    def test_invalid_credentials_not_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'credentials.json'
            with self.assertRaises(TestnetError):save_credentials(path,'bad','bad')
            self.assertFalse(path.exists())
