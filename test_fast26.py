import unittest
from unittest.mock import patch
import pandas as pd
from insight_fast import history, snapshot
from full_flow_scan import fetch_market_panels
from insight_engine import build


class Feed:
    def __init__(self):
        self.calls = []

    def get_index_ohlcv_by_date(self, start, end, index):
        return pd.DataFrame({'종가': 1}, index=pd.bdate_range(end=end,periods=21))

    def get_market_ohlcv_by_ticker(self, stamp, market):
        self.calls.append('price')
        return pd.DataFrame({'종가':[100+int(stamp[-2:])], '거래량':[100]},
                            index=['000001' if market=='KOSPI' else '000002'])

    def get_market_net_purchases_of_equities(self, a,b,market,who):
        self.calls.append(who)
        return pd.DataFrame({'순매수거래량':[10], '순매수거래대금':[1000]},
                            index=['000001' if market=='KOSPI' else '000002'])


class Fast(unittest.TestCase):
    @patch('insight_fast.paced',lambda fn:fn())
    def test_history(self):
        old, new = Feed(), Feed()
        d = pd.Timestamp('2026-12-15')
        ref = fetch_market_panels(d,lookback=20,stock_module=old)[0]
        self.assertEqual(len(old.calls),168)
        steps=[]
        p = history(new,d,lambda n,*args:steps.append(n))
        self.assertEqual(steps,list(range(1,43)))
        self.assertEqual(len(new.calls),126)
        pd.testing.assert_series_equal(build(p).score,build(ref).score)
        history(new,d)
        self.assertEqual(len(new.calls),126)
        history(new,d+pd.Timedelta(days=1))
        self.assertEqual(len(new.calls),132)
