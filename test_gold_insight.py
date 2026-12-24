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

class IntradayTests(unittest.TestCase):
    def test_tick(self):
        import gold_krx as feed
        now=pd.Timestamp("2026-12-24 13:00:00",tz=KST)
        rows=[dict(cntr_tm="20261223153000",cur_prc="155750"),
              dict(cntr_tm="20261224125959",cur_prc="-156100"),
              dict(cntr_tm="20261224130100",cur_prc="156200")]
        payload=dict(gds_tic_chart_qry=rows)
        price,stamp=feed.latest(payload,now)
        self.assertEqual(price,156100)
        self.assertTrue(feed.fresh(stamp,now,120))
        self.assertFalse(feed.fresh(stamp,now+pd.Timedelta(minutes=3),120))
        self.assertIsNone(feed.latest(dict(payload,stk_cd="M04020100"),now))

    @patch("gold_krx.in_session",return_value=True)
    @patch("gold_krx.credentials",return_value=("test","test"))
    def test_board(self,*_):
        now=pd.Timestamp.now(tz=KST)
        sample={"gold":(4000.,now),"fx":(1300.,now)}
        with patch("gold_data.snapshot",return_value=sample), patch("gold_krx.quote") as q:
            q.return_value=((169990.,now),"")
            a=AppTest.from_file(str(Path(__file__).with_name("gold_insight.py"))).run(timeout=12)
            a.button[0].click().run()
            self.assertFalse(a.exception)
            self.assertTrue(a.session_state["gold_board"][-1])
            self.assertTrue(any("169,990원/g" in e.value for e in a.markdown))
            q.return_value=((169990.,now-pd.Timedelta(minutes=5)),"")
            a.run()
            self.assertTrue(any("비교 대기" in e.value for e in a.markdown))
            a.toggle[1].set_value(True).run()
            a.number_input[0].set_value(166660.).run()
            self.assertFalse(a.exception)
            self.assertTrue(a.session_state["gold_board"][-1])
            self.assertEqual(a.session_state["gold_board"][0],166660)


class KISTests(unittest.TestCase):
    def test_reject(self):
        import gold_kis as kis
        for code in ["04020100","040200","005930"]:
            self.assertFalse(kis.identity({"stck_shrn_iscd":code}))
        self.assertFalse(kis.identity(dict(stck_shrn_iscd="04020000",hts_kor_isnm="미니금")))
        self.assertTrue(kis.identity(dict(hts_kor_isnm="금 99.99_1kg")))
        now=pd.Timestamp("2026-12-24 13:00:05",tz=KST)
        row=dict(stck_bsop_date="20261224",stck_cntg_hour="130000",cntg_vol="3",stck_prpr="165000")
        for change in [dict(stck_bsop_date="20261223"),dict(cntg_vol="0"),dict(stck_cntg_hour="130100")]:
            self.assertIsNone(kis.minute({"output2":[dict(row,**change)]},now))
        self.assertEqual(kis.minute({"output2":[row]},now)[0],165000)

    @patch("gold_kis.access_token",return_value="test")
    @patch("gold_kis.get_json")
    def test_lookup(self,get,auth):
        import gold_kis as kis
        kis.quote.clear()
        get.side_effect=[{"output":{}},{"output":{"stck_shrn_iscd":"04020100","stck_prpr":"165000"}}]
        tick,error=kis.quote("abc","test")
        self.assertIsNone(tick)
        self.assertIn("종목 확인 실패",error)
        self.assertEqual([c.args[-1]["FID_INPUT_ISCD"] for c in get.call_args_list],list(kis.CODES))
        kis.quote.clear()

    @patch("gold_krx.in_session",return_value=True)
    @patch("gold_kis.credentials",return_value=("test","test"))
    @patch("gold_kis.access_token",return_value="test")
    @patch("gold_kis.get_json")
    @patch("gold_kis.datetime")
    def test_kis_screen(self,clock,get,*_):
        from datetime import datetime
        import gold_kis as kis
        now=pd.Timestamp.now(tz=KST)
        clock.now.return_value=now.replace(hour=13,minute=0,second=0)
        clock.strptime.side_effect=datetime.strptime
        row=dict(stck_bsop_date=now.strftime("%Y%m%d"),stck_cntg_hour="125900",cntg_vol="3",stck_prpr="165000")
        get.side_effect=[{"output":dict(stck_shrn_iscd="04020000",stck_prpr="165010")},{"output2":[row]}]
        kis.quote.clear()
        with patch("gold_data.snapshot",return_value={}):
            a=AppTest.from_file(str(Path(__file__).with_name("gold_insight.py"))).run(timeout=12)
            self.assertFalse(a.exception)
            self.assertTrue(any("165,000원/g" in e.value and "한투" in e.value and "1분봉" in e.value for e in a.markdown))
        self.assertEqual(get.call_args.args[4],"FHKST03010200")
        kis.quote.clear()
