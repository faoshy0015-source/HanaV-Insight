import unittest
from datetime import date
from treasury_math import calculate, NOTES

class TreasuryTests(unittest.TestCase):
    def test_dates_and_balances(self):
        for note,n in zip(NOTES,[1,2,3,3,4,5,6,7,8]):
            x=calculate(note,date(2026,12,24),100000,clean=98.5,fee=2)
            self.assertEqual(len(x['flows']),n)
            self.assertEqual(x['flows'][-1][0],note[2])
            self.assertAlmostEqual(x['paid']+x['cash'],100000)
            self.assertAlmostEqual(x['net'],x['gain']-2+sum(f[2] for f in x['flows'])*.846)
            self.assertAlmostEqual(x['paid'],sum((f[1]-f[3]+f[4])/(1+x['irr'])**((f[0]-date(2026,12,24)).days/365) for f in x['flows']))

    def test_coupon_boundary(self):
        x=calculate(NOTES[1],date(2027,3,31),100000,clean=100)
        self.assertEqual(len(x['flows']),1)
        self.assertEqual(x['accrued'],0)
        self.assertAlmostEqual(x['tax'],28.875)
        self.assertEqual(x['face'],100000)
        self.assertEqual(x['cash'],0)

    def test_reject(self):
        for day,amt in [(date(2027,3,31),100000),(date(2027,1,1),10)]:
            with self.assertRaises(ValueError):
                calculate(NOTES[0],day,amt)
