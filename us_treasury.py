"""Market Insight · US Treasury cash flows."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from treasury_math import NOTES, calculate, simulate_sale


def usd(n):
    return f"${n:,.2f}"


def pct(n):
    return f"{n:.2%}" if n is not None else "범위 초과"


def section(title):
    st.markdown(f'<div class="ust-heading">{title}</div>', unsafe_allow_html=True)


def result_row(entries, key_name):
    with st.container(key="ust_"+key_name):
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

[class*="st-key-ust_"] [data-testid="stMetricDelta"] svg{display:none!important}
[class*="st-key-ust_"] [data-testid="stMetricDelta"],
[class*="st-key-ust_"] [data-testid="stMetricDelta"] div{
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
[class*="st-key-ust_"] [data-testid="stMetric"]{background:#f0f6fb;border:1px solid #c5d9e7;
border-top:4px solid #397499;padding:13px 16px;border-radius:12px}
[class*="st-key-ust_"] [data-testid="stMetricLabel"] p{font-size:1rem!important;font-weight:700!important;color:#254458!important}
[class*="st-key-ust_"] [data-testid="stMetricValue"],
[class*="st-key-ust_"] [data-testid="stMetricValue"] div{
font-size:clamp(1.1rem,2vw,1.65rem)!important;line-height:1.35!important;font-weight:800!important;
color:var(--ust-value,#123855)!important;white-space:normal!important;overflow-wrap:anywhere}
[class*="st-key-ust_profit"]{--ust-value:#ae281d}
[class*="st-key-ust_loss"]{--ust-value:#1658ac}
[class*="st-key-ust_profit"] [data-testid="stMetric"]{background:#fff2ed;border-top-color:#cb4631}
[class*="st-key-ust_loss"] [data-testid="stMetric"]{background:#eaf3ff;border-top-color:#2866ba}
.st-key-ust_income [data-testid="stMetric"]{background:#e6f7f1;border-top-color:#008574;--ust-value:#006352}
.st-key-ust_income [data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"]{
background:#fff6df;border-top-color:#bd7c00;--ust-value:#875000}
</style>""", unsafe_allow_html=True)

st.markdown("""<div style="background:linear-gradient(110deg,#0b2944,#006c66);color:white;
padding:22px 25px;border-radius:16px;margin-bottom:16px">
<small style="color:#93eadb;letter-spacing:2px">MARKET INSIGHT　 /　 U.S. TREASURY</small>
<div style="font-size:28px;font-weight:750;margin:5px 0">미국 국채</div>
매수 예산으로 이자 지급일과 세후 만기 수익을 계산합니다.</div>""", unsafe_allow_html=True)
section("매수 조건")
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
    return f"T {rate:g} {maturity:%m/%d/%y}  ·  {maturity:%Y.%m.%d} 만기"


choices = {label(n): n for n in available}
note = choices[a.selectbox("미국 국채 종목", list(choices))]
code,rate,maturity = note
st.caption(f"CUSIP  {code}　 ·　 연 {rate:g}%　 ·　 만기까지 {(maturity-settle).days:,}일　 ·　 반기 지급")
a,b = st.columns(2)
key = f"ust_{code}_{settle}"
customer_yield = a.number_input("손님금리 (보수후, 연 %)", min_value=-10., max_value=50.,
                                value=None, format="%.4f", placeholder="예: 3.777", key=key+"_rate")
price = b.number_input("손님가격 (보수후)", min_value=0., value=None, format="%.5f",
                       placeholder="예: 99313 또는 99.313", key=key+"_price")
st.caption("본사표의 최종 금리와 가격을 입력하세요. 가격에는 보수와 경과이자가 포함되어 있습니다. 최소 매수 액면 $30,000")
a,b,c = st.columns([1,2,1.5])
currency = a.selectbox("예산 통화", ["USD","KRW"])
won = currency == "KRW"
amount = b.number_input("매수 예산 ("+currency+")", min_value=1,
                        value=100000000 if won else 100000, step=1000000 if won else 1000,
                        key="ust_budget_"+currency)
fx = c.number_input("매수 환율 (원/달러)", min_value=1.,value=1400.,step=1.)
budget = amount/fx if won else amount
st.markdown(f"""<div class="ust-budget">
<div class="ust-label">매수 예산</div>
<div class="ust-amounts"><span>{usd(budget)}</span><span>{budget*fx:,.0f}원</span></div>
</div>
<div class="ust-fx-note">적용 환율 1달러 = {fx:,.2f}원 · 환율은 직접 입력하며 초기값은 예시입니다.</div>""",
            unsafe_allow_html=True)
if customer_yield is None or price is None:
    st.info("손님금리와 손님가격을 모두 입력하면 예상 결과가 표시됩니다.")
    st.stop()
with st.expander("매수 단위 · 세율 · 수령 환율"):
    a,b,c = st.columns(3)
    lot = a.number_input("액면 매수 단위 ($)",1,100000000,1000,100)
    tax = b.number_input("이자 원천징수율 (%)",0.,100.,15.4,.1)
    fx_out = c.number_input("수령 환율 (원/달러)",1.,value=fx,step=1.)
    st.caption("매수 단위는 예시입니다. 실제 거래 단위와 최소 매수액은 주문 화면에서 확인하세요.")
try:
    res = calculate(note, settle, budget, lot=lot, price=price, customer_yield=customer_yield, tax=tax/100)
except ValueError as exc:
    st.info(str(exc))
    st.stop()
if abs(res["implied"]-res["price"]) > .01:
    st.warning(f"금리로 계산한 참고가격({res['implied']:.3f})과 입력가격({res['price']:.3f})이 다릅니다. 종목·결제일·금리·가격을 확인하세요. 아래 계산은 입력가격 기준입니다.")
flows,paid,net = res["flows"],res["paid"],res["net"]
section("만기 보유 예상 결과")
st.caption(f"손님금리 연 {customer_yield:g}%  ·  액면 $100당 손님가격 {res['price']:.5f}  ·  다음 이자일 {flows[0][0]:%Y.%m.%d}  ·  만기 {maturity:%Y.%m.%d}")
gross_interest = sum(row[1] for row in flows)
last_payment = flows[-1][1] - flows[-1][3] + flows[-1][4]
net_krw = (paid + net)*fx_out - paid*fx
result_row([
    ("매수 액면", usd(res["face"]), res["face"]*fx),
    ("실제 소요 예상액", usd(paid), paid*fx),
    ("남은 예산", usd(res["cash"]), res["cash"]*fx),
], "buy")
result_row([
    ("세후 순이익", usd(net), net_krw),
    ("세후 누적 수익률", pct(net/paid), None),
    ("세후 연환산 (XIRR)", pct(res["irr"]), None),
], "profit" if net >= 0 else "loss")
result_row([
    ("세전 이자 합계", usd(gross_interest), gross_interest*fx_out),
    ("예상 이자소득세", f"{res['tax']*fx_out:,.0f}원", None),
    ("만기 원리금 (세후)", usd(last_payment), last_payment*fx_out),
], "income")
st.caption(f"매수 환율 {fx:,.2f}원 · 수령 환율 {fx_out:,.2f}원 · 원화 순이익에는 환차손익이 포함됩니다. 수익률은 달러 기준입니다.")
st.caption(f"매수 경과이자 {usd(res['accrued'])} 포함  ·  액면 상환차익 {usd(res['gain'])}  ·  세전 순이익 {usd(res['gross'])} ({res['gross']/paid:.2%})  ·  세금 {usd(res['tax'])} 상당")
section("이자와 원금 지급 일정")
st.caption("약정일 기준입니다. 휴일·결제 일정에 따라 입금일이 달라질 수 있습니다. 첫 이자는 매수 후 보유기간분에만 세율을 적용합니다.")
df = pd.DataFrame([{"지급일":day.isoformat(),"구분":"만기" if principal else "이자",
                    "세전 이자($)":coupon,"과세 이자($)":base,"예상 세금(원)":round(t*fx_out),
                    "세후 이자($)":coupon-t,"상환 원금($)":principal,"세후 수령액($)":principal+coupon-t}
                   for day,coupon,base,t,principal in flows])
st.dataframe(df.style.set_properties(subset=["세후 수령액($)"], **{"background-color":"#d9f6ed","color":"#005e4b"}).set_properties(subset=["예상 세금(원)"], **{"background-color":"#fff0d1","color":"#774100"}).format({k:"{:,.2f}" if "$" in k else "{:,.0f}" for k in df.columns[2:]}),
             hide_index=True,use_container_width=True)
export = df.copy()
export.insert(0,"CUSIP",code)
for k,v in {"결제일":settle,"액면($)":res["face"],"손님가격(100달러당)":res["price"],"손님금리(%)":customer_yield,
            "총 결제금액($)":paid,"수령환율":fx_out,"세율(%)":tax,"세후 누적수익률(%)":net/paid*100}.items():
    export[k]=v
st.download_button("지급 일정 CSV 저장",export.round(6).to_csv(index=False).encode("utf-8-sig"),
                   f"UST_{code}_{settle}.csv","text/csv")
section("환율에 따른 원화 수익")
st.caption("각 환율로 모든 이자와 원금을 환전한다고 가정합니다. 매수 후 남은 예산은 제외합니다.")
scenarios=[]
for f in [fx_out*.95,fx_out,fx_out*1.05]:
    gain=(paid+net)*f-paid*fx
    scenarios.append({"수령 환율":f"{f:,.2f}원","세후 원화 손익":f"{gain:+,.0f}원","원화 누적 수익률":f"{gain/(paid*fx):+.2%}"})
st.dataframe(pd.DataFrame(scenarios),hide_index=True,use_container_width=True)
st.caption(f"원화 손익분기 환율  {paid*fx/(paid+net):,.2f}원/달러")

section("중도매도 시뮬레이션")
if (maturity-settle).days <= 1:
    st.info("만기 전 매도 가능한 날짜가 남아 있지 않습니다.")
    st.stop()
st.caption("보유 수량 전부를 매도한다고 가정합니다. 매도일에 지급되는 이자는 매도 전에 받은 것으로 계산합니다.")
a,b = st.columns(2)
sale = a.date_input("매도 결제일", settle+timedelta(days=min(90,(maturity-settle).days-1)),
                    min_value=settle+timedelta(days=1),max_value=maturity-timedelta(days=1),
                    key=key+"_exit_day")
exit_fx = b.number_input("매도 환율 (원/달러)",min_value=1.,value=fx_out,step=1.)
mode = st.radio("매도가격 산출 방식",["예상 매도금리","매도가격 직접 입력"],horizontal=True)
if mode == "예상 매도금리":
    y = st.number_input("예상 매도금리 (연 %)", -10., 50., customer_yield, .1, format="%.4f",
                        key=f"{key}_yield_{customer_yield}")
    params = dict(yield_pct=y)
    st.caption(f"매수금리 대비 {y-customer_yield:+.3f}%p  ·  매도일의 남은 현금흐름으로 이론가격을 계산합니다. 실제 매도 호가와 다를 수 있습니다.")
else:
    dirty = st.number_input("경과이자가 포함된 최종 매도가격",min_value=0.,value=None,
                            placeholder="예: 99.313 또는 99313",format="%.5f",key=f"{key}_exit_{sale}")
    if dirty is None:
        st.info("매도비용을 반영한 최종 매도가격을 입력하세요.")
        st.stop()
    params = dict(dirty=dirty)
try:
    sold = simulate_sale(res, sale, **params)
except ValueError as exc:
    st.warning(str(exc))
    st.stop()
coupon_net = sold["coupons"]-sold["coupon_tax"]
won_gain = sold["proceeds"]*exit_fx+coupon_net*fx_out-paid*fx
st.markdown(f"**보유 {(sale-settle).days:,}일　 ·　 액면 100달러당 매도가격 {sold['price']:.5f}　 ·　 이자 수령 {sold['count']}회**")
result_row([
    ("매도일 세후 입금액", usd(sold["proceeds"]), sold["proceeds"]*exit_fx),
    ("받은 세후 이자", usd(coupon_net), coupon_net*fx_out),
    ("세후 총 회수액", usd(sold["proceeds"]+coupon_net),
     sold["proceeds"]*exit_fx + coupon_net*fx_out),
], "exit")
for col,(title,value,sign) in zip(st.columns(3),[
        ("세후 달러 손익",usd(sold["net"]),sold["net"]),
        ("세후 보유 수익률",pct(sold["total_return"]),sold["net"]),
        ("세후 원화 손익",f"{won_gain:+,.0f}원",won_gain)]):
    with col.container(key="ust_"+("profit" if sign>=0 else "loss")+"_"+title.replace(" ","_")):
        st.metric(title,value,border=True)
st.caption(f"매도가격에 포함된 경과이자 {usd(sold['accrued'])}  ·  매도 시 예상 세금 {usd(sold['sale_tax'])}  ·  기수령 이자 세금 {usd(sold['coupon_tax'])}")
st.write(f"매도 시 예상 세금은 약 **{sold['sale_tax']*exit_fx:,.0f}원**입니다. 원화 손익은 기수령 이자에 {fx_out:,.2f}원, 매도대금에 {exit_fx:,.2f}원을 적용했습니다.")
st.markdown("#### 중도매도와 만기 보유 비교")
compare=[]
for case,end,profit,irr,total_tax in [
    ("중도매도",sale,sold["net"],sold["irr"],sold["sale_tax"]+sold["coupon_tax"]),
    ("만기 보유",maturity,net,res["irr"],res["tax"])]:
    compare.append({"구분":case,"회수일":end.isoformat(),"총 세금($)":f"{total_tax:,.2f}",
                    "세후 손익($)":f"{profit:+,.2f}","누적 수익률":pct(profit/paid),"연환산 수익률":pct(irr)})
st.dataframe(pd.DataFrame(compare),hide_index=True,use_container_width=True)
st.caption("보유기간이 다르므로 누적 수익률과 연환산 수익률을 함께 보세요. 매도 후 재투자는 제외합니다. 단기 보유의 연환산 수익률은 크게 변동할 수 있습니다.")
if mode == "예상 매도금리":
    st.markdown("#### 같은 날 매도금리가 달라진다면")
    sensitivity=[]
    for shift in [-1.,-.5,0.,.5,1.]:
        scenario=simulate_sale(res,sale,yield_pct=y+shift)
        sensitivity.append({"금리 변화":f"{shift:+.1f}%p" if shift else "입력 기준",
                            "매도금리":f"{y+shift:.3f}%","매도가격":f"{scenario['price']:.4f}",
                            "세후 손익($)":f"{scenario['net']:+,.2f}","보유 수익률":pct(scenario['total_return'])})
    st.dataframe(pd.DataFrame(sensitivity),hide_index=True,use_container_width=True)

with st.expander("계산 근거와 주의사항"):
    st.write("매수 결제일 당일 쿠폰은 제외하며 반기 실제 일수로 경과이자를 계산합니다. 손님금리는 세전 만기수익률로, 반기 복리(잔여 1회는 단리)로 계산한 가격과 대조합니다. 결제금액과 수익률은 입력한 손님가격 기준이며 이자와 세금은 표면금리 기준입니다. 연환산 수익률은 약정 현금흐름의 365일 기준 복리 내부수익률입니다. ±100% 범위를 벗어나면 표시하지 않습니다.")
    st.write("한국 거주 개인의 일반계좌 직접투자, 유통시장 매매차익과 환차익 비과세를 가정합니다. 발행할인액 과세, 종합과세, 환전 비용, 세금 절사 등은 미반영입니다. 원화 세금을 달러 상당액으로 환산해 수익에서 차감했습니다. 실제 세액과 출금 통화는 거래내역을 확인하세요.")
    st.write("중도매도 시 금리와 환율 변동으로 원금 손실이 가능합니다. 매수 가능 여부와 결제일은 주문 화면에서 확인하세요.")
    st.markdown("[미 재무부 국채 안내](https://www.treasurydirect.gov/marketable-securities/treasury-notes/) · [미국 국채 종목표](https://www.treasurydirect.gov/instit/annceresult/press/preanre/2026/BBPA_20260304184000.pdf)")
