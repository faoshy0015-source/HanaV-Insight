"""Market Insight · US Treasury cash flows."""
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from treasury_math import NOTES, calculate


def usd(n):
    return f"${n:,.2f}"


def pct(n):
    return f"{n:.2%}" if n is not None else "범위 초과"


st.markdown("""<div style="background:linear-gradient(110deg,#0b2944,#006c66);color:white;
padding:22px 25px;border-radius:16px;margin-bottom:16px">
<small style="color:#93eadb;letter-spacing:2px">MARKET INSIGHT　 /　 U.S. TREASURY</small>
<div style="font-size:28px;font-weight:750;margin:5px 0">미국 국채</div>
매수 예산으로 이자 지급일과 세후 만기 수익을 계산합니다.</div>""", unsafe_allow_html=True)
today = datetime.now(ZoneInfo("Asia/Seoul")).date()
a,b = st.columns([2,1])
settle = b.date_input("매수 결제일", today, min_value=min(today,date(2026,1,1)),
                      max_value=max(today,date(2031,1,1)))
available = [n for n in NOTES if n[2] > settle]
if not available:
    st.info("선택한 결제일 이후에 만기가 남아 있는 종목이 없습니다.")
    st.stop()


def label(note):
    code,rate,maturity = note
    return f"T {rate:g} {maturity:%m/%d/%y}  ·  {maturity:%Y.%m.%d} 만기" + (
        "  (5월물 후보)" if maturity.month == 5 else "")


choices = {label(n): n for n in available}
note = choices[a.selectbox("미국 국채 종목", list(choices))]
code,rate,maturity = note
st.caption(f"CUSIP  {code}　 ·　 연 {rate:g}%　 ·　 만기까지 {(maturity-settle).days:,}일　 ·　 반기 지급")
if maturity.month == 5:
    st.warning("목록의 T 0.625 05/15/29는 미확인 종목입니다. 2029년 5월물은 2.375%, 2030년 5월물은 0.625%입니다. 주문 화면에서 CUSIP을 대조하세요.")
a,b,c = st.columns([1,2,1.5])
currency = a.selectbox("예산 통화", ["USD","KRW"])
won = currency == "KRW"
amount = b.number_input("매수 예산 ("+currency+")", min_value=1,
                        value=100000000 if won else 100000, step=1000000 if won else 1000,
                        key="ust_budget_"+currency)
fx = c.number_input("매수 환율 (원/달러)", min_value=1.,value=1400.,step=1.)
budget = amount/fx if won else amount
st.caption(f"예산  {usd(budget)}  ·  {budget*fx:,.0f}원　 |　 환율은 직접 입력하며 초기값은 예시입니다.")
mode = st.radio("가격 기준", ["예시 수익률로 계산","실제 매수단가 입력"],horizontal=True)
manual = mode.startswith("실제")
clean, assumed = None, 4.
if manual:
    clean = st.number_input("경과이자 제외 단가 (액면 100달러 기준)",min_value=0.01,
                            max_value=300.,value=None,format="%.5f",step=.01,
                            placeholder="예: 97.125",key=f"ust_price_{code}_{settle}")
    if clean is None:
        st.info("해당 종목의 매수단가를 입력하세요. 경과이자를 포함한 단가를 넣으면 이자가 중복됩니다.")
        st.stop()
else:
    assumed = st.number_input("가정한 연 만기수익률 (%)",min_value=-2.,max_value=30.,value=4.,step=.1,format="%.3f")
    st.warning(f"예시 계산  ·  연 {assumed:g}%를 가정한 이론 가격입니다. 실시간 호가나 확정 수익률이 아닙니다.")
with st.expander("매수 단위 · 수수료 · 세율 · 수령 환율"):
    a,b = st.columns(2)
    lot = a.number_input("액면 매수 단위 ($)",1,100000000,1000,100)
    fee = b.number_input("별도 매수비용 합계 ($)",0.,value=0.,step=1.)
    tax = a.number_input("이자 원천징수율 (%)",0.,100.,15.4,.1)
    fx_out = b.number_input("이자·원금 수령 가정 환율 (원/달러)",1.,value=fx,step=1.)
    st.caption("매수 단위는 예시입니다. 증권사별 최소 금액과 거래 단위를 확인하세요. 단가에 포함된 비용은 제외하세요.")
try:
    res = calculate(note, settle, budget, lot, clean, assumed, fee, tax/100)
except ValueError as exc:
    st.info(str(exc))
    st.stop()
flows,paid,net = res["flows"],res["paid"],res["net"]
st.markdown(f"### {'입력 단가' if manual else '가정 단가'} 기준 예상 결과")
st.caption(f"액면 $100당 단가 {res['clean']:.5f}  ·  다음 이자일 {flows[0][0]:%Y.%m.%d}  ·  만기 {maturity:%Y.%m.%d}")
for group in [
    [("매수 액면",usd(res["face"])),("실제 소요 예상액",usd(paid)),("남은 예산",usd(res["cash"]))],
    [("세후 순이익",usd(net)),("세후 누적 수익률",pct(net/paid)),("세후 연환산 (XIRR)",pct(res["irr"]))],
    [("세전 이자 합계",usd(sum(x[1] for x in flows))),("예상 이자소득세",f"{res['tax']*fx_out:,.0f}원"),("만기 원리금 (세후)",usd(sum([flows[-1][1],-flows[-1][3],flows[-1][4]])))] ]:
    for col,(name,val) in zip(st.columns(3),group):
        col.metric(name,val,border=True)
st.caption(f"매수 경과이자 {usd(res['accrued'])} 포함  ·  액면 상환차익 {usd(res['gain'])}  ·  세전 순이익 {usd(res['gross'])} ({res['gross']/paid:.2%})  ·  세금 {usd(res['tax'])} 상당")
st.subheader("이자와 원금 지급 일정")
st.caption("약정일 기준입니다. 휴일·결제 일정에 따라 입금일이 달라질 수 있습니다. 첫 이자는 매수 후 보유기간분에만 세율을 적용합니다.")
df = pd.DataFrame([{"지급일":day.isoformat(),"구분":"만기" if principal else "이자",
                    "세전 이자($)":coupon,"과세 이자($)":base,"예상 세금(원)":round(t*fx_out),
                    "세후 이자($)":coupon-t,"상환 원금($)":principal,"세후 수령액($)":principal+coupon-t}
                   for day,coupon,base,t,principal in flows])
st.dataframe(df.style.format({k:"{:,.2f}" if "$" in k else "{:,.0f}" for k in df.columns[2:]}),
             hide_index=True,use_container_width=True)
export = df.copy()
export.insert(0,"CUSIP",code)
for k,v in {"결제일":settle,"액면($)":res["face"],"단가":res["clean"],"가격 기준":mode,
            "매수비용 포함 지출($)":paid,"수령환율":fx_out,"세율(%)":tax,"세후 누적수익률(%)":net/paid*100}.items():
    export[k]=v
st.download_button("지급 일정 CSV 저장",export.round(6).to_csv(index=False).encode("utf-8-sig"),
                   f"UST_{code}_{settle}.csv","text/csv")
st.subheader("환율에 따른 원화 수익")
st.caption("각 환율로 모든 이자와 원금을 환전한다고 가정합니다. 매수 후 남은 예산은 제외합니다.")
scenarios=[]
for f in [fx_out*.95,fx_out,fx_out*1.05]:
    gain=(paid+net)*f-paid*fx
    scenarios.append({"수령 환율":f"{f:,.2f}원","세후 원화 손익":f"{gain:+,.0f}원","원화 누적 수익률":f"{gain/(paid*fx):+.2%}"})
st.dataframe(pd.DataFrame(scenarios),hide_index=True,use_container_width=True)
st.caption(f"원화 손익분기 환율  {paid*fx/(paid+net):,.2f}원/달러")
with st.expander("계산 근거와 주의사항"):
    st.write("결제일 당일 쿠폰은 제외하며 반기 실제 일수로 경과이자를 계산합니다. 예시 가격은 반기 복리, 잔여 1회는 단리로 할인합니다. 연환산 수익률은 약정 현금흐름의 365일 기준 복리 내부수익률입니다. ±100% 범위를 벗어나면 표시하지 않습니다.")
    st.write("한국 거주 개인의 일반계좌 직접투자, 유통시장 매매차익과 환차익 비과세를 가정합니다. 발행할인액 과세, 종합과세, 환전 비용, 세금 절사 등은 미반영입니다. 원화 세금을 달러 상당액으로 환산해 수익에서 차감했습니다. 실제 세액과 출금 통화는 거래내역을 확인하세요.")
    st.write("중도매도 시 금리와 환율 변동으로 원금 손실이 가능합니다. 매수 가능 여부와 결제일은 주문 화면에서 확인하세요.")
    st.markdown("[미 재무부 국채 안내](https://www.treasurydirect.gov/marketable-securities/treasury-notes/) · [5월물 종목표](https://www.treasurydirect.gov/instit/annceresult/press/preanre/2026/BBPA_20260304184000.pdf)")
