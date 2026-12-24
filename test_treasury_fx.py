import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest


class FXTests(unittest.TestCase):
    def test_pairs_and_dates(self):
        from treasury_fx import KST, PAIRS, parse_quote
        now = datetime.now(KST)
        for c, (symbol, _) in PAIRS.items():
            meta = dict(symbol=symbol, currency="KRW", regularMarketTime=now.timestamp(),
                        regularMarketPrice=300.12)
            self.assertEqual(parse_quote(meta,c,now)[0],300.12)
            for bad in [dict(currency="USD"),dict(symbol="BRL=X"),dict(regularMarketPrice=float("nan")),
                        dict(regularMarketTime=(now-timedelta(days=6)).timestamp())]:
                with self.assertRaises(ValueError):
                    parse_quote({**meta,**bad},c,now)

    @patch("treasury_fx.request_quote")
    def test_both_screens(self, latest):
        from treasury_fx import KST
        from concurrent.futures import Future
        def completed(v):
            task=Future()
            task.set_result(v)
            return task
        for c,path,unit,v in [("BRL","br_treasury.py","헤알",255.12),("USD","us_treasury.py","달러",1411.23)]:
            latest.return_value = completed((v, datetime.now(KST), "Yahoo Finance"))
            app = AppTest.from_file(str(Path(__file__).with_name(path))).run(timeout=12)
            self.assertFalse(app.exception)
            latest.assert_called_with(c)
            self.assertTrue(any(f"1{unit} = {v:,.2f}원" in e.value for e in app.markdown))
            def fx():
                return next(w for w in app.number_input if w.label.startswith("매수 환율"))
            fx().set_value(333.33)
            latest.return_value = completed((v+1, datetime.now(KST)-timedelta(hours=1), "Yahoo Finance"))
            app.run()
            self.assertTrue(any("지연·마감 가능" in e.value for e in app.markdown))
            self.assertEqual(fx().value,333.33)
            latest.return_value = completed(None)
            app.run()
            self.assertTrue(any("조회 불가" in e.value for e in app.markdown))
            self.assertEqual(fx().value,333.33)
            self.assertFalse(app.exception)
