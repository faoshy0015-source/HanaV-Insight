"""Market Insight Market Board v3.0 (read-only)."""
import os
from html import escape
import pandas as pd
import streamlit as st
import market_graphics as mg264
from data_sources import get_kis_access_token, get_news
from marketboard_engine import Board, candidates, rank_movers, session_open, MAX_CODES, KST
from datetime import datetime

def setting(name):
    try:
        v=st.secrets.get(name,"")
        if v: return str(v).strip()
    except Exception: pass
    return os.getenv(name,"").strip()

@st.cache_resource(max_entries=2)
def shared_board(key,secret):
    return Board(key,secret)

@st.cache_data(ttl=72000,show_spinner=False,max_entries=4)
def token(key,secret):
    return get_kis_access_token(key,secret)

@st.cache_data(ttl=300,show_spinner=False,max_entries=64)
def news(name):
    return get_news(name,8)

# Disclosed sample map: no invented classification for unfamiliar stocks.
SECTORS={
"반도체":"005930 000660 042700 036930 403870 240810 058470 000990",
"2차전지":"373220 006400 247540 086520 051910 003670 066970",
"전력기기":"267260 298040 034020 010120 103590",
"방산":"012450 047810 079550 272210",
"조선":"009540 010140 329180 042660",
"자동차":"005380 000270 012330",
"인터넷":"035420 035720",
"바이오":"207940 068270 196170 128940 141080 328130",
"금융":"105560 055550 086790 316140",
"미디어·엔터":"035900 035760 041510 352820",
"게임":"263750 259960 036570 251270",
"화장품":"090430 051900 161890 192820 278470",
"로봇":"277810 454910 108490 056080 090360 058610",
"원전·에너지":"052690 051600",
"건설":"000720 006360 047040",
"철강":"005490 004020 001230",
"운송·물류":"003490 011200 086280",
"음식료":"097950 004370 271560",
"통신":"017670 030200 032640",
"유통":"004170 023530 139480",
"의료기기":"214150 041830",
"증권":"006800 005940 016360 039490",
"보험":"032830 000810 005830"}
SECTOR={c:s for s,codes in SECTORS.items() for c in codes.split()}

def fmt(v,pattern):
    return format(v,pattern) if v is not None else "미확인"

def open_analyze(code):
    st.session_state["query"]=code
    st.session_state.pop("hanav_sidebar_selected_stock",None)
    st.switch_page("stock_analyze.py")

st.title("⚡ 실시간 마켓보드")
st.caption("V3.2 · KRX 순간 거래 집중 감지 · 코스피·코스닥 별도 탐색 + 최대 20종목 실시간 체결")
st.info("시장 전체 틱 감시가 아닌 순위 API 선별 감시입니다. 실제 체결은 웹소켓 수신 시에만 표시하며 주문 기능은 없습니다.")
key,secret=setting("KIS_APP_KEY"),setting("KIS_APP_SECRET")
if not key or not secret:
    st.warning("기존 KIS_APP_KEY / KIS_APP_SECRET 설정을 확인하세요.")
    st.stop()

with st.expander("⚙️ 감지 조건",expanded=False):
    a,b=st.columns(2)
    window=a.selectbox("순간 집계 구간(초)",[5,10,30,60],index=1)
    min_amt=b.number_input("구간 거래대금(억원)",min_value=0.1,max_value=1000.0,value=3.0,step=0.5)
    a,b=st.columns(2)
    min_vol=a.number_input("구간 거래량(주)",min_value=1000,value=50000,step=1000)
    min_ratio=b.number_input("직전 60초 평균 대비 거래량(배)",min_value=1.0,value=5.0,step=0.5)
    min_block=st.number_input("단일 체결금액(억원)",min_value=0.1,value=1.0,step=0.1)
    st.caption("하나라도 충족하면 포착 · 급증률은 동일 시간으로 환산한 직전 60초 평균 거래량 대비 배수 · 비교 자료 필요")

auto=st.toggle("장중 자동 갱신 (5초 화면 / 15초 순위)",value=True,key="mb_auto")
sort=st.radio("정렬",["순간 거래대금","순간 거래량","거래량 급증률","최근 체결"],horizontal=True)
board=shared_board(key,secret)

def render():
    access=token(key,secret)
    if not access:
        st.error("KIS 인증 실패 · 기존 API 설정을 확인하세요.")
        return
    groups,errors,deltas=board.ranks(access)
    movers=rank_movers(groups,deltas) if session_open() else []
    desired=candidates(groups,movers=movers)
    if auto: board.touch(desired)
    status,active,live,rejected=board.snapshot(window)
    now=datetime.now(KST)
    st.caption(f"화면 갱신 {now:%m/%d %H:%M:%S} KST · 순위 최대 30개/유형 · 웹소켓 {status} · 체결 수신 확인 {active}/{len(desired)}종목")
    if errors: st.warning("순위 조회 실패: "+", ".join(errors))
    if rejected: st.warning(f"웹소켓 구독 거절 {rejected}건 · API 동시 구독 조건 확인")
    if not session_open(): st.info("정규장 외 시간입니다. 순위는 마지막 제공 자료일 수 있으며 순간 체결은 표시하지 않습니다.")
    elif not auto: st.info("자동 갱신 중지 · 실시간 연결은 다른 접속자가 없으면 자동 종료됩니다.")
    elif not live: st.info("실시간 체결 수신 대기 중 · 아래 순간 거래 집중 종목(10초 환산)에서 확인할 수 있습니다.")
    alerts=[r for r in live if r["amount"]>=min_amt*1e8 or r["volume"]>=min_vol
            or (r["ratio"] is not None and r["ratio"]>=min_ratio) or r["largest"]>=min_block*1e8]
    field={"순간 거래대금":"amount","순간 거래량":"volume","거래량 급증률":"ratio","최근 체결":"trade_time"}[sort]
    alerts.sort(key=lambda x:x[field] if x[field] is not None else -1,reverse=True)
    mg264.cards(("집중 감시 후보",f"{len(desired):,}개"),
                ("실시간 조건 충족",f"{len(alerts):,}개"),
                ("현재 구간 체결 확인",f"{len(live):,}개"))
    st.subheader(f"🔥 최근 {window}초 실제 체결 포착")
    if live:
        mg264.ranking(f"최근 {window}초 거래대금 상위 · 실제 체결",
                      ((r["name"], r["amount"]/1e8) for r in live),"억",2)
        tab1,tab2=st.tabs(["순간 거래대금 TOP 10","순간 거래량 TOP 10"])
        for tab,field_live in [(tab1,"amount"),(tab2,"volume")]:
            with tab:
                top=sorted(live,key=lambda r:r[field_live],reverse=True)[:10]
                st.dataframe(pd.DataFrame([{"순위":i,"종목":r["name"],"코드":r["code"],
                    "거래대금(억)":round(r["amount"]/1e8,2),"거래량(주)":int(r["volume"]),
                    "거래량 급증(배)":round(r["ratio"],2) if r["ratio"] is not None else None,
                    "등락률(%)":r["pct"]} for i,r in enumerate(top,1)]),hide_index=True,use_container_width=True)
        st.caption("설정 조건 미충족 종목도 실제 수신 데이터가 있으면 TOP 10에 표시됩니다.")
    st.markdown("**설정 조건 충족 종목**")
    if not live: st.caption("실시간 체결 데이터 미수신 또는 집계 대기")
    elif not alerts: st.caption("현재 감지 조건을 충족한 실시간 체결 없음")
    mode=st.session_state.get("_hv_view_mode","자동 전환")
    if alerts:
        # CSS switches the same alert cards to desktop grid; mobile stays one column.
        blocks=[]
        for r in alerts:
            pct=r["pct"]
            color="#c8102e" if pct is not None and pct>0 else "#1759b5" if pct is not None and pct<0 else "#52616b"
            tags=[]
            if r["amount"]>=min_amt*1e8: tags.append("거래대금")
            if r["volume"]>=min_vol: tags.append("거래량")
            if r["ratio"] is not None and r["ratio"]>=min_ratio: tags.append("급증")
            if r["largest"]>=min_block*1e8: tags.append("대량체결")
            tt=r["trade_time"]
            blocks.append(f'<article class="mb-card" style="--accent:{color}"><header>{escape(r["name"])} <small>{r["code"]} · {escape(SECTOR.get(r["code"],"미분류"))}</small></header><div class="mb-money">{r["amount"]/1e8:,.2f}억원</div><div class="mb-meta">{window}초 거래량 {r["volume"]:,.0f}주 · {fmt(r["ratio"],".1f")}배</div><div class="mb-meta">현재가 {r["price"]:,.0f}원 · {fmt(pct,"+.2f")}% · {tt[:2]}:{tt[2:4]}:{tt[4:]}</div><footer>{escape(" · ".join(tags))}</footer></article>')
        cols="1" if mode=="모바일 보기" else "auto-fit"
        st.markdown("""<style>.mb-grid{display:grid;grid-template-columns:repeat("""+cols+""",minmax(min(100%,250px),1fr));gap:10px}
        .mb-card{border:1px solid #dce6e7;border-left:5px solid var(--accent);border-radius:12px;background:#fff;box-shadow:0 2px 8px #153b3512;padding:12px;color:#20313b}
        .mb-card header{font-size:16px;font-weight:850}.mb-card header small{font-size:11px;color:#52616b}
        .mb-money{font-size:26px;font-weight:850;color:var(--accent);margin:5px 0}
        .mb-meta{font-size:13px;color:#435967}.mb-card footer{margin-top:7px;color:#986000;font-size:12px;font-weight:800}</style><div class="mb-grid">"""+''.join(blocks)+"</div>",unsafe_allow_html=True)
        frame=pd.DataFrame([{"종목":r["name"],"코드":r["code"],"등락률(%)":r["pct"],
            "거래대금(억)":round(r["amount"]/1e8,2),"거래량(주)":int(r["volume"]),
            "급증(배)":round(r["ratio"],2) if r["ratio"] is not None else None,
            "최대 체결(억)":round(r["largest"]/1e8,2),"체결강도":r["strength"]} for r in alerts])
        with st.expander("체결 상세 표"):
            st.dataframe(frame,hide_index=True,use_container_width=True)
    st.subheader("⚡ 순간 거래 집중 종목")
    st.caption("약 15초 간격으로 조회한 거래 증가분을 10초 기준으로 환산한 추정값입니다. 실제 최근 10초 체결값과 다릅니다.")
    if movers:
        tab1,tab2,tab3=st.tabs(["순간 거래대금 TOP 15","순간 거래량 TOP 15","거래량 급증률 TOP 15"])
        for tab,field_move in [(tab1,"amount_speed"),(tab2,"volume_speed"),(tab3,"ratio")]:
            with tab:
                selected=sorted((r for r in movers if r[field_move] is not None),
                                key=lambda r:r[field_move],reverse=True)[:15]
                if not selected: st.caption("급증률 비교 자료 수집 중 · 거래대금·거래량 탭은 먼저 확인할 수 있습니다.")
                else:
                    frame=pd.DataFrame([{"순위":i,"종목명":r["name"],
                        "순간 거래대금(억)":round(r["amount_speed"]/1e8,2),
                        "순간 거래량(주)":round(r["volume_speed"]),
                        "거래량 급증률(배)":round(r["ratio"],2) if r["ratio"] is not None else None,
                        "등락률(%)":r["pct"]}
                        for i,r in enumerate(selected,1)])
                    primary={"amount_speed":"순간 거래대금(억)","volume_speed":"순간 거래량(주)","ratio":"거래량 급증률(배)"}[field_move]
                    order=["순위","종목명",primary]+[c for c in frame.columns if c not in ("순위","종목명",primary)]
                    def tint(value):
                        return "color:#c8102e" if pd.notna(value) and value>0 else "color:#1759b5" if pd.notna(value) and value<0 else ""
                    styled=(frame[order].style
                        .map(tint,subset=["등락률(%)"])
                        .set_properties(subset=[primary],**{"color":"#008878","font-weight":"bold"})
                        .format({"순간 거래대금(억)":"{:,.2f}","순간 거래량(주)":"{:,.0f}",
                                 "거래량 급증률(배)":"{:.2f}","등락률(%)":"{:+.2f}"},na_rep="—"))
                    st.dataframe(styled,hide_index=True,use_container_width=True)
                    st.caption("10초 환산 · 급증률 5배 = 이전 평균 거래량의 5배")
                    with st.expander("실제 조회 간 증가량 및 조회 간격"):
                        st.dataframe(pd.DataFrame([{"종목명":r["name"],"증가 거래대금(억)":round(r["delta_amount"]/1e8,2),
                            "증가 거래량(주)":int(r["delta_volume"]),"조회간격(초)":round(r["seconds"],1)}
                            for r in selected]),hide_index=True,use_container_width=True)
    else:
        st.caption("연속 순위 조회가 2회 이상 완료되면 표시됩니다. 장외 및 미수신 데이터는 표시하지 않습니다.")
    st.subheader("🌐 업종 집중도")
    if live:
        sector_rows=pd.DataFrame([{"업종":SECTOR.get(r["code"],"미분류"),"체결대금(억원)":r["amount"]/1e8,
                  "감시종목":1,"포착종목":int(r in alerts)} for r in live])
        grouped=sector_rows.groupby("업종",as_index=False).sum().sort_values("체결대금(억원)",ascending=False)
        grouped["체결대금(억원)"]=grouped["체결대금(억원)"].round(2)
        st.bar_chart(grouped.set_index("업종")["체결대금(억원)"])
        st.dataframe(grouped,hide_index=True,use_container_width=True)
    else: st.caption("실시간 수신 후 집계합니다.")
    st.caption("감시 후보 중 수신된 종목만 합산 · 대표주 매핑 밖은 미분류 · 공식 전종목 업종 수급 아님")
    st.subheader("📊 시장 순위 탐색")
    for label,rows in groups.items():
        with st.expander(label+" TOP "+str(len(rows)),expanded=False):
            out=[]
            for r in rows:
                d=deltas.get(r["code"]) or {}
                out.append({"종목":r["name"],"코드":r["code"],"등락률(%)":r["pct"],
                    "누적 거래량":r["volume"],"누적 거래대금(억)":round(r["amount"]/1e8,2) if r["amount"] is not None else None,
                    "순위 API 거래증가율(%)":r["growth"],
                    "조회간 거래량":d.get("volume"),
                    "조회간 거래대금(억)":round(d["amount"]/1e8,2) if d else None,
                    "조회간격(초)":round(d["seconds"],1) if d else None})
            st.dataframe(pd.DataFrame(out),hide_index=True,use_container_width=True)
    st.caption("조회 간 증가량은 KIS 누적값의 차이이며 실시간 체결값과 구분됩니다. 거래증가율은 KIS 제공 지표입니다.")
    st.subheader("🔎 종목 상세 및 뉴스")
    all_rows={r["code"]:r for rows in groups.values() for r in rows}
    all_rows.update({r["code"]:r for r in alerts})
    if all_rows:
        code=st.selectbox("종목 선택",list(all_rows),format_func=lambda c:all_rows[c]["name"]+" ("+c+")",key="mb_pick")
        name=all_rows[code]["name"]
        a,b=st.columns(2)
        if a.button("Analyze 종목 분석",key="mb_analyze",use_container_width=True): open_analyze(code)
        if b.button("관련 뉴스 조회",key="mb_news",use_container_width=True):
            st.session_state["mb_news_code"]=code
        if st.session_state.get("mb_news_code")==code:
            articles=news(name)
            if articles.empty: st.info("관련 뉴스 미수신")
            else:
                for _,r in articles.iterrows():
                    url=str(r.get("link",""))
                    if url.startswith("https://"):
                        st.link_button(str(r.get("title","기사")),url)
                        st.caption(str(r.get("source",""))+" · "+str(r.get("date","")))
        st.page_link("pages/4_뉴스센터.py",label="실시간 뉴스센터 전체 보기",icon="📰")
        st.caption("뉴스 제목과 체결의 인과관계는 확정하지 않습니다.")

if auto:
    st.fragment(run_every="5s")(render)()
else:
    if st.button("순위 새로고침"): st.rerun()
    render()

