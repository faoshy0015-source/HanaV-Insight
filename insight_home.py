"""Market Insight 2.6 · daily research workspace."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from html import escape
import textwrap
import os
import pandas as pd
import requests
import streamlit as st
import insight_visuals as visuals
from insight_engine import build, archive, measure

now = datetime.now(ZoneInfo("Asia/Seoul"))
end = now.date() - timedelta(days=int(now.hour < 19))
while end.weekday() > 4:
    end -= timedelta(days=1)
db = os.getenv("INSIGHT_DB", "insight26.sqlite3")


def secret(key):
    try:
        return st.secrets.get(key) or os.getenv(key)
    except Exception:
        return os.getenv(key)



def collect(day, _progress):
    from krx_auth import configure_streamlit_krx

    configure_streamlit_krx(st)
    from insight_daily import collect_daily

    from insight_fast import cached_panel
    from pykrx import stock

    return cached_panel(stock, day, _progress, collect_daily)


@st.cache_data(ttl=900, show_spinner=False)
def macro():
    import yfinance as yf

    data = {}
    for label, ticker in [("원/달러", "KRW=X"), ("미 10년물", "^TNX"), ("VIX", "^VIX")]:
        try:
            a = yf.Ticker(ticker).history(period="6mo", timeout=6).Close.dropna()
            if (
                len(a) >= 60
                and (
                    datetime.now(ZoneInfo("Asia/Seoul")).date() - a.index[-1].date()
                ).days
                <= 4
            ):
                data[label] = (
                    a.index[-1].date(),
                    round(a.iloc[-1], 3),
                    round(a.tail(60).rank(pct=True).iloc[-1] * 100),
                )
        except Exception:
            continue
    return data


@st.cache_data(ttl=900, show_spinner=False)
def filings(code):
    from data_sources import get_corp_codes, dart_disclosures

    key = secret("DART_API_KEY")
    master = get_corp_codes(key)
    corp = master.loc[master.code == code, "corp_code"].iloc[0]
    return dart_disclosures(key, corp, days=30)


def counsel(code, r):
    draft = (
        f"{r['name']} ({code})  |  {r.date.date()} 종가 {r.close:,.0f}원\n"
        f"최근 5거래일 등락률 {r.week:+.2f}%, 20일 평균 대비 {r.ma:+.2f}%입니다.\n"
        f"5일 누적 순매수는 외국인 {r.F:+,.1f}억원, 기관 {r.I:+,.1f}억원입니다.\n"
        f"거래대금은 직전 20일 평균의 {r.volume_ratio:.2f}배입니다.\n"
        "최근 공시와 실적 전망, 투자기간 및 손실 감내 범위를 함께 확인해 주세요.\n"
        "자료 KRX · 수급은 향후 수익을 보장하지 않습니다."
    )
    key = "draft26_" + code + str(r.date)
    if secret("OPENAI_API_KEY") and st.button(
        "AI 상담 초안 생성 · 공개 시세만 OpenAI 전송"
    ):
        try:
            ans = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": "Bearer " + secret("OPENAI_API_KEY")},
                json={
                    "model": secret("INSIGHT_MODEL") or "gpt-4.1-mini",
                    "messages": [
                        {
                            "role": "system",
                            "content": "한국어 상담용 5줄 이내. 제공 수치와 기준일만 사용. 추측, 매매권유 금지. 위험요인과 확인질문 포함.",
                        },
                        {"role": "user", "content": draft},
                    ],
                },
                timeout=25,
            )
            ans.raise_for_status()
            st.session_state[key] = ans.json()["choices"][0]["message"]["content"]
        except Exception:
            st.warning("AI 연결 실패 · 기본 초안으로 계속할 수 있습니다.")
    msg = st.text_area(
        "상담 초안 · 외부 제공 전 수치와 사내 심의 기준 확인",
        value=draft,
        key=key,
        height=210,
    )
    st.code(msg, language=None)
    lines = [
        escape(part) for line in msg.splitlines() for part in textwrap.wrap(line, 29)
    ]
    if len(lines) <= 24:
        h = 190 + len(lines) * 52
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="{h}"><rect width="100%" height="100%" fill="#102944"/><text x="60" y="84" fill="#74e6cf" font-size="38">Market Insight · {code}</text>'
        svg += (
            "".join(
                f'<text x="60" y="{165+j*52}" fill="white" font-family="sans-serif" font-size="32">{s}</text>'
                for j, s in enumerate(lines)
            )
            + "</svg>"
        )
        st.download_button(
            "상담 카드 SVG", svg.encode(), code + ".svg", "image/svg+xml"
        )
    html = (
        """<!doctype html><meta charset="utf-8"><style>@page{size:A4;margin:22mm}body{font:17px/2 sans-serif;color:#143250}h1{border-top:6px solid #008778}article{white-space:pre-wrap;overflow-wrap:anywhere}</style><h1>Market Insight · 상담 메모</h1><article>"""
        + escape(msg)
        + "</article>"
    )
    st.download_button(
        "A4 인쇄용 HTML · 브라우저에서 PDF 저장",
        html.encode(),
        code + ".html",
        "text/html",
    )


st.markdown(
    """<div style="background:linear-gradient(112deg,#102944,#11455a);padding:22px 26px;border-radius:18px;color:white">
<small style="color:#71e4ca;letter-spacing:2px">MARKET INSIGHT　 /　 2.6.4</small>
<div style="font-size:26px;font-weight:750;margin:6px 0">오늘의 시장 점검</div>
종가 기준 수급과 업종 흐름을 확인하고 상담을 준비하세요.</div>""",
    unsafe_allow_html=True,
)
st.write("")
for col, (name, path) in zip(
    st.columns(7),
    [
        ("대시보드", "pages/2_시장_대시보드.py"),
        ("실시간", "pages/5_실시간_마켓보드.py"),
        ("뉴스", "pages/4_뉴스센터.py"),
        ("ETF", "etf_finder.py"),
        ("🏛️ 미국 국채", "us_treasury.py"),
        ("🌎 브라질 국채", "br_treasury.py"),
        ("🪙 금 현물", "gold_insight.py"),
    ],
):
    col.page_link(path, label=name)
a, b = st.columns([2, 1], vertical_alignment="bottom")
day = a.date_input("KRX 마감 기준일 · 19시 이후 당일 선택 가능", end, max_value=end)
if b.button("21거래일 분석", type="primary", use_container_width=True):
    with st.spinner("양 시장의 일별 시세와 투자자별 순매수를 확인 중입니다."):
        try:
            bar = st.empty()
            def show_progress(done, total, label):
                bar.progress(done / (total + 2), text=f"{label} · {done}/{total} 시장별 일자 확인")
            bar.progress(0, text="거래일 확인 · 첫 조회 후 이미 받은 자료를 재사용합니다.")
            try:
                panel, notes = collect(day, show_progress)
                bar.progress(0.99, text="종합점수 계산 중")
            finally:
                bar.empty()
            y = build(panel)
            st.session_state.miTrend = panel.pivot(
                index="date", columns="code", values="close"
            ).sort_index()
            st.session_state.mi26 = (day, y, notes, panel.code.nunique())
            try:
                archive(panel, y, db)
            except Exception:
                st.warning("성과 기록 실패 · 서버 저장 경로를 확인하세요.")
        except Exception as exc:
            st.session_state.pop("mi26", None)
            st.error(
                "조회 실패 · 휴장일, KRX 로그인 및 수급 수신 상태 확인 ("
                + type(exc).__name__
                + ")"
            )
st.markdown(visuals.STYLE, unsafe_allow_html=True)
if "mi26" not in st.session_state or st.session_state.mi26[0] != day:
    visuals.intro()
    st.info("기준일을 선택하고 분석을 실행하세요. 휴장일이면 직전 거래일을 지정하세요.")
    st.stop()
_, y, notes, n = st.session_state.mi26
st.caption(
    f"{day} · KRX {n:,}개 중 {len(y):,}개 분석 · 21일 시세·거래대금·수급 불완전 종목 제외 · "
    + " / ".join(notes)
)
if day != end:
    st.warning("과거 기준일입니다. 업종은 현재 분류 기준입니다.")
breadth = (y.day > 0).mean()
sector = (
    y[y.sector != "미분류"]
    .groupby("sector")
    .agg(
        종목수=("close", "size"),
        당일=("day", "mean"),
        주간=("week", "mean"),
        순매수억=("net", "sum"),
        상승비율=("day", lambda s: 100 * (s > 0).mean()),
    )
    .sort_values("순매수억", ascending=False)
)
visuals.summary(y, sector)
mode = st.radio(
    "분석 메뉴",
    ["종합 시그널", "스마트머니", "업종 순환", "보유·상담", "성과 검증", "위험·알림"],
    horizontal=True,
)
labels = {
    "name": "종목",
    "pension": "당일연기금억",
    "score": "점수",
    "sector": "업종",
    "signal": "유형",
    "day": "당일%",
    "week": "5일%",
    "F": "외인5일억",
    "I": "기관5일억",
    "Fdays": "외인연속",
    "Idays": "기관연속",
    "volume_ratio": "대금배수",
    "ratio": "순매수비중%",
    "cap_pct": "시총대비%",
    "close": "종가",
    "ma": "20일선괴리%",
}


def grid(z):
    visuals.stocks(z, "순매수 비중 상위" if mode == "스마트머니" else "종합점수 상위")
    view = z[[k for k in labels if k in z]].rename(columns=labels).round(2)
    st.dataframe(view, use_container_width=True)
    st.download_button(
        "결과 CSV", view.to_csv().encode("utf-8-sig"), f"signal-{day}.csv"
    )


def group_rows(group):
    rows = y.loc[y.sector == group]
    st.subheader(f"{group} · {len(rows):,}종목")
    st.caption("분석 대상 전체 · 최소 점수와 무관합니다. 아래에서 종목을 선택해 상세 분석을 열 수 있습니다.")
    options = {"종합점수":"score", "당일 등락률":"day", "5일 순매수":"net", "거래대금 배수":"volume_ratio"}
    order = st.radio("정렬 기준", list(options), horizontal=True, key="mi62order")
    rows = rows.sort_values(options[order], ascending=False)
    fields = ["name","score","day","week","F","I","net","volume_ratio","signal"]
    view = rows[fields].rename(columns={**labels,"net":"합산5일억"}).round(2)
    st.dataframe(view, use_container_width=True, height=min(420, 40+36*len(rows)),
                 key="mi62members")
    return rows


z = y
if mode == "종합 시그널":
    st.caption(
        "상대 순위 배점 · 5일 순매수비중 25 / 거래대금배수 20 / 추세 20 / 업종 15 / 저PER 10 / 연속성 10 · 미분류 및 PER 누락·적자는 해당 항목 중립. 검증 전 연구용 지표입니다."
    )
    cut = st.slider("최소 점수", 0, 100, 60)
    z = y[y.score >= cut]
    grid(z)
    selected_group = visuals.sectors(sector, "mi62signal")
    if selected_group is not None:
        st.button("선택 해제 · 전체 시그널로 돌아가기", on_click=visuals._choose_group,
                  args=("mi62signal",None))
        z = group_rows(selected_group)
elif mode == "스마트머니":
    tag = st.selectbox("유형", ["전체", "매집 후보", "수급 이탈", "동반 매수"])
    days = st.select_slider("외국인 또는 기관 연속 순매수 일수", [0, 3, 5, 10])
    st.caption(
        "매집 후보는 5일 ±3% 이내 양측 누적 순매수, 이탈은 주가 상승 중 양측 누적 순매도. 동반 매수는 당일 기준입니다."
    )
    z = y[(y.Fdays >= days) | (y.Idays >= days)]
    if tag != "전체":
        z = z[z.dual] if tag == "동반 매수" else z[z.signal == tag]
    grid(z.sort_values("ratio", ascending=False))
elif mode == "업종 순환":
    st.caption(
        "FDR 업종 분류 · 종목 동일가중 수익률 · 외국인+기관 5일 순매수 합계 · 미분류 제외"
    )
    if sector.empty:
        st.warning("업종 자료 미수신")
        st.stop()
    visuals.sectors(sector, "mi62rotation")
    group = st.selectbox("그룹 선택", sector.index, key="mi62rotation")
    if group is None:
        group = sector.index[0]
    z = group_rows(group)
    with st.expander("5일 순매수 상위 10개 업종 · 억원"):
        st.bar_chart(sector.head(10)["순매수억"])
    st.dataframe(sector.round(2), use_container_width=True)
    members = y.index[y.sector == group]
    prices = st.session_state.get("miTrend")
    if prices is not None:
        prices = prices[y.index]
        returns = 100 * (prices / prices.iloc[0] - 1)
        st.line_chart(
            pd.DataFrame(
                {
                    "선택 업종": returns[members].mean(axis=1),
                    "분석 전체": returns.mean(axis=1),
                }
            )
        )
        st.caption("20거래일 누적 등락률(%) · 현재 분석 가능 종목 기준")
    st.download_button("그룹 전체 CSV", z[[k for k in labels if k in z]].rename(columns=labels).to_csv().encode("utf-8-sig"),f"group-{day}.csv")
elif mode == "보유·상담":
    st.caption("현재 세션에서만 보관합니다. 고객명·계좌정보는 입력하지 마세요.")
    book = st.session_state.setdefault("book26", {})
    with st.form("add26"):
        c = st.selectbox(
            "종목코드", y.index, format_func=lambda k: k + " " + str(y.loc[k, "name"])
        )
        cost = st.number_input("매수단가 원", min_value=1, value=10000)
        if st.form_submit_button("추가 또는 수정"):
            book[c] = cost
    if book:
        z = y.loc[y.index.isin(book)].copy()
        missing = set(book) - set(z.index)
        if missing:
            st.warning("자료 부족 · " + ", ".join(sorted(missing)))
        z["수익률%"] = (z.close / z.index.map(book).astype(float) - 1) * 100
        visuals.stocks(z, "보유 종목 중 종합점수 상위")
        st.dataframe(
            z[["name", "close", "수익률%", "signal", "ma"]]
            .rename(columns=labels)
            .round(2)
        )
        if st.button("목록 비우기"):
            book.clear()
            st.rerun()
    else:
        st.caption("목록 없이도 아래에서 상담 종목을 선택할 수 있습니다.")
elif mode == "성과 검증":
    from insight_engine import measure

    threshold = st.slider("기록된 점수 하한", 0, 100, 75)
    st.caption(
        "분석 실행일에 기록한 종가 기준 · 동일 시장 관측 종목 단순평균 대비 초과수익률 · 최대낙폭은 종가 기준 · 비용과 기업행위 미조정. 서버 초기화 시 기록이 사라질 수 있습니다."
    )
    try:
        raw = measure(db, threshold)
    except Exception:
        st.warning("저장된 기록을 열 수 없습니다.")
        st.stop()
    if raw.empty:
        st.info(
            "아직 후속 거래일이 충분하지 않습니다. 새 거래일 자료를 분석하면 성과를 집계합니다."
        )
    else:
        raw["상승"] = raw.수익률.gt(0).where(raw.수익률.notna()).astype(float) * 100
        summary = raw.groupby(["유형", "거래일"]).agg(
            대상=("코드", "size"),
            관측=("수익률", "count"),
            평균수익률=("수익률", "mean"),
            상승률=("상승", "mean"),
            평균초과=("초과", "mean"),
            최대낙폭=("MDD", "min"),
        )
        visuals.performance(raw)
        st.dataframe(summary.round(2))
        st.download_button(
            "개별 기록 CSV", raw.to_csv(index=False).encode("utf-8-sig"), "lab.csv"
        )
    st.stop()
elif mode == "위험·알림":
    st.caption(
        "실험 지표 · 상승 종목 부족도와 20일선 하회율 각 25%, 환율·미 국채금리·VIX 최근 60일 백분위 각 1/6. 값이 높을수록 경계. 투자성과 미검증."
    )
    if day != end:
        st.info("거시지표와 날짜 혼합 방지를 위해 최신 기준일에서만 표시합니다.")
        st.stop()
    m = macro()
    st.dataframe(
        pd.DataFrame.from_dict(
            m, orient="index", columns=["Yahoo 기준일", "값", "백분위"]
        )
    )
    if len(m) != 3:
        st.warning("거시 자료 부족 · 위험도 산출과 전송 중지")
        st.stop()
    risk = round(
        25 * (1 - breadth) + 25 * (y.ma < 0).mean() + sum(v[2] for v in m.values()) / 6
    )
    visuals.risk_meter(risk)
    preview = (
        f"{day} Market Insight · 종가 기준\n위험도 {risk}/100 · 상승 비율 {breadth:.1%}\n관찰 점수 상위 "
        + ", ".join(y.name.head(3))
        + "\nKRX / Yahoo · 연구용"
    )
    st.code(preview)
    bot, chat = secret("RADAR_TELEGRAM_BOT_TOKEN"), secret("RADAR_TELEGRAM_CHAT_ID")
    if not bot or not chat:
        st.caption("텔레그램 연결 설정이 필요합니다.")
    elif st.checkbox("설정된 채팅으로 위 공개 요약 전송 확인") and st.button(
        "텔레그램 1회 보내기"
    ):
        try:
            res = requests.post(
                f"https://api.telegram.org/bot{bot}/sendMessage",
                json={"chat_id": chat, "text": preview},
                timeout=10,
            )
            if not res.json().get("ok"):
                raise ValueError
            st.success("전송 완료")
        except Exception:
            st.error("전송 결과 미확인 · 재시도 전 수신 여부 확인")
    st.stop()

if z.empty:
    st.info("해당 조건의 종목이 없습니다.")
    st.stop()
code = st.selectbox(
    "상세 종목", z.index, format_func=lambda k: k + " " + str(z.loc[k, "name"])
)
if st.button("Analyze 상세 분석"):
    st.session_state["query"] = code
    st.session_state.pop("hanav_sidebar_selected_stock", None)
    st.switch_page("stock_analyze.py")
if mode == "보유·상담":
    if secret("DART_API_KEY"):
        try:
            events = filings(code)
            st.write("현재 기준 최근 30일 공시 · 최대 30건 · 청구 기한은 원문 확인")
            if events.empty:
                st.caption("반환된 공시 없음 · 수신 실패 가능")
            else:
                for _, e in events.head(30).iterrows():
                    flag = any(
                        t in e.report_nm
                        for t in [
                            "합병",
                            "분할",
                            "매수청구",
                            "증자",
                            "배당",
                            "주주총회",
                            "권리락",
                        ]
                    )
                    st.link_button(
                        ("🔔 " if flag else "") + e.rcept_dt + " " + e.report_nm,
                        "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + e.rcept_no,
                    )
        except Exception:
            st.warning("공시 미수신 · DART 원문 별도 확인")
    else:
        st.caption("DART 연결 필요")
    counsel(code, z.loc[code])
