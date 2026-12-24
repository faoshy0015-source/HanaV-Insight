import unittest
from unittest.mock import patch
from pathlib import Path
from streamlit.testing.v1 import AppTest
from gold_math import OZ,reference,premium,target,buy,sale
from gold_data import parse_krx,KST
import pandas as pd


class GoldTests(unittest.TestCase):
    def test_gold(self):
        self.assertAlmostEqual(reference(OZ*100,1400),140000)
        self.assertAlmostEqual(premium(147000,OZ*100,1400),5)
        p=buy(100000000,200000,0,0)
        self.assertEqual(p["grams"],500)
        self.assertAlmostEqual(sale(p,target(OZ*200*1.1,900,0))[2],-1)
        self.assertAlmostEqual(sale(p,230000)[1],15000000)
        self.assertAlmostEqual(sale(buy(210000,210000,0,0),200000)[2],-100/21)

    def test_fee_and_units(self):
        p=buy(200600,200000,.3,.3)
        self.assertEqual(p['grams'],1)
        self.assertAlmostEqual(sale(p,200000)[1],-1200)
        self.assertGreaterEqual(sale(p,p['breakeven'])[1],0)
        self.assertLess(sale(p,p['breakeven']-10)[1],0)
        self.assertEqual(buy(200599,200000,.3,.3)['grams'],0)

    def test_source(self):
        values=parse_krx('<table><th>날짜</th><th>종가</th><tr><td>2026-12-23</td><td>155,750원</td></tr></table>')
        self.assertEqual(values['2026-12-23'],155750)
        with self.assertRaises(ValueError):
            parse_krx('<table><td>2026-12-23</td><td>155,750원</td></table>')

    @patch('gold_data.snapshot',return_value={})
    def test_manual(self,mock):
        a=AppTest.from_file(str(Path(__file__).with_name("gold_insight.py"))).run(timeout=12)
        self.assertFalse(a.exception)
        self.assertEqual(len(a.tabs),4)
        a.toggle[0].set_value(True).run()
        for widget,value in zip(a.number_input,[200000.,OZ*200,1000.]):
            widget.set_value(value)
        a.run()
        self.assertFalse(a.exception)
        self.assertTrue(any("500g" in e.value for e in a.markdown))
        self.assertTrue(any("-1,000,000원" in e.value for e in a.markdown))
        a.radio[0].set_value("프리미엄").run()
        a.text_input[0].set_value("1000").run()
        self.assertFalse(a.exception)
        self.assertTrue(any("1g" in e.value for e in a.warning))

    def test_quote_screen(self):
        now=pd.Timestamp.now(tz=KST)
        sample={"gold":(4000.,now),"fx":(1300.,now),"krx":{now.date().isoformat():170000}}
        with patch('gold_data.snapshot',return_value=sample):
            a=AppTest.from_file(str(Path(__file__).with_name("gold_insight.py"))).run(timeout=12)
            a.button[0].click().run()
            self.assertFalse(a.exception)
            self.assertTrue(any("170,000원/g" in e.value and "4,000.00" in e.value for e in a.markdown))
