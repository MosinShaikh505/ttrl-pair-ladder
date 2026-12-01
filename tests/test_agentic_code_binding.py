import unittest
from pathlib import Path
from unittest.mock import patch
from backend.access import strategy_digest,ROOT
class AgentCodeBindingTests(unittest.TestCase):
    def test_each_agent_policy_module_changes_founder_digest(self):
        before=strategy_digest();read=Path.read_bytes
        for name in ('binance_testnet.py','agentic_planner.py','agentic_coordinator.py','agentic_paper_bridge.py'):
            with self.subTest(module=name):
                def changed(path):
                    raw=read(path)
                    return raw+b'\n# simulated policy change' if path==ROOT/'backend'/name else raw
                with patch.object(Path,'read_bytes',changed):self.assertNotEqual(strategy_digest(),before)
