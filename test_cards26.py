import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest

def fixture():
    src=Path(__file__).with_name('insight_home.py').read_text()
    src=src.replace("col.page_link(path, label=name)", "col.write(name)")
    return src.replace("if b.button(", """
from test_insight26 import sample
panel=sample()
y=build(panel)
y['sector']=['벤처기업부','벤처기업부','우량기업부','기술성장기업부']
y['score']=[90,20,10,5]
st.session_state.mi26=(day,y,[],4)
if b.button(""")

class Cards(unittest.TestCase):
    def test_switch(self):
        a=AppTest.from_string(fixture()).run()
        for section in ('종합 시그널','업종 순환'):
            a.radio[0].set_value(section).run()
            for name,n in [('벤처기업부',2),('우량기업부',1)]:
                next(b for b in a.button if name in b.label).click().run()
                self.assertFalse(a.exception)
                self.assertEqual(len(a.selectbox[-1].options),n)
                self.assertIn(name,a.subheader[-1].value)
            if section=='종합 시그널':
                next(b for b in a.button if '선택 해제' in b.label).click().run()
                self.assertFalse(a.subheader)
