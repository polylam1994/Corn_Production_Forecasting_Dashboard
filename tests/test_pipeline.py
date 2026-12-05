import datetime as dt
import unittest
from collections import Counter
from scripts.build_data import crossing,thermal,validate,normalized_doy

class PipelineTests(unittest.TestCase):
    def test_logit_crossing(self):
        d=dt.date(2016,4,10)
        self.assertEqual(crossing([(d,25),(d+dt.timedelta(days=8),75)],Counter()),d+dt.timedelta(days=4))
    def test_no_extrapolation(self):
        d=dt.date(2000,4,10)
        self.assertIsNone(crossing([(d,20),(d+dt.timedelta(days=7),30)],Counter()))
    def test_conflicting_duplicate(self):
        d=dt.date(2000,4,10); qc=Counter()
        self.assertIsNone(crossing([(d,20),(d,30)],qc));self.assertEqual(qc['conflicting_stage_series'],1)
    def test_duplicate_and_endpoint(self):
        d=dt.date(2000,4,10);qc=Counter()
        self.assertEqual(crossing([(d,0),(d,0),(d+dt.timedelta(days=10),100)],qc),d+dt.timedelta(days=5));self.assertEqual(qc['identical_duplicates'],1)
    def test_wide_bracket(self):
        d=dt.date(2000,4,10)
        self.assertIsNone(crossing([(d,10),(d+dt.timedelta(days=21),60)],Counter()))
    def test_thermal_known(self):
        vals=thermal(15,25,False)
        self.assertEqual(vals[:4],[10,12,10,12]);self.assertAlmostEqual(vals[4],(1.8*10.6+3.33*15-0.084*225)/2);self.assertAlmostEqual(vals[5],0.043177*400-0.000894*8000)
    def test_heat_penalty(self):
        v=thermal(20,35,True);self.assertEqual(v[0]-v[2],5);self.assertEqual(v[1]-v[3],5)
    def test_invalid_weather(self):
        with self.assertRaises(ValueError):thermal(25,15,True)
    def test_leap_calendar(self):
        self.assertEqual(normalized_doy(dt.date(2016,7,25)),206)
    def test_empty(self):
        with self.assertRaises(ValueError):validate([])
    def test_duplicate_schema(self):
        r={'district':'IA','year':2016,'stages':{},'duration':{},'heat':{}}
        with self.assertRaisesRegex(ValueError,'Duplicate'):validate([r,r])
if __name__=='__main__':unittest.main()
