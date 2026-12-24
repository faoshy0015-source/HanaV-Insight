"""Market Insight · Brazil NTN-F cash flows."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from br_treasury_math import YEARS, DAY, COUPON, following, business, purchase, outcome


def brl(n):
    return f"R${n:,.2f}"


def pct(n):
    return f"{n:.2%}" if n is not None else "범위 초과"


def section(title):
    st.markdown(f'<div class="ust-heading">{title}</div>', unsafe_allow_html=True)


def result_row(entries, key_name):
    with st.container(key="brt_"+key_name):
        for col, (name, val, krw) in zip(st.columns(len(entries)), entries):
            sub = None if krw is None else f"약 {round(krw):,}원"
            col.metric(name, val, delta=sub, delta_color="off", border=True)


st.markdown("""
<style>
.ust-budget{background:#073e45;border-left:6px solid #23c9aa;border-radius:12px;
 padding:16px 20px;display:flex;align-items:center;gap:12px 24px;flex-wrap:wrap;
 font-variant-numeric:tabular-nums;line-height:1.35}
.ust-budget .ust-label{color:#c4f9ea;font-size:1rem;font-weight:700}
.ust-budget .ust-amounts{display:flex;flex-wrap:wrap;align-items:baseline;
 gap:4px 24px;min-width:0;flex:1 1 420px}
.ust-budget .ust-amounts span{font-weight:800;font-size:clamp(1.25rem,2.1vw,1.72rem);
 overflow-wrap:anywhere;color:#ffffff}
.ust-budget .ust-amounts span:last-child{color:#ffe08a}
.ust-fx-note{margin-top:6px;font-size:0.88rem;color:inherit;line-height:1.5}
@media(max-width:600px){
 .ust-budget{padding:12px 16px;gap:5px}
 .ust-budget .ust-amounts{flex-direction:column;align-items:flex-start}
 .ust-budget .ust-amounts span{max-width:100%;font-size:1.35rem}
}

[class*="st-key-brt_"] [data-testid="stMetricDelta"] svg{display:none!important}
[class*="st-key-brt_"] [data-testid="stMetricDelta"],
[class*="st-key-brt_"] [data-testid="stMetricDelta"] div{
 color:#344f64!important;font-size:0.91rem!important;font-weight:600!important;
 background:transparent!important;padding-left:0!important;white-space:normal!important;
 line-height:1.45!important;overflow-wrap:anywhere;max-width:100%}

.ust-heading{font-size:1.33rem;font-weight:800;color:#fff;background:#113953;
border-left:7px solid #2cd2b4;padding:11px 16px;border-radius:8px;margin-top:12px}
.stMain:has(.ust-heading) [data-testid="stWidgetLabel"] p,
.stMain:has(.ust-heading) [data-testid="stCaptionContainer"] p{
 font-size:1rem!important;line-height:1.6!important;font-weight:600!important;color:inherit!important}
.stMain:has(.ust-heading) [data-testid="stCaptionContainer"]{
 background:#e8f3f5;color:#184357!important;border-radius:7px;padding:8px 12px}
.stMain:has(.ust-heading) input{font-size:1.08rem!important;font-weight:700!important}
[class*="st-key-brt_"] [data-testid="stMetric"]{background:#f0f6fb;border:1px solid #c5d9e7;
border-top:4px solid #397499;padding:13px 16px;border-radius:12px}
[class*="st-key-brt_"] [data-testid="stMetricLabel"] p{font-size:1rem!important;font-weight:700!important;color:#254458!important}
[class*="st-key-brt_"] [data-testid="stMetricValue"],
[class*="st-key-brt_"] [data-testid="stMetricValue"] div{
font-size:clamp(1.1rem,2vw,1.65rem)!important;line-height:1.35!important;font-weight:800!important;
color:var(--ust-value,#123855)!important;white-space:normal!important;overflow-wrap:anywhere}
[class*="st-key-brt_profit"]{--ust-value:#ae281d}
[class*="st-key-brt_loss"]{--ust-value:#1658ac}
[class*="st-key-brt_profit"] [data-testid="stMetric"]{background:#fff2ed;border-top-color:#cb4631}
[class*="st-key-brt_loss"] [data-testid="stMetric"]{background:#eaf3ff;border-top-color:#2866ba}
.st-key-brt_income [data-testid="stMetric"]{background:#e6f7f1;border-top-color:#008574;--ust-value:#006352}
.st-key-brt_income [data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"]{
background:#fff6df;border-top-color:#bd7c00;--ust-value:#875000}
</style>""", unsafe_allow_html=True)

st.markdown("""<div style="background:linear-gradient(110deg,#0b2944,#006c66);color:white;
padding:22px 25px;border-radius:16px;margin-bottom:16px">
<small style="color:#93eadb;letter-spacing:2px">MARKET INSIGHT　 /　 BRAZIL  /  NTN-F</small>
<div style="font-size:28px;font-weight:750;margin:5px 0">브라질 국채</div>
헤알화 고정금리채  ·  본사 위험등급 1등급  ·  환율 및 금리 변동에 따른 원금 손실 가능</div>""", unsafe_allow_html=True)
section("매수 조건")
today = datetime.now(ZoneInfo("Asia/Seoul")).date()
a,b=st.columns([2,1])
settle=b.date_input("매수 결제일",following(today+DAY),min_value=date(2026,1,1),
                    max_value=max(today+timedelta(days=15),date(2037,1,1)))
years=[y for y in YEARS if date(y,1,1)>settle]
if not years:
    st.info("선택한 결제일 이후 만기가 남은 종목이 없습니다.")
    st.stop()
choices={f"BNTNF 10 01/01/{y%100:02d}  ·  {y}.01.01 만기":y for y in years}
year=choices[a.selectbox("브라질 국채 종목",list(choices))]
maturity=date(year,1,1)
key=f"brt_{year}_{settle}"
st.caption("연 10% · 1월과 7월에 약 4.8809%씩 지급 · 최소 액면 10,000헤알 · 결제일은 다음 현지 영업일 예시입니다.")
a,b=st.columns(2)
rate=a.number_input("손님금리 (보수후, 연 %)",-10.,60.,None,format="%.4f",placeholder="예: 12.855",key=key+"_rate")
price=b.number_input("손님가격 (보수후, 액면 1,000헤알당)",min_value=0.,value=None,format="%.4f",placeholder="예: 1002.4",key=key+"_pu")
a,b,c=st.columns([1,2,1.5])
currency=a.selectbox("예산 통화",["KRW","BRL"],key="br_currency")
won=currency=="KRW"
amount=b.number_input("매수 예산 ("+currency+")",1,value=100000000 if won else 100000,
                      step=1000000 if won else 1000,key="br_amt_"+currency)
fx=c.number_input("매수 환율 (원/헤알)",1.,value=249.,step=1.,key="br_fx")
budget=amount/fx if won else amount
st.markdown(f"""<div class="ust-budget"><div class="ust-label">매수 예산</div>
<div class="ust-amounts"><span>{brl(budget)}</span><span>{budget*fx:,.0f}원</span></div></div>
<div class="ust-fx-note">1헤알 = {fx:,.2f}원 · 초기 환율은 예시입니다. 최종 매수·환전 조건을 입력하세요.</div>""",unsafe_allow_html=True)
with st.expander("거래 단위 · 이자 및 원금 수령 환율"):
    a,b,c=st.columns(3)
    step=a.number_input("액면 거래 단위 (BRL)",1000,1000000,1000,1000)
    cfx=b.number_input("이자 환율 (원/헤알)",1.,value=fx,step=1.)
    efx=c.number_input("만기 환율 (원/헤알)",1.,value=fx,step=1.)
    st.caption("거래 단위는 예시입니다. 달러 수령 시 헤알당 실질 원화 환산율을 입력하세요.")
if price is None or rate is None:
    st.info("본사표의 최종 손님금리와 손님가격을 입력하세요. 경과이자와 보수는 추가 차감하지 않습니다.")
    st.stop()
try:
    pos=purchase(year,settle,budget,price,rate,step)
except ValueError as exc:
    st.warning(str(exc))
    st.stop()
if abs(pos["implied"]-price)>.25:
    st.warning(f"입력금리 기준 이론가격 {pos['implied']:,.2f}헤알과 차이가 있습니다. 종목과 결제일을 확인하세요. 아래는 입력가격 기준입니다.")
held=outcome(pos,fx,cfx,efx)
paid=pos["paid"]
face=pos["units"]*1000
coupon=COUPON*pos["units"]
section("만기 보유 예상 결과")
st.caption(f"손님금리 연 {rate:g}% · 다음 이자 지급 예상일 {pos['flows'][0][1]:%Y.%m.%d} · 만기 {year}.01.01 · 이자 {held['count']}회")
result_row([("매수 액면",brl(face),face*fx),("결제 예상액",brl(paid),paid*fx),
            ("남은 예산",brl(max(0,budget-paid)),max(0,budget-paid)*fx)],"buy")
result_row([("세후 순손익",brl(held["net"]),held["net_krw"]),("헤알 누적 수익률",pct(held["ret"]),None),
            ("헤알 연환산 (XIRR)",pct(held["irr"]),None)],"profit" if held["net"]>=0 else "loss")
result_row([("세전 이자 합계",brl(held["interest"]),held["interest"]*cfx),
            ("예상 이자소득세","0원",None),("만기일 원리금",brl(face+coupon),face*efx+coupon*cfx)],"income")
st.caption(f"한국 거주 개인의 비과세 요건 충족 가정 · 액면 상환차익 {brl(face-paid)} · 원화 누적 수익률 {held['ret_krw']:+.2%}")
if held["net_krw"]<0:
    st.warning("입력한 환율에서는 이자를 포함해도 원화 기준 손실이 예상됩니다.")
section("이자와 원금 지급 일정")
st.caption("계약상 지급일과 브라질 영업일 기준 예상일입니다. 국내 입금일은 달라질 수 있습니다.")
df=pd.DataFrame([{"약정일":str(d),"현지 예상일":str(pay),"이자(BRL)":round(i,2),
                  "원금(BRL)":principal,"세후 합계(BRL)":round(i+principal,2),
                  "원화 환산(원)":round(i*cfx+principal*efx)} for d,pay,i,principal in pos["flows"]])
st.dataframe(df.style.format({c:"{:,.2f}" if c.endswith("(BRL)") else "{:,.0f}" for c in df.columns[2:]}),
             hide_index=True,use_container_width=True)
export=df.copy()
for k,v in {"만기":str(maturity),"매수결제일":str(settle),"손님금리(%)":rate,"최종가격":price,"매수환율":fx,"이자환율":cfx,"만기환율":efx,"이자세율(%)":0}.items():
    export[k]=v
st.download_button("지급 일정 CSV 저장",export.to_csv(index=False).encode("utf-8-sig"),f"BNTNF_{year}_{settle}.csv","text/csv")
section("헤알 환율에 따른 만기 손익")
st.caption(f"이자는 1헤알당 {cfx:,.2f}원으로 고정하고 만기 원금 환율만 바꿉니다. 원금 손익분기 환율 {held['breakeven']:,.2f}원/헤알")
scenarios=[]
for move in (-.2,-.1,0,.1,.2):
    f=efx*(1+move)
    h=outcome(pos,fx,cfx,f)
    scenarios.append({"만기 환율 변화":f"{move:+.0%}" if move else "입력 기준","원/헤알":f"{f:,.2f}","원화 손익":f"{h['net_krw']:+,.0f}원","원화 수익률":pct(h["ret_krw"])})
st.dataframe(pd.DataFrame(scenarios),hide_index=True,use_container_width=True)
with st.expander("계산 기준과 유의사항"):
    st.write("NTN-F의 반기 이자는 액면 × (√1.10 − 1)입니다. 한국 거주 개인의 현지통화 표시 브라질 국채 직접투자를 가정하며 세법과 조세조약이 바뀌면 결과가 달라질 수 있습니다.")
    st.write("금리 기준 이론가는 브라질 공휴일과 주말을 제외한 연 252영업일 할인 방식입니다. 임시 휴장과 실제 매매 스프레드는 제외합니다. 연환산 수익률은 예상 지급일 기준 365일 복리 내부수익률입니다. ±100% 밖은 범위 초과로 표시합니다.")
    st.write("원화 수익률은 남은 예산을 제외하고 실제 결제금액을 기준으로 계산합니다. 개별 환전 비용, 재투자, 송금 지연은 반영하지 않습니다.")
    st.markdown("[브라질 국채 가격 산식](https://www.tesourodireto.com.br/lumis/portal/file/fileDownload.jsp?fileId=8A82E8106BE82CAF016BF5789443207B) · [하나증권 자료](https://www.hanaw.com/download/research/FileServer/WEB/economy/bond/2025/08/08/Brazil_F.pdf)")

section("중도매도 시뮬레이션")
first=following(settle+DAY)
if first>=maturity:
    st.info("만기 전 매도 가능한 영업일이 없습니다.")
    st.stop()
suggested=following(settle+90*DAY)
a,b=st.columns(2)
sale=a.date_input("매도 결제일",suggested if suggested<maturity else first,
                  min_value=first,max_value=maturity-DAY,key=key+"_exit")
exit_fx=b.number_input("매도 환율 (원/헤알)",1.,value=efx,step=1.)
st.caption("전체 매도 가정 · 매도일까지 지급된 이자는 이미 받은 것으로 봅니다. 당일 이자 귀속은 실제 결제 내역을 확인하세요.")
mode=st.radio("매도 조건",["예상 매도금리","매도가격 직접 입력"],horizontal=True)
if mode=="예상 매도금리":
    y=st.number_input("예상 매도금리 (연 %)",-9.,59.,min(59.,max(-9.,rate)),.1,format="%.4f",key=f"{key}_{rate}_exit")
    args={"rate":y}
    st.caption(f"매수금리 대비 {y-rate:+.3f}%p · 금리로 계산한 이론가격이며 실제 매도 호가와 다를 수 있습니다.")
else:
    pu=st.number_input("최종 매도가격 (액면 1,000헤알당)",min_value=0.,value=None,format="%.4f",key=f"{key}_{sale}_pu")
    if pu is None:
        st.info("경과이자와 비용을 반영한 최종 매도가격을 입력하세요.")
        st.stop()
    args={"price":pu}
try:
    sold=outcome(pos,fx,cfx,exit_fx,sale=sale,**args)
except ValueError as exc:
    st.warning(str(exc))
    st.stop()
st.markdown(f"**보유 {(sale-settle).days:,}일 · 예상 매도가격 {sold['price']:,.3f}헤알 · 이자 수령 {sold['count']}회**")
result_row([("매도대금",brl(sold["redemption"]),sold["redemption"]*exit_fx),
            ("받은 이자",brl(sold["interest"]),sold["interest"]*cfx),
            ("세후 총 회수액",brl(paid+sold["net"]),paid*fx+sold["net_krw"])],"exit")
result_row([("세후 헤알 손익",brl(sold["net"]),None),("세후 원화 손익",f"{sold['net_krw']:+,.0f}원",None),
            ("원화 수익률",pct(sold["ret_krw"]),None)],"profit_exit" if sold["net_krw"]>=0 else "loss_exit")
st.subheader("중도매도와 만기 보유 비교")
st.dataframe(pd.DataFrame([{"구분":name,"회수 예상일":str(v["end"]),"헤알 수익률":pct(v["ret"]),
             "헤알 연환산":pct(v["irr"]),"원화 손익":f"{v['net_krw']:+,.0f}원","원화 수익률":pct(v["ret_krw"])}
             for name,v in [("중도매도",sold),("만기 보유",held)]]),hide_index=True,use_container_width=True)
if "rate" in args:
    st.subheader("매도금리 변화에 따른 손익")
    shocks=[]
    for delta in [-1,-.5,0,.5,1]:
        v=outcome(pos,fx,cfx,exit_fx,sale=sale,rate=y+delta)
        shocks.append({"변화":f"{delta:+.1f}%p" if delta else "입력 기준","매도금리":f"{y+delta:.3f}%",
                       "가격(BRL)":f"{v['price']:,.3f}","원화 손익":f"{v['net_krw']:+,.0f}원","원화 수익률":pct(v["ret_krw"])})
    st.dataframe(pd.DataFrame(shocks),hide_index=True,use_container_width=True)
