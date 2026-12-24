import json
import unittest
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
    @patch("market_brief.read_index",return_value=None)
    @patch("market_brief.requests.post")
    def test_gate(self,post,idx):
        secrets={"ADMIN_PASSWORD":"admin-test","APP_PASSWORD":"common-test"}
        with patch.object(brief,"setting",side_effect=lambda k:secrets.get(k,"")):
            a=AppTest.from_string(APP,default_timeout=10).run()
            self.assertFalse(a.exception)
            self.assertFalse(any(b.key=="map_generate_ai" for b in a.button))
            a.text_input[0].set_value("common-test")
            a.button[0].click().run()
            self.assertTrue(a.error)
            a.text_input[0].set_value("admin-test")
            a.button[0].click().run()
            self.assertTrue(a.button(key="map_generate_ai").disabled)
            a.button(key="map_preview").click().run()
            self.assertFalse(a.exception)
            self.assertEqual(a.session_state["_brief_result"][0]["breadth"],[4,1,1])
            self.assertEqual(len(a.get("download_button")),2)
            post.assert_not_called()
            secrets["OPENAI_API_KEY"]="placeholder-token"
            a.run()
            obj=dict(title="시황",market="시장 흐름",sector="종목",watch="관전 포인트")
            post.return_value.json.return_value=dict(status="completed",output=[
                dict(type="message",content=[dict(type="output_text",text=json.dumps(obj))])])
            a.button(key="map_generate_ai").click().run()
            self.assertTrue(a.session_state["_brief_result"][2])
            a.text_input(key="_brief_line0").set_value("제목 변경").run()
            self.assertFalse(a.exception)
            self.assertEqual(post.call_count,1)
            self.assertNotIn("admin-test",str(post.call_args.kwargs["json"]))
            a.session_state["_usage_admin_until"]=0
            a.run()
            self.assertFalse(a.get("download_button"))
            self.assertNotIn("_brief_result",a.session_state)
            post.side_effect=AssertionError
            with self.assertRaises(PermissionError):
                with patch.object(brief,"authorized",return_value=False):
                    brief.generate({})

    @patch("market_brief.read_index",return_value=None)
    @patch("market_brief.setting",side_effect=lambda k:{"ADMIN_PASSWORD":"test-admin","APP_PASSWORD":"test-common"}.get(k,""))
    def test_full_map(self,*_):
        app=APP.split("a,b=st.columns")[0]+"""
import market_map as mm
from unittest.mock import patch
import time
st.session_state["_usage_admin_until"]=time.monotonic()+600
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
        a.button(key="map_preview").click().run()
        self.assertFalse(a.exception)
        self.assertEqual(len(a.get("download_button")),2)
        self.assertTrue(a.get("plotly_chart"))
