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
        self.assertIn("1.08%포인트",watch)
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
