"""Market Insight | KRX 금 현물"""
from html import escape
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from gold_data import daily, snapshot, KST, KRX
from gold_math import reference, premium, target, buy, sale
from treasury_budget import budget_input
import gold_krx as krx
import gold_kis as kis

@st.cache_data(ttl=28,show_spinner=False)
def current():
    return snapshot(current_only=True)


@st.cache_data(ttl=300,show_spinner=False)
def read_quotes():
    return snapshot()


def html(value):
    st.markdown(value,unsafe_allow_html=True)


def cards(items):
    parts=[]
    for name,val,detail in items:
        parts.append(f'<div><small>{escape(name)}</small><strong>{escape(val)}</strong><span>{escape(detail)}</span></div>')
    html('<div class="gtiles">'+''.join(parts)+'</div>')


def heading(title):
    html(f'<div class="ghead">{title}</div>')


def graph(frame,colors,unit=""):
    fig=go.Figure()
    for col,color in zip(frame,colors):
        fig.add_trace(go.Scatter(x=frame.index,y=frame[col],mode="lines+markers",
            marker={"size":4},line={"width":2.6,"color":color},name=col,
            hovertemplate="%{y:,.2f}"+unit+"<extra>%{fullData.name}</extra>"))
    fig.update_layout(height=325,hovermode="x unified",margin=dict(l=5,r=8,t=10,b=8),
        legend=dict(orientation="h",y=-.2),xaxis_tickformat="%m/%d",
        yaxis_ticksuffix=unit,yaxis_gridcolor="rgba(130,146,154,.2)")
    st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})


html("""<style>
.goldhero{padding:23px 26px;color:#fff;background:linear-gradient(110deg,#10283b,#0b4946);border-radius:16px;border-bottom:4px solid #ddb862;margin-bottom:8px}
.goldhero b{display:block;color:#ffe09b;font-size:1.94rem;line-height:1.5}
.goldhero span{font-weight:700;letter-spacing:2px;color:#ffdf93;font-size:.8rem}
.gtiles{display:grid;gap:12px;grid-template-columns:repeat(3,minmax(0,1fr));margin:5px 0 14px}
.gtiles>div{padding:15px;background:#fff;border:1px solid #d4e2e1;border-radius:13px;box-shadow:0 3px 8px #082f3510;color:#12324a}
.gtiles>div:first-child{background:#fff5db;border-color:#e7c882;color:#694507}
.gtiles strong{display:block;font-size:clamp(1.24rem,2vw,1.78rem);line-height:1.5;overflow-wrap:anywhere;font-variant-numeric:tabular-nums}
.gtiles small{font-size:.97rem;font-weight:700}.gtiles span{font-size:.86rem;color:#41586a}
.ghead{font-size:1.17rem;font-weight:750;border-left:5px solid #d4a335;padding-left:11px;margin:16px 0 9px}
.gbar{background:#10364a;color:#fff;padding:18px 22px;border-radius:14px}
.gbar strong{color:#ffdf88;font-size:1.4rem}.gbar aside{display:flex;justify-content:space-between;font-size:.84rem;color:#e1f4f1}
.gtrack{height:10px;background:linear-gradient(90deg,#5098e6,#57caba 40%,#e8ddaa 60%,#f2b454 80%,#e45f54);position:relative;margin:17px 3px 10px;border-radius:6px}
.gtrack i{position:absolute;background:white;top:-6px;height:22px;width:6px;border-radius:5px;box-shadow:0 0 0 2px #142b3d}
.stMain:has(.goldhero) [data-testid=stWidgetLabel] p{font-size:1rem!important;font-weight:650}
.stMain:has(.goldhero) [data-baseweb=tab] p{font-size:1rem;font-weight:700}
@media(max-width:700px){.gtiles{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}.gtiles>div{padding:11px}.gtiles>div:last-child:nth-child(odd){grid-column:1/-1}.gtiles strong{font-size:1.1rem}.gtiles small,.gtiles span{font-size:.8rem}.goldhero{padding:15px}}
</style>
<div class="goldhero"><span>MARKET INSIGHT　 /　 GOLD</span><b>금 현물</b>국제 금값과 환율이 국내 금 가격에 미치는 영향을 비교합니다.</div>""")
left,right=st.columns([3,1])
manual=left.toggle("시세 직접 입력",key="gold_manual")
refresh=right.button("시세 새로고침",type="primary",use_container_width=True)
if refresh:
    read_quotes.clear()
    current.clear()
    krx.quote.clear()
    kis.quote.clear()
    st.session_state.pop('gold_kis_pause',None)
with st.spinner("금 현물과 환율 조회 중"):
    data=read_quotes()
hist=daily(data)
matched=hist.dropna().copy()
matched["원화 환산"]=reference(matched.gold_days,matched.fx_days)
matched["괴리율"]=premium(matched.krx,matched.gold_days,matched.fx_days)
kseries=hist.krx.dropna()
kdate=kseries.index[-1].date()
local=float(kseries.iloc[-1])
spot=float(matched.iloc[-1].gold_days)
fx=float(matched.iloc[-1].fx_days)
app,secret=krx.credentials()
kis_key,kis_secret=kis.credentials()
use_kis=bool(kis_key and kis_secret)
connected=use_kis or bool(app and secret)
provider="한투" if use_kis else "키움"
override=not manual and left.toggle("KRX 현재가만 직접 입력",key="gold_krx_only")
auto=False
if connected and not manual and not override:
    auto=left.toggle("장중 15초 자동 조회",value=True,key="gold_auto")
if use_kis and not manual and not override:
    st.caption("한투 KIS · 금 99.99 1kg 조회 시도 · 장외에는 시세 새로고침으로 연결을 확인하세요.")
elif not connected and not manual:
    st.caption("한투 KIS_APP_KEY · KIS_APP_SECRET 미설정 · KRX 현재가만 직접 입력할 수 있습니다.")
if override:
    local=st.number_input("KRX 금 99.99 현재가 (원/g)",min_value=10.,step=10.,value=None,key="gold_only",placeholder="현재가 입력")
if manual:
    spot=data.get("gold",(spot,))[0]
    fx=data.get("fx",(fx,))[0]
    a,b,c=st.columns(3)
    for key,val in zip(("g_krx","g_xau","g_fx"),(local,spot,fx)):
        if key not in st.session_state:
            st.session_state[key]=val
    local=a.number_input("KRX 금 (원/g)",min_value=10.,step=10.,key="g_krx")
    spot=b.number_input("금 현물 (달러/oz)",min_value=.01,step=1.,key="g_xau")
    fx=c.number_input("원/달러",min_value=.01,step=1.,key="g_fx")
    local_time=gold_time=fx_time="직접 입력"
    st.caption("입력값으로 계산 중입니다. 직접 입력을 끄면 조회한 가격으로 돌아갑니다. 과거 차트는 변경되지 않습니다.")

@st.fragment(run_every=15 if auto else None)
def board(local,spot,fx):
    now=pd.Timestamp.now(tz=KST)
    session=krx.in_session(now)
    local_time=f"{kdate:%Y.%m.%d} 종가"
    ready=manual
    if manual:
        local_time=gold_time=fx_time="직접 입력"
    else:
        prices=current() if override or (connected and session) else data
        spot,ts=prices.get("gold",data.get("gold",(spot,matched.index[-1].tz_localize(KST))))
        fx,tf=prices.get("fx",data.get("fx",(fx,matched.index[-1].tz_localize(KST))))
        gold_time=f"Gold API · {ts:%m/%d %H:%M}" if "gold" in data or "gold" in prices else f"{ts:%m/%d} 일별 자료"
        fx_time=f"Yahoo · {tf:%m/%d %H:%M}" if "fx" in data or "fx" in prices else f"{tf:%m/%d} 일별 자료"
        valid=False
        if override and local is not None:
            local_time="직접 입력"
            valid=True
        else:
            if local is None:
                local=float(kseries.iloc[-1])
            if connected and not override and (session or (use_kis and st.session_state.pop("gold_kis_probe",False))):
                pause=st.session_state.get("gold_kis_pause")
                if use_kis and pause and (now-pause[0]).total_seconds()<300:
                    tick,error=None,pause[1]
                elif use_kis:
                    tick,error=kis.quote(kis_key,kis_secret)
                    if error:
                        st.session_state["gold_kis_pause"]=(now,error)
                else:
                    tick,error=krx.quote(app,secret)
                if error:
                    st.warning(error+(" · 5분 뒤 재시도 또는 시세 새로고침" if use_kis else ""))
                if tick and tick[1].date()==now.date():
                    local,stamp=tick
                    valid=session and krx.fresh(stamp,pd.Timestamp.now(tz=KST),120)
                    label="1분봉" if use_kis else "체결"
                    if not valid:
                        label+=" · 지연" if session else " · 장외"
                    local_time=f"{provider} · {stamp:%m/%d %H:%M:%S} {label}"
        now=pd.Timestamp.now(tz=KST)
        ready=valid and all(krx.fresh(t,now,600) for t in (ts,tf))
    ref=reference(spot,fx)
    gap=premium(local,spot,fx)
    cards([("KRX 금 99.99",f"{local:,.0f}원/g",local_time),
           ("국제 금 현물",f"${spot:,.2f}/oz",gold_time),("원·달러 환율",f"{fx:,.2f}원",fx_time),
           ("국제 금 원화 환산",f"{ref:,.0f}원/g","금값 × 환율 ÷ 31.1034768"),
           ("국내외 가격 차이",f"{local-ref:+,.0f}원/g" if ready else "—","KRX 가격 − 국제 환산가" if ready else "기준 시각 확인 필요"),
           ("금 한 돈 환산",f"{local*3.75:,.0f}원","3.75g · 소매가와 차이 있음")])
    if ready:
        state="국제 환산가보다 낮음" if gap< -1 else "국제 환산가 근접" if gap<1 else "국내 가격이 높음" if gap<3 else "국내 가격 차이 확대" if gap<5 else "높은 국내 프리미엄"
        html(f"""<div class="gbar">국내 프리미엄 · 참고값　<strong>{gap:+.2f}%</strong>　{state}
<div class="gtrack"><i style="left:calc({max(0,min(100,50+gap*10)):.2f}% - 3px)"></i></div>
<aside><span>−5% 이하</span><span>−1%</span><span>0%</span><span>+1%</span><span>+5% 이상</span></aside></div>""")
    else:
        html('<div class="gbar">국내 프리미엄　<strong>비교 대기</strong>　종가와 장중 시세는 비교하지 않습니다.</div>')
    st.caption("한국시간 · 국내 분봉 또는 체결 2분 이내, 국제 금·환율 각각 10분 이내 기준입니다. 직접 입력한 값은 그대로 사용합니다.")
    if auto and session:
        st.caption("상단 시세만 자동 갱신됩니다. 아래 계산에 최신 시세를 적용하려면 시세 새로고침을 누르세요.")
    st.session_state["gold_board"]=(local,spot,fx,gap,local_time,ready)

st.session_state["gold_kis_probe"]=bool(refresh and use_kis and not krx.in_session(pd.Timestamp.now(tz=KST)))
board(local,spot,fx)
board_values=st.session_state["gold_board"]
if refresh or not auto or "gold_calc" not in st.session_state or not board_values[-1] or not st.session_state["gold_calc"][-1] or st.session_state.get("gold_prev_auto")!=auto:
    st.session_state["gold_calc"]=board_values
st.session_state["gold_prev_auto"]=auto
local,spot,fx,gap,local_time,ready=st.session_state["gold_calc"]
if not ready:
    common=matched.iloc[-1]
    local,spot,fx,gap=map(float,[common.krx,common.gold_days,common.fx_days,common["괴리율"]])
    local_time=f"{common.name:%Y.%m.%d} 공통 일별 자료 예시"
st.caption(f"투자 계산·손익 지도 기준　{local_time} · {local:,.0f}원/g · 금 ${spot:,.2f}/oz · 환율 {fx:,.2f}원")
market,invest,heat,guide=st.tabs(["시장분석","투자 계산","손익 지도","투자·세금"])
with market:
    heading("금값과 환율의 움직임")
    a,b=st.columns([2,1])
    mode=a.radio("차트",["수익률 비교","국내 가격","프리미엄"],horizontal=True)
    days=b.selectbox("최근 거래일",[5,10,20],index=2)
    frame=matched.tail(days)
    line=kseries.tail(days)
    if mode=="국내 가격":
        graph(line.to_frame("KRX 금 현물"),["#b17a11"],"원")
        st.caption(f"종가 기준 · {line.index[0]:%Y.%m.%d}~{line.index[-1]:%Y.%m.%d} · 최저 {line.min():,.0f}원 · 최고 {line.max():,.0f}원")
    else:
        if mode=="프리미엄":
            graph(frame["괴리율"].to_frame("국내 프리미엄"),["#b17a11"],"%")
        else:
            idx=frame[["krx","gold_days","fx_days","원화 환산"]].copy()
            idx.columns=["KRX 금","국제 금","원·달러","국제 금 원화 환산"]
            graph(idx/idx.iloc[0]*100,["#00796b","#cf9015","#5575c7","#9a5596"])
        st.caption(f"{frame.index[0]:%Y.%m.%d}~{frame.index[-1]:%Y.%m.%d} · 세 시장 공통 관측일만 사용합니다. 수익률 비교는 첫날을 100으로 맞춥니다.")
    compare=[]
    for size in [5,10,20]:
        block=matched.tail(size)
        if len(block)<size:
            continue
        returns=(block.iloc[-1]/block.iloc[0].replace(0,float('nan'))-1)*100
        compare.append({"관측 구간":f"{size}거래일","국제 금":f"{returns.gold_days:+.2f}%","원·달러":f"{returns.fx_days:+.2f}%",
                       "원화 환산":f"{returns['원화 환산']:+.2f}%","KRX 금":f"{returns.krx:+.2f}%"})
    st.dataframe(pd.DataFrame(compare),hide_index=True,use_container_width=True)
    st.caption("기간 첫날 종가 대비 마지막 종가 기준입니다. 환율이 오르면 같은 달러 금값에서도 원화 환산가는 상승합니다.")
    with st.expander("일별 가격과 프리미엄 보기"):
        view=frame.rename(columns={"krx":"금 원/g","gold_days":"달러/oz","fx_days":"원/달러","괴리율":"괴리율(%)"}).round(2)
        view.index=view.index.strftime("%Y.%m.%d")
        st.dataframe(view.iloc[::-1],use_container_width=True)
    st.download_button("비교 시세 CSV 저장",matched.rename(columns={"krx":"KRX 원/g","gold_days":"XAU/USD","fx_days":"원/달러"}).to_csv(index_label="날짜").encode("utf-8-sig"),"gold_daily.csv","text/csv")
with invest:
    heading("매수 가능한 금 수량")
    a,b=st.columns([3,2])
    budget=budget_input(a,"KRW","gold")
    entry=b.number_input("매수 단가 (원/g)",10.,value=local,step=10.,key=f"gold_entry_{local}")
    a,b=st.columns(2)
    bf=a.number_input("매수 수수료율 (%)",0.,10.,0.,.01,format="%.3f")
    sf=b.number_input("매도 수수료율 (%)",0.,10.,0.,.01,format="%.3f")
    st.caption("수수료 기본값은 0%입니다. 거래 채널의 실제 요율을 입력하세요. 예산과 수수료는 손익 지도에도 반영됩니다.")
    pos=buy(budget,entry,bf,sf)
    cards([("매수 가능",f"{pos['grams']:,}g",f"{pos['grams']/3.75:,.2f}돈"),
           ("총 매수금액",f"{pos['cost']:,.0f}원",f"매수 수수료 {pos['fee']:,.0f}원 포함"),
           ("잔여 예산",f"{pos['cash']:,.0f}원","1g 미만 제외")])
    heading("목표 가격과 예상 손익")
    a,b,c=st.columns(3)
    goal=a.number_input("목표 국제 금값 ($/oz)",.01,value=spot,step=10.,key=f"gold_target_{spot}")
    goal_fx=b.number_input("목표 환율 (원/달러)",.01,value=fx,step=10.,key=f"gold_target_fx_{fx}")
    goal_gap=c.number_input("목표 프리미엄 (%)",min_value=-99.,value=float(gap),step=.5,format="%.3f",key=f"gold_gap_{gap:.6f}")
    dest=target(goal,goal_fx,goal_gap)
    if pos['grams']:
        total,profit,ret=sale(pos,dest)
        cards([("목표 환산가격",f"{dest:,.0f}원/g",f"손익분기 호가 {pos['breakeven']:,}원/g"),
               ("매도 후 회수액",f"{total:,.0f}원","잔여 예산 제외"),
               ("예상 손익",f"{profit:+,.0f}원",f"수수료 반영 {ret:+.2f}%")])
        base=entry
        steps=[target(spot,fx,gap),target(goal,fx,gap),target(goal,goal_fx,gap),dest]
        values=[(v-u)*pos['grams'] for u,v in zip([base]+steps,steps)]+[-pos["fee"]-dest*pos["grams"]*sf/100]
        fig=go.Figure(go.Waterfall(x=["매수가 차이","국제 금","환율","프리미엄","수수료","총손익"],
            measure=["relative"]*5+["total"],y=[round(x,5) for x in values]+[0],
            increasing={"marker":{"color":"#c34138"}},decreasing={"marker":{"color":"#225da4"}},
            totals={"marker":{"color":"#00776b"}},hovertemplate="%{x} %{y:,.0f}원<extra></extra>"))
        fig.update_layout(height=310,margin=dict(t=14,l=5,r=8,b=8),yaxis_title="손익(원)")
        st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})
        st.caption("매수 단가와 기준 시세의 차이부터 금값, 환율, 프리미엄을 차례로 적용한 기여도입니다. 목표가격은 이론값이며 실제 호가 단위와 체결가에 따라 달라질 수 있습니다.")
    else:
        st.warning("수수료 포함 1g 이상 매수할 수 있도록 예산을 늘려 주세요.")

with heat:
    heading("국제 금값 × 원·달러 환율")
    st.caption(f"매수 {entry:,.0f}원/g · {pos['grams']:,}g · 매수와 매도 수수료 반영 · 투자 계산 탭에서 예산 및 단가 변경")
    gap_mode=st.radio("매도 시 프리미엄",["기준값 유지","0%로 해소","목표값 적용"],horizontal=True)
    spread={"기준값 유지":gap,"0%로 해소":0.,"목표값 적용":goal_gap}[gap_mode]
    if pos["grams"]:
        moves=[-10,-5,0,5,10]
        changes=[20,10,0,-10,-20]
        def scenario(g,f):
            return sale(pos,target(spot*(1+g/100),fx*(1+f/100),spread))
        z=[[scenario(g,f)[2] for f in moves] for g in changes]
        ceiling=max(abs(v) for row in z for v in row) or 1
        cells=''
        for i,g in enumerate(changes):
            cells+=f"<div>금 {g:+}%</div>"
            for j,f in enumerate(moves):
                val=z[i][j]
                ink="187,47,42" if val>0 else "24,82,157"
                opacity=.06+.91*abs(val)/ceiling
                color="#fff" if opacity>.61 else "#102c42"
                border="outline:2px solid #b5861b;outline-offset:-2px;" if g==f==0 else ""
                cells+=f'<div style="background:rgba({ink},{opacity:.3f});color:{color};{border}" title="{scenario(g,f)[1]:+,.0f}원">{val:+.1f}%</div>'
        labels=''.join(f"<div>{f:+}%</div>" for f in moves)
        html(f"""<style>.gmap{{display:grid;grid-template-columns:1.15fr repeat(5,1fr);gap:3px;background:white;border-radius:12px;padding:5px}}
.gmap>div{{display:grid;place-items:center;min-height:54px;background:#e8f0f4;color:#15374a;font-weight:750;border-radius:6px;font-size:clamp(.85rem,1.2vw,1rem)}}
@media(max-width:520px){{.gmap{{gap:1px;padding:1px}}.gmap>div{{font-size:clamp(.58rem,2.65vw,.78rem);min-height:42px}}}}</style>
<div class="gmap"><div>환율 →</div>{labels}{cells}</div>""")
        st.caption(f"빨강은 수익, 파랑은 손실입니다. 금색 테두리는 금값과 환율이 그대로인 경우입니다. 매도 프리미엄 {spread:+.2f}%")
        a,b=st.columns(2)
        g=a.selectbox("금값 변동",changes,index=1,format_func=lambda v:f"{v:+}%")
        f=b.selectbox("환율 변동",moves,index=0,format_func=lambda v:f"{v:+}%")
        total,profit,ret=scenario(g,f)
        cards([("매도 환산가",f"{target(spot*(1+g/100),fx*(1+f/100),spread):,.0f}원/g",f"환율 {fx*(1+f/100):,.2f}원"),
               ("예상 손익",f"{profit:+,.0f}원",f"수익률 {ret:+.2f}%"),
               ("매도 후 회수액",f"{total:,.0f}원","잔여 예산 제외")])
    else:
        st.info("투자 계산에서 1g 이상 매수 가능한 예산을 입력하세요.")

with guide:
    heading("금값이 움직일 때 함께 볼 지표")
    st.markdown("**미국 실질금리**가 오르면 이자가 없는 금의 보유 기회비용이 커집니다. **달러 강세**는 달러 표시 금값에 부담이 될 수 있지만, 원·달러 환율 상승은 원화 환산가를 높입니다.")
    st.markdown("**국내 프리미엄**이 줄면 국제 금값이 올라도 국내 수익률이 낮아질 수 있습니다. 손익 지도에서 ‘0%로 해소’를 선택해 영향을 비교하세요.")
    heading("투자 방법별 비용과 과세")
    st.caption("한국 거주 개인 일반계좌의 일반적인 경우 · 세법과 상품 구조에 따라 달라질 수 있습니다.")
    for name,desc in [
        ("KRX 금 현물","전용 계좌에서 1g씩 거래합니다. 장내 매매차익은 비과세이며 실물 인출 시 부가세 10%와 인출 비용이 발생합니다."),
        ("국내 상장 금 ETF","일반적으로 과세 대상 매매차익에 15.4%가 원천징수됩니다. 보수와 환헤지 여부, 현물·선물 구조를 확인하세요."),
        ("골드뱅킹","은행 고시가격과 매매가격 차이를 확인하세요. 일반적으로 매매차익에 배당소득세 15.4%가 적용됩니다."),
        ("실물 골드바","구입 시 부가세와 제작비, 보관 부담이 있습니다. 한 돈 환산값과 소매 구매가격은 다릅니다."),
        ("미국 상장 금 ETF","해외주식 양도소득 과세 여부와 환전 비용, 거래시간을 확인하세요. 상품별 구조가 다릅니다.")]:
        st.markdown(f"**{name}**　{desc}")
    st.warning("금은 원금 보장 상품이 아닙니다. 거래 전 증권사 호가와 실제 수수료를 확인하세요.")
    st.markdown("[한국거래소 금시장 안내](https://www.krx.co.kr/contents/OPN/01/01050206/OPN01050206.jsp)")
with st.expander("시세 출처와 계산 기준"):
    st.write("KRX 금 99.99 1kg 종목의 1g 가격을 사용합니다. 미니금과 장외 골드바 시세는 다를 수 있습니다. 장내 거래 시간은 09:00~15:30이며 호가 단위는 10원입니다.")
    st.write("국제 금 현물(USD/트로이온스) × 원·달러 환율 ÷ 31.1034768 = 국제 금 원화 환산가(원/g). 국내 프리미엄은 KRX 가격을 환산가로 나눈 뒤 1을 뺀 비율입니다.")
    st.write("금 99.99 1kg은 한투 현재가·당일 분봉으로 조회를 시도합니다. 한투 키가 없으면 키움 체결가(ka50079)를 이용합니다. 자동 조회는 평일 09:00~15:30에 조회합니다. 장중 연동 시 국제 금·환율은 약 30초, 일별 자료는 5분간 저장합니다. 종가와 현물 시세는 기준 시각이 다릅니다. 조회 불가 시에는 보관한 2026.11.26~12.23 일별 자료를 사용합니다. 차트의 날짜를 확인하세요.")
    st.markdown(f"[KRX 일별 종가 · 주가맵]({KRX}) · [Gold API](https://gold-api.com/assets/gold) · [Yahoo 환율](https://finance.yahoo.com/quote/KRW=X/) · [국제 금 일별](https://kr.investing.com/currencies/xau-usd-historical-data) · [환율 일별](https://kr.investing.com/currencies/usd-krw-historical-data)")
