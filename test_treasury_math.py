import unittest
from datetime import date
from treasury_math import calculate, NOTES, simulate_sale

class TreasuryTests(unittest.TestCase):
    def test_dates_and_balances(self):
        for note,n in zip(NOTES,[1,2,3,3,4,6,7,8]):
            x=calculate(note,date(2026,12,24),100000,price=98.5,customer_yield=4)
            self.assertEqual(len(x['flows']),n)
            self.assertEqual(x['flows'][-1][0],note[2])
            self.assertAlmostEqual(x['paid']+x['cash'],100000)
            self.assertAlmostEqual(x['net'],x['gain']+sum(f[2] for f in x['flows'])*.846)
            self.assertAlmostEqual(x['paid'],sum((f[1]-f[3]+f[4])/(1+x['irr'])**((f[0]-date(2026,12,24)).days/365) for f in x['flows']))

    def test_coupon_boundary(self):
        x=calculate(NOTES[1],date(2027,3,31),100000,price=100,customer_yield=.375)
        self.assertEqual(len(x['flows']),1)
        self.assertEqual(x['accrued'],0)
        self.assertAlmostEqual(x['tax'],28.875)
        self.assertEqual(x['face'],100000)
        self.assertEqual(x['cash'],0)

    def test_reject(self):
        for day,amt in [(date(2027,3,31),100000),(date(2027,1,1),10)]:
            with self.assertRaises(ValueError):
                calculate(NOTES[0],day,amt,price=99,customer_yield=4)

    def test_final_quote(self):
        for price in (99.313, 99313):
            x=calculate(NOTES[0],date(2026,12,24),29793.90,price=price,customer_yield=3.777)
            self.assertAlmostEqual(x['paid'],29793.90)
            self.assertEqual(x['face'],30000)
            self.assertAlmostEqual(x['implied'],99.313,places=3)
            self.assertAlmostEqual(x['gross'],30000+93.75-29793.90)
            self.assertAlmostEqual(x['tax'],93.75*97/182*.154)
        with self.assertRaises(ValueError):
            calculate(NOTES[0],date(2026,12,24),29793.89,price=99313,customer_yield=3.777)

    def test_sale_tax_and_coupon_boundary(self):
        x=calculate(NOTES[1],date(2026,12,24),99000,price=99,customer_yield=4)
        before=simulate_sale(x,date(2027,1,3),dirty=99)
        self.assertAlmostEqual(before['sale_tax'],187.5*10/182*.154)
        self.assertAlmostEqual(before['net'],-before['sale_tax'])
        on=simulate_sale(x,date(2027,3,31),dirty=99000)
        self.assertEqual(on['count'],1)
        self.assertEqual(on['sale_tax'],0)
        self.assertAlmostEqual(on['net'],187.5-187.5*97/182*.154)
        after=simulate_sale(x,date(2027,4,10),dirty=99)
        self.assertAlmostEqual(after['sale_tax'],187.5*10/183*.154)
        self.assertAlmostEqual(after['net'],on['net']-after['sale_tax'])

    def test_sale_dates_and_yields(self):
        x=calculate(NOTES[-1],date(2026,12,24),100000,price=87.623,customer_yield=4.405)
        for d in (x['settlement'],NOTES[-1][2]):
            with self.assertRaises(ValueError):
                simulate_sale(x,d,yield_pct=4)
        low,high=[simulate_sale(x,date(2028,4,4),yield_pct=y) for y in (3,5)]
        self.assertGreater(low['net'], high['net'])
        self.assertEqual(low['count'],3)
        self.assertEqual(low['sale_tax'], high['sale_tax'])
        self.assertAlmostEqual(low['net'],simulate_sale(x,date(2028,4,4),dirty=low['price'])['net'])
