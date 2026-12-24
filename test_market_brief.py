import unittest
import tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
import market_brief as brief

APP="""
import streamlit as st
import pandas as pd
import market_brief as mb
st.session_state["_etf_authenticated"]=True
def snap():
    return pd.DataFrame(dict(Code=list("abcdef"),Name=list("ABCDEF"),Amount=[3,1,5,4,9,10],Market=["KOSPI"]*3+["KOSDAQ"]*3,ChangesRatio=[1.,0.,-2.,1.,2.,3.])),"2026-12-24 11:19:42","test"
snap.clear=lambda:None
a,b=st.columns([1,2])
body=st.container()
with b:
    mb.render_brief(snap,dict.fromkeys("abcdef","테스트"),body)
"""

@patch("market_brief.context",new=lambda stamp:dict(events=[],macro=[],missing=[]))
class TestBrief(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db=patch.object(brief,"DB",Path(tmp.name)/"brief.sqlite")
        db.start()
        self.addCleanup(db.stop)

    @patch("market_brief.read_index",return_value=None)
    @patch("market_brief.requests.post")
    def test_staff(self,post,idx):
        anon=AppTest.from_string(APP.replace("=True","=False")).run()
        self.assertFalse(anon.button)
        a=AppTest.from_string(APP,default_timeout=10).run()
        self.assertEqual(a.button(key="map_brief").label,"Market Letter 생성")
        self.assertTrue(any("사용자 공통" in c.value for c in a.caption))
        a.button(key="map_brief").click().run()
        self.assertFalse(a.exception)
        self.assertEqual(len(a.get("download_button")),2)
        a.text_input(key="_brief_line0").set_value("내 제목").run()
        b=AppTest.from_string(APP,default_timeout=10).run()
        self.assertTrue(any("사용자 공통" in c.value for c in b.caption))
        self.assertEqual("Market Letter 열기",b.button(key="map_brief").label)
        b.button(key="map_brief").click().run()
        self.assertNotEqual(b.text_input(key="_brief_line0").value,"내 제목")
        self.assertEqual(a.session_state["_brief_id"],b.session_state["_brief_id"])
        self.assertEqual(idx.call_count,2)
        post.assert_not_called()

    def test_hour(self):
        calls=[]
        def build():
            calls.append(1)
            return len(calls)
        with patch("market_brief.time.time",return_value=10000):
            with ThreadPoolExecutor(4) as pool:
                out=list(pool.map(lambda _:brief.shared_brief(build),range(4)))
            self.assertEqual(len(set(out)),1)
        with patch("market_brief.time.time",return_value=13599):
            self.assertEqual(brief.shared_brief(build),out[0])
        with patch("market_brief.time.time",return_value=13600):
            with self.assertRaises(ValueError):
                brief.shared_brief(lambda:int("missing"))
            self.assertEqual(brief.shared_brief(build)[1],"2")
        self.assertEqual(len(calls),2)

    def test_commentary(self):
        d=dict(breadth=[1116,152,1279],themes=[["완성차",3.82],["전자부품",-.16]],stocks=[],
               indices=[["KOSPI","",.67,"11:19"],["KOSDAQ","",-.41,"11:19"]])
        title,flow,sector,watch=brief.draft(d)
        self.assertIn("코스닥 하락",title)
        self.assertIn("163개",flow)
        self.assertIn("1.08%포인트",sector)
        d["indices"]=[["KOSPI 표본","",.67,"중앙값"],["KOSDAQ 표본","",-.41,"중앙값"]]
        result=brief.draft(d)
        self.assertNotIn("지수","".join(result))
        self.assertIn("중앙값",result[1])
        for a in (-2,0,1):
            for b in (-2,0,1):
                d["indices"]=[["KOSPI","",a,"13:00"],["KOSDAQ","",b,"13:00"]]
                self.assertTrue(all(len(v)<=n for v,n in zip(brief.draft(d),brief.LIMITS)))

    @patch("market_brief.read_index",return_value=None)
    def test_full_map(self,*_):
        app=APP.split("a,b=st.columns")[0]+"""
import market_map as mm
from unittest.mock import patch
import time
def snapshot():
    d,t,s=snap()
    d["Marcap"]=d.Amount*100000000
    return d,t,s
snapshot.clear=lambda:None
with patch.object(mm,"snapshot",snapshot):
    mm.render_market_map()
"""
        a=AppTest.from_string(app,default_timeout=10).run()
        self.assertFalse(a.exception)
        a.button(key="map_brief").click().run()
        self.assertFalse(a.exception)
        self.assertEqual(len(a.get("download_button")),2)
        self.assertTrue(a.get("plotly_chart"))

class TestContext(unittest.TestCase):
    def test_calendar(self):
        from letter_context import schedule,published,events_from_ics,KST
        from datetime import datetime
        now=datetime(2026,12,24,14,30,tzinfo=KST)
        e=schedule(now,published())
        self.assertEqual(e[0][0],"12/25 03:00")
        self.assertIn("휴장",e[1][1])
        self.assertEqual(len(schedule(now.replace(day=25,hour=4),published())),1)
        for month,expected in [(1,"22:30"),(7,"21:30")]:
            raw=f"""BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
DTSTART;TZID=America/New_York:20270{month}12T083000
SUMMARY:Consumer Price Index
END:VEVENT
END:VCALENDAR"""
            ev=events_from_ics(raw.encode(),"BLS")
            self.assertEqual(ev[0][0].strftime("%H:%M"),expected)
            self.assertFalse(schedule(ev[0][0],ev))
        self.assertIn("FOMC",schedule(datetime(2027,1,27,14,tzinfo=KST),published())[0][1])
        self.assertIn("한국은행",schedule(datetime(2027,1,13,14,tzinfo=KST),published())[0][1])

    def test_rates(self):
        from letter_context import macro_value,KST
        from datetime import datetime,timedelta
        now=datetime(2026,12,24,14,30,tzinfo=KST)
        meta=dict(symbol="^TNX",regularMarketTime=now.timestamp(),regularMarketPrice=4.05,exchangeTimezoneName="America/New_York")
        data={"chart":{"result":[dict(meta=meta,timestamp=[now.timestamp()-86400,now.timestamp()],indicators={"quote":[dict(close=[4.,4.05])]})]}}
        self.assertEqual(macro_value("rate",data,now)["change"],5)
        self.assertIsNone(macro_value("rate",data,now+timedelta(days=3)))

    def test_full_page(self):
        from brief_page import render
        from letter_context import KST,context
        from datetime import datetime
        from unittest.mock import patch
        with patch("letter_context.retrieve",return_value=None):
            extra=context("2026-12-24 14:00")
        self.assertEqual(extra["missing"],["BLS","BEA"])
        self.assertEqual(len(extra["events"]),2)
        d=dict(**extra,stamp="2026-12-24 14:00",source="test",indices=[["KOSPI","",1,"14:00"],["KOSDAQ","",-1,"14:00"]],
               themes=[["반도체",.5]],breadth=[3,2,10],concentration="시총 상위 10종목 평균은 +1.00%, 나머지 종목은 -2.00%였습니다.")
        for change in [0,3,-3]:
            d["macro"]=[dict(key=k,name=k,level="1",change=change,delta="3",time="12/24 14:00") for k in ("us","rate","fx","oil")]
            lines=brief.draft(d)
            if change:
                self.assertIn("금리",lines[2])
            self.assertTrue(all(len(x)<=limit for x,limit in zip(lines,brief.LIMITS)))
            png,pdf=render(d,lines)
            self.assertTrue(pdf.startswith(b"%PDF"))
            self.assertTrue(png.startswith(b"\x89PNG"))

class SectorTests(unittest.TestCase):
    def test_selection(self):
        import pandas as pd
        df=pd.DataFrame(dict(Code=list("abcdefghi"),Name=list("ABCDEFGHI"),
              Amount=[100,10,20,100,20,10,20,10,10],
              ChangesRatio=[-1,3,2,1,-2,-5,0,1,-1]))
        mapping=dict(zip(df.Code,["상승A"]*3+["하락B"]*3+["보합C"]*3))
        moves=brief.sector_moves(df,mapping)
        self.assertEqual(moves,[["상승A",2.0,"C",2.0],["하락B",-2.0,"E",-2.0]])
        self.assertIn("E -2.00%",brief.sector_text(moves))
        for sign,absent in [(1,"약세"),(-1,"강세")]:
            df["ChangesRatio"]=sign
            self.assertNotIn(absent,brief.sector_text(brief.sector_moves(df,mapping)))
        self.assertFalse(brief.sector_moves(df,{}))
        self.assertFalse(brief.sector_moves(df.iloc[:2],mapping))
