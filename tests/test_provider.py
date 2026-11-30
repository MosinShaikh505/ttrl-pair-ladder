import time,unittest
from backend.market import PolymarketReader
class ProviderTests(unittest.TestCase):
 def test_metadata_maps_both_outcomes_without_executing(self):
  r=PolymarketReader();r.get=lambda *args,**kw:[dict(conditionId='c1',slug='btc-updown-5m-test',question='BTC?',outcomes='["Up", "Down"]',clobTokenIds='["1", "2"]',closed=False)]
  m=r.discover('btc-updown-5m-test');self.assertEqual(m['tokens'],['1','2']);self.assertEqual(r.public()['execution'],'DISABLED')
 def test_provider_error_removes_old_book(self):
  r=PolymarketReader();r.market=dict(id='c1',outcomes=['Up','Down'],tokens=['1','2']);r.books={'fake':'old'}
  def broken(*a,**kw):raise ValueError('403 Forbidden')
  r.get=broken
  with self.assertRaises(ValueError):r.poll()
  self.assertEqual(r.public()['books'],{});self.assertEqual(r.status,'BLOCKED')
 def test_stale_book_rejected(self):
  r=PolymarketReader();r.market=dict(id='c1',outcomes=['Up','Down'],tokens=['1','2'])
  r.get=lambda *a,**kw:dict(timestamp=int((time.time()-60)*1000),bids=[dict(price='.4',size='10')],asks=[dict(price='.5',size='10')])
  with self.assertRaisesRegex(ValueError,'Stale'):r.poll()
 def test_crossed_book_rejected(self):
  r=PolymarketReader();r.market=dict(id='c1',outcomes=['Up','Down'],tokens=['1','2'])
  r.get=lambda *a,**kw:dict(timestamp=int(time.time()*1000),bids=[dict(price='.6',size='10')],asks=[dict(price='.5',size='10')])
  with self.assertRaisesRegex(ValueError,'crossed'):r.poll()
 def test_read_snapshot_is_freshness_gated(self):
  r=PolymarketReader();r.books={'Up':{'asks':[]}};r.status='LIVE READ ONLY';r.last_success=time.time()-16
  self.assertEqual(r.public()['status'],'STALE');self.assertEqual(r.public()['books'],{})
 def test_source_timestamp_expires_even_when_recently_received(self):
  r=PolymarketReader();r.books={'Up':{'timestamp':time.time()-16}};r.status='LIVE READ ONLY';r.last_success=time.time()
  self.assertEqual(r.public()['status'],'STALE');self.assertEqual(r.public()['books'],{})
 def test_slug_rejects_urls(self):
  with self.assertRaises(ValueError):PolymarketReader().discover('https://other.example/')
if __name__=='__main__':unittest.main()
