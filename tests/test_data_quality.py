import copy,unittest
from backend.data_quality import assess

class QualityTests(unittest.TestCase):
    def setUp(self):self.live={'market':{'outcomes':['UP','DOWN'],'tokens':['1','2']},'books':{o:{'token':str(i+1),'timestamp':100,'bids':[[.4,5]],'asks':[[.5,5]]} for i,o in enumerate(['UP','DOWN'])}}
    def test_fresh_aligned_pass(self):self.assertTrue(assess(self.live,101)['safe_for_snapshot_paper'])
    def test_pair_skew_blocks_individually_fresh_books(self):
        self.live['books']['UP']['timestamp']=96
        self.assertIn('ASYNC_PAIR_SKEW',assess(self.live,101)['reasons'])
    def test_stale(self):self.assertIn('STALE_BOOK',assess(self.live,116)['reasons'])
    def test_future(self):self.assertIn('FUTURE_CLOCK_SKEW',assess(self.live,97)['reasons'])
    def test_nonfinite_boolean_missing_timestamp(self):
        for value in [float('nan'),float('inf'),True,None]:
            self.live['books']['UP']['timestamp']=value
            self.assertIn('INVALID_TIMESTAMP',assess(self.live,101)['reasons'])
    def test_crossed_book(self):
        self.live['books']['UP']['asks']=[[.3,5]]
        self.assertIn('INVALID_OR_CROSSED_BOOK',assess(self.live,101)['reasons'])
    def test_bad_mapping_and_identity(self):
        self.live['books']['UP']['token']='other';self.assertIn('TOKEN_MISMATCH',assess(self.live,101)['reasons'])
        self.live['market']['tokens']=['1','1'];self.assertIn('INVALID_BINARY_MAPPING',assess(self.live,101)['reasons'])
    def test_boundaries_and_no_mutation(self):
        before=copy.deepcopy(self.live);self.assertTrue(assess(self.live,115)['safe_for_snapshot_paper']);self.assertEqual(self.live,before)
        self.live['books']['UP']['timestamp']=97;self.assertTrue(assess(self.live,100)['safe_for_snapshot_paper'])
