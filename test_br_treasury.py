import unittest
from datetime import date
from br_treasury_math import YEARS, COUPON, purchase, outcome, quote

class BrazilTests(unittest.TestCase):
    def test_quotes(self):
        for y,r,p in zip(YEARS,[13.064,12.855,13.314,13.340,13.328],[1046.8,1002.4,921.9,896.3,877.3]):
            start=date(2026,12,28)
            x=purchase(y,start,p*10,p,r)
            self.assertAlmostEqual(x['implied'],p,delta=.07)
            self.assertEqual(x['units'],10)
            self.assertEqual(x['flows'][0][1],date(2027,1,4))
            h=outcome(x,249,249,249)
            self.assertEqual(h['count'],2*(y-2027)+1)
            self.assertAlmostEqual(h['net'],10000+COUPON*10*h['count']-p*10)
            self.assertAlmostEqual(h['ret'],h['ret_krw'])
            self.assertAlmostEqual(outcome(x,249,249,h['breakeven'])['net_krw'],0)
            with self.assertRaises(ValueError):
                purchase(y,start,p*10-.01,p,r)

    def test_sale(self):
        x=purchase(2029,date(2026,12,28),20000,1002.4,12.855)
        for day,count in [(date(2026,12,29),0),(date(2027,1,4),1),(date(2027,7,1),2)]:
            s=outcome(x,245,242,230,sale=day,rate=12)
            self.assertEqual(s['count'],count)
            self.assertEqual(s,outcome(x,245,242,230,sale=day,price=s['price']))
            self.assertLess(quote(2029,day,13),s['price'])
        for day in [date(2026,12,28),date(2027,1,1),date(2029,1,1)]:
            with self.assertRaises(ValueError):
                outcome(x,245,242,230,sale=day,rate=12)
