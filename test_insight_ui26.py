"""Offline smoke test. Isolates navigation and network sources."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from streamlit.testing.v1 import AppTest


class Home(unittest.TestCase):
    def test_all_sections(self):
        src = Path(__file__).with_name("insight_home.py").read_text()
        src = src.replace("col.page_link(path, label=name)", "col.write(name)")
        with TemporaryDirectory() as td:
            inject = """
from test_insight26 import sample
panel=sample()
st.session_state.mi26=(day,build(panel),[],4)
st.session_state.miTrend=panel.pivot(index='date',columns='code',values='close')
db=%r
archive(panel,build(panel),db)
macro=lambda: {k:(day,3,30) for k in 'abc'}
secret=lambda key:None
""" % (td + "/sample.db")
            src = src.replace("if b.button(", inject + "if b.button(")
            a = AppTest.from_string(src).run(timeout=20)
            self.assertFalse(a.exception)
            for m in a.radio[0].options:
                a.radio[0].set_value(m).run()
                if m == "보유·상담":
                    a.button[1].click().run()
                    self.assertTrue(a.text_area)
                self.assertFalse(a.exception, m)
