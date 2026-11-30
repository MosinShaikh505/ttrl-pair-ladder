import unittest
from backend.firewall import RequestGuard
class GuardTests(unittest.TestCase):
 def test_host_validation(self):
  g=RequestGuard()
  for host in ['localhost:8787','127.0.0.1:4173','[::1]:8787']:self.assertTrue(g.allowed_host(host))
  for host in ['', 'attacker.test:8787','localhost@attacker.test','localhost/evil','localhost:999999','localhost,attacker.test']:self.assertFalse(g.allowed_host(host))
 def test_post_rate_and_replenishment(self):
  now=[0.];g=RequestGuard(clock=lambda:now[0]);self.assertTrue(all(g.allow('ip','POST') for _ in range(30)));self.assertFalse(g.allow('ip','POST'));now[0]=1;self.assertTrue(g.allow('ip','POST'))
 def test_ip_and_method_isolation(self):
  g=RequestGuard()
  for _ in range(30):g.allow('ip','POST')
  self.assertTrue(g.allow('other','POST'));self.assertTrue(g.allow('ip','GET'))
 def test_bounded_buckets(self):
  g=RequestGuard()
  for i in range(2500):g.allow(str(i),'GET')
  self.assertEqual(len(g.buckets),2048)
