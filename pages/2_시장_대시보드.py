"""Market dashboard for Stock Analyzer — read-only selected-stock pulse.

Coverage: explicitly curated Korean stock basket, never all KRX listings.
Naver public quotes can be delayed; request time is not execution timestamp.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from html import escape
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse
from xml.etree import ElementTree as ET
import re
import math
import os
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
from streamlit.errors import StreamlitPageNotFoundError
from data_sources import SEED, get_kis_access_token
from sector_pulse import get_domestic_sector_pulse, _prices as _shared_sector_prices
from market_insight import render_market_insight, fresh_news
from trading_sidebar import public_market_quote
from market_calendar import render_market_calendar
from trading_sidebar import render_trading_sidebar
render_trading_sidebar()

st.markdown("""<div style="padding:16px 22px;border-radius:13px;background:linear-gradient(110deg,#006b55,#06866d);color:white;margin:0 0 14px;">
<div style="font-size:13px;font-weight:700;opacity:.8;letter-spacing:1px;">STOCK · ETF · MARKET INTELLIGENCE</div>
<div style="font-size:29px;font-weight:850;margin:3px 0 4px;">Market Insight <span style="font-size:16px;font-weight:500;">시장 대시보드</span></div>
<div style="font-size:13px;opacity:.9;">ETF · 주식 · 수급 데이터를 한곳에서 탐색하고 분석합니다.</div></div>""", unsafe_allow_html=True)
def _open_insight_page(path, destination):
    try:
        st.switch_page(path)
    except StreamlitPageNotFoundError:
        st.session_state["_insight_dashboard_destination"] = destination
        try:
            st.switch_page("app.py")
        except StreamlitPageNotFoundError:
            st.session_state.pop("_insight_dashboard_destination", None)
            st.info("통합 메뉴에서 해당 기능을 열어 주세요.")


def _insight_page_link(path, label, key, destination=None):
    try:
        st.page_link(path, label=label, use_container_width=True)
    except StreamlitPageNotFoundError:
        if destination is None:
            return
        if st.button(label, key=key, use_container_width=True):
            _open_insight_page(path, destination)


_insight_links = st.columns(4)
with _insight_links[0]:
    _insight_page_link("etf_finder.py", "📈 ETF Finder 바로가기", "dashboard_etf_link", "etf")
with _insight_links[1]:
    _insight_page_link("stock_analyze.py", "🔎 개별종목 Analyze", "dashboard_analyze_link", "analyze")
with _insight_links[2]:
    _insight_page_link("pages/0_전종목_수급_레이더.py", "📡 전종목 수급 레이더", "dashboard_flow_link")
with _insight_links[3]:
    _insight_page_link("pages/1_수급_전환_검색.py", "🔄 수급전환 검색", "dashboard_reversal_link")
st.caption("시세·뉴스·수급 자료의 기준일과 데이터 출처를 각 영역에서 확인하세요. 확인되지 않은 수치는 표시하지 않습니다.")

# Deliberately small, disclosed sample basket: not market-wide rankings.
SECTORS = {
    "반도체": ("005930", "000660", "042700"),
    "2차전지": ("373220", "006400", "247540", "086520", "051910"),
    "전력기기": ("267260", "298040", "034020"),
    "방산": ("012450", "047810"),
    "조선": ("009540", "010140"),
    "자동차": ("005380", "000270", "012330"),
    "인터넷": ("035420", "035720"),
    "바이오": ("207940", "068270", "196170"),
    "금융": ("105560", "055550", "086790"),
    "미디어·엔터": ("035900", "035760"),
    "게임": ("263750",),
    "화장품": ("090430", "051900", "161890", "192820"),
    "지주·복합": ("028260",),
    "로봇": ("277810", "454910", "108490", "056080", "090360", "058610"),
    "원전·에너지": ("052690", "051600"),
    "건설": ("000720", "006360", "047040"),
    "철강": ("005490", "004020", "001230"),
    "운송·물류": ("003490", "011200", "086280"),
    "음식료": ("097950", "004370", "271560"),
    "통신": ("017670", "030200", "032640"),
    "유통": ("004170", "023530", "139480"),
    "의료기기": ("214150", "041830"),
    "증권": ("006800", "005940", "016360"),
    "보험": ("032830", "000810", "005830"),
}
# Independent sample metadata: the analyzer's small SEED is not a coverage filter.
EXTRA_SEED = {
    "277810": ("레인보우로보틱스", "KOSDAQ"),
    "454910": ("두산로보틱스", "KOSPI"),
    "108490": ("로보티즈", "KOSDAQ"),
    "056080": ("유진로봇", "KOSDAQ"),
    "090360": ("로보스타", "KOSDAQ"),
    "058610": ("에스피지", "KOSDAQ"),
    "052690": ("한전기술", "KOSPI"), "051600": ("한전KPS", "KOSPI"),
    "000720": ("현대건설", "KOSPI"), "006360": ("GS건설", "KOSPI"), "047040": ("대우건설", "KOSPI"),
    "005490": ("POSCO홀딩스", "KOSPI"), "004020": ("현대제철", "KOSPI"), "001230": ("동국홀딩스", "KOSPI"),
    "003490": ("대한항공", "KOSPI"), "011200": ("HMM", "KOSPI"), "086280": ("현대글로비스", "KOSPI"),
    "097950": ("CJ제일제당", "KOSPI"), "004370": ("농심", "KOSPI"), "271560": ("오리온", "KOSPI"),
    "017670": ("SK텔레콤", "KOSPI"), "030200": ("KT", "KOSPI"), "032640": ("LG유플러스", "KOSPI"),
    "004170": ("신세계", "KOSPI"), "023530": ("롯데쇼핑", "KOSPI"), "139480": ("이마트", "KOSPI"),
    "214150": ("클래시스", "KOSDAQ"), "041830": ("인바디", "KOSDAQ"),
    "006800": ("미래에셋증권", "KOSPI"), "005940": ("NH투자증권", "KOSPI"), "016360": ("삼성증권", "KOSPI"),
    "032830": ("삼성생명", "KOSPI"), "000810": ("삼성화재", "KOSPI"), "005830": ("DB손해보험", "KOSPI"),
}
SAMPLE_METADATA = {**SEED, **EXTRA_SEED}
BASKET = {
    code: {"업종":sector, "종목명":SAMPLE_METADATA[code][0], "시장":SAMPLE_METADATA[code][1]}
    for sector, codes in SECTORS.items()
    for code in codes
    if code in SAMPLE_METADATA
}

st.markdown("""
<style>
.stock-market-hero{background:linear-gradient(110deg,#dff1e9,#f7fcfa);
 border:1px solid #cae5d9;border-left:5px solid #008878;border-radius:13px;
 padding:18px 24px;margin:3px 0 15px}
.stock-market-hero h2{margin:0 0 5px!important;color:#155448!important;
 font-size:27px!important;font-weight:800}
.stock-market-hero p{margin:0;color:#58776b;font-size:13px}
.stock-dashboard-hint{border:1px solid #c3e2d3;border-radius:9px;
 background:#ebf7f0;padding:11px 15px;color:#235b48;font-size:14px;
 font-weight:650;margin:12px 0}
.stock-market-brief{border:1px solid #c7e0d4;border-left:5px solid #e87d31;
 background:linear-gradient(110deg,#fffefa 0%,#eef8f2 100%);border-radius:10px;
 padding:12px 16px;margin:18px 0 17px;box-shadow:0 2px 8px rgba(21,84,72,.045)}
.stock-market-brief-title{font-size:15px;font-weight:850;color:#175447;margin-bottom:5px}
.stock-market-brief-title small{font-size:11px;font-weight:500;color:#698077;margin-left:8px}
.stock-market-brief-line{font-size:14px;color:#294b40;line-height:1.7;margin:4px 0}
.stock-market-brief-source{font-size:11px;color:#65796f;margin-top:8px}
.stock-market-newslinks{font-size:11px;color:#57776a;line-height:1.6;margin-top:5px}
.stock-market-newslinks a{color:#087965;text-decoration:underline;text-underline-offset:2px}
</style>
""", unsafe_allow_html=True)


def _now_kst():
    return datetime.now(ZoneInfo("Asia/Seoul")).strftime("%Y-%m-%d %H:%M:%S KST")


def _num(value):
    try:
        return float(str(value).replace(",", "").replace("%", "").strip())
    except (TypeError, ValueError):
        return float("nan")


def _read_naver(codes):
    """Get one or more SERVICE_ITEM quotes, never silently fabricate values."""
    try:
        response = requests.get(
            "https://polling.finance.naver.com/api/realtime",
            params={"query": "SERVICE_ITEM:" + ",".join(codes)},
            headers={"User-Agent": "Mozilla/5.0",
                     "Referer": "https://finance.naver.com/",
                     "Accept": "application/json, text/plain, */*"},
            timeout=(3, 7),
        )
        response.raise_for_status()
        received = {}
        for area in response.json().get("result", {}).get("areas", []):
            for item in area.get("datas", []):
                if isinstance(item, dict):
                    code = str(item.get("cd", "")).strip().zfill(6)
                    if code in codes:
                        received[code] = item
        return received
    except (requests.RequestException, ValueError, TypeError, KeyError):
        return {}


@st.cache_data(ttl=120, show_spinner=False)
def _market_quotes():
    codes = list(BASKET)
    details = {}
    groups = [codes[i:i + 6] for i in range(0, len(codes), 6)]
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(_read_naver, part) for part in groups]
        for future in as_completed(futures):
            details.update(future.result())

    # Bounded recovery when the provider ignores part of a bulk request.
    missing = [code for code in codes if code not in details]
    if missing:
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(_read_naver, [code]) for code in missing[:16]]
            for future in as_completed(futures):
                details.update(future.result())

    rows = []
    for code, info in BASKET.items():
        q = details.get(code)
        if q is None:
            continue
        price = _num(q.get("nv"))
        change = _num(q.get("cr"))
        if pd.isna(price) or pd.isna(change) or price <= 0 or abs(change) > 100:
            continue
        sign = str(q.get("rf", ""))
        if sign in ("4", "5"):
            change = -abs(change)
        elif sign in ("1", "2"):
            change = abs(change)
        rows.append({
            "종목명": info["종목명"], "종목코드": code,
            "시장": info["시장"], "업종": info["업종"],
            "현재가(원)": int(round(price)),
            "등락률(%)": round(change, 2),
        })
    return pd.DataFrame(rows), _now_kst()



def _tile_color(value):
    value = float(value)
    if value > 0:
        return "#056744" if value >= 3 else "#11805b" if value >= 1 else "#259976"
    if value < 0:
        return "#a12b40" if value <= -3 else "#be3b50" if value <= -1 else "#ce6070"
    return "#738787"


def _go_analyze(code):
    # The Analyze page reads this session value as its initial sidebar query.
    st.session_state["query"] = str(code)
    _open_insight_page("stock_analyze.py", "analyze")



# Market-wide rank endpoint: at most 30 rows, no per-stock quote requests.
# KIS v1_국내주식-088, FHPST01700000. Price class 1 = previous close.
_RISE_MARKETS = {"전체": "0000", "KOSPI": "0001", "KOSDAQ": "1001"}


def _rank_setting(name):
    try:
        value = st.secrets.get(name, "")
        if isinstance(value, str) and value.strip():
            return value.strip()
    except Exception:
        pass
    return os.getenv(name, "").strip()


@st.cache_data(ttl=72000, show_spinner=False, max_entries=4)
def _rank_access_token(key, secret):
    access = get_kis_access_token(key, secret)
    if not access:
        raise ValueError("KIS token unavailable")
    return access


def _parse_rising_rank(output):
    if not isinstance(output, list):
        raise ValueError("unexpected ranking response")
    by_code = {}
    for item in output:
        if not isinstance(item, dict):
            continue
        code = str(item.get("stck_shrn_iscd") or "").strip().upper()
        name = str(item.get("hts_kor_isnm") or "").strip()
        pct = _num(item.get("prdy_ctrt"))
        price = _num(item.get("stck_prpr"))
        volume = _num(item.get("acml_vol"))
        # Short codes may be alphanumeric; exclude Q-prefixed ETN.
        if not re.fullmatch(r"[0-9A-Z]{6}", code) or code.startswith("Q") or not name:
            continue
        if not math.isfinite(pct) or pct <= 0 or not math.isfinite(price) or price <= 0:
            continue
        # Reject sign conflicts instead of converting a loss into a gain.
        if str(item.get("prdy_vrss_sign") or "") in ("3", "4", "5"):
            continue
        by_code.setdefault(code, {
            "종목코드": code, "종목명": name, "등락률(%)": pct,
            "현재가(원)": int(price),
            "누적 거래량(주)": int(volume) if math.isfinite(volume) and volume >= 0 else None,
        })
    rows = sorted(by_code.values(), key=lambda row: -row["등락률(%)"])[:30]
    for i, row in enumerate(rows, 1):
        row["순위"] = i
    return rows


@st.cache_data(ttl=120, show_spinner=False, max_entries=12)
def _market_rising_rank(scope, key, secret):
    # Keep error results cached too, to avoid repeated requests during reruns.
    try:
        try:
            access = _rank_access_token(key, secret)
        except ValueError:
            return [], _now_kst(), "KIS 인증 실패 · API 설정 확인"
        response = requests.get(
            "https://openapi.koreainvestment.com:9443/uapi/domestic-stock/v1/ranking/fluctuation",
            headers={"authorization": "Bearer " + access, "appkey": key,
                     "appsecret": secret, "tr_id": "FHPST01700000",
                     "custtype": "P", "content-type": "application/json; charset=utf-8"},
            params={"FID_COND_MRKT_DIV_CODE": "J", "FID_COND_SCR_DIV_CODE": "20170",
                    "FID_INPUT_ISCD": _RISE_MARKETS[scope],
                    "FID_RANK_SORT_CLS_CODE": "0", "FID_INPUT_CNT_1": "0",
                    "FID_PRC_CLS_CODE": "1", "FID_INPUT_PRICE_1": "",
                    "FID_INPUT_PRICE_2": "", "FID_VOL_CNT": "",
                    "FID_TRGT_CLS_CODE": "0", "FID_TRGT_EXLS_CLS_CODE": "0000001100",
                    "FID_DIV_CLS_CODE": "0", "FID_RSFL_RATE1": "", "FID_RSFL_RATE2": ""},
            timeout=(3, 6),
        )
        if response.status_code != 200:
            return [], _now_kst(), f"KIS 순위 조회 HTTP {response.status_code}"
        payload = response.json()
        if str(payload.get("rt_cd")) != "0":
            msg = re.sub(r"[^A-Za-z0-9_-]", "", str(payload.get("msg_cd", "")))[:24]
            return [], _now_kst(), "KIS 순위 조회 실패" + (f" ({msg})" if msg else "")
        rows = _parse_rising_rank(payload.get("output"))
        if payload.get("output") and not rows:
            return [], _now_kst(), "상승 종목을 확인하지 못했습니다. API 응답 또는 장 상태 확인"
        return rows, _now_kst(), ""
    except (requests.RequestException, ValueError, TypeError, KeyError, AttributeError):
        return [], _now_kst(), "KIS 순위 시세 연결 또는 응답 오류"


def _render_market_rising_rank(scope):
    st.markdown("### 🔥 상승률 TOP 30")
    st.caption(f"{'코스피 + 코스닥' if scope == '전체' else scope} · 전일 종가 대비 상승률순 · KIS KRX 주식 순위 (ETF·ETN 제외 요청)")
    key, secret = _rank_setting("KIS_APP_KEY"), _rank_setting("KIS_APP_SECRET")
    if not key or not secret:
        st.caption("KIS API 설정이 필요합니다. 기존 대시보드와 ETF 히트맵은 계속 표시됩니다.")
        return
    rows, fetched, error = _market_rising_rank(scope, key, secret)
    if error:
        st.caption(error + " · 순위만 미표시, 나머지 대시보드는 유지됩니다.")
        return
    st.caption(f"조회 {fetched} · {len(rows)}개 상승 종목 · 2분 캐시 · 장 종료/휴장 시 최근 제공 시세")
    if not rows:
        st.caption("조회된 상승 종목이 없습니다.")
        return
    st.caption("종목 행을 선택하면 Analyze 상세 분석으로 이동합니다.")
    frame = pd.DataFrame(rows)
    version = st.session_state.get("dashboard_rise_rank_version", 0)
    for col, offset in zip(st.columns(3, gap="small"), (0, 10, 20)):
        with col:
            part = frame.iloc[offset:offset + 10].reset_index(drop=True)
            if part.empty:
                continue
            st.markdown(f"**{offset+1}~{offset+len(part)}위**")
            # Keep both the name and change visible even in narrow dashboard columns.
            # Combining rank and name removes one column; fixed pixel widths avoid
            # Streamlit's 200px medium name column hiding the return at 258px.
            view = pd.DataFrame({
                "순위 · 종목명": [f"{int(rank):02d}  {name}" for rank, name in
                               zip(part["순위"], part["종목명"])],
                "상승률": part["등락률(%)"],
            })
            def rank_style(row):
                top = int(part.iloc[row.name]["순위"]) <= 3
                return ["background-color:#fff3dd;font-weight:700" if top else "",
                        "color:#d93636;font-weight:700"]
            styled = view.style.apply(rank_style, axis=1).format({"상승률": "+{:.2f}%"})
            # Bind selection to this exact ordered set; a cache refresh must not
            # reinterpret a click on a now-reordered row as a different stock.
            order_id = "_".join(part["종목코드"].astype(str))
            selected = st.dataframe(
                styled, hide_index=True, use_container_width=True,
                height=35 * len(part) + 40,
                column_config={"순위 · 종목명": st.column_config.TextColumn(width=126),
                               "상승률": st.column_config.NumberColumn(format="%+.2f%%", width=74)},
                key=f"dashboard_rise_{scope}_{offset}_{version}_{order_id}",
                on_select="rerun", selection_mode="single-row",
            )
            try:
                picked = selected["selection"]["rows"]
            except (TypeError, KeyError, AttributeError):
                picked = []
            if picked and 0 <= picked[0] < len(part):
                code = str(part.iloc[picked[0]]["종목코드"])
                st.session_state["dashboard_rise_rank_version"] = version + 1
                _go_analyze(code)
    with st.expander("상승률 TOP 30 · 현재가 및 거래량 보기", expanded=False):
        st.dataframe(
            frame[["순위", "종목명", "종목코드", "등락률(%)", "현재가(원)", "누적 거래량(주)"]],
            hide_index=True, use_container_width=True, height=390,
            column_config={"등락률(%)": st.column_config.NumberColumn(format="%+.2f%%"),
                           "현재가(원)": st.column_config.NumberColumn(format="%d"),
                           "누적 거래량(주)": st.column_config.NumberColumn(format="%d")},
        )
        st.caption("순위 API는 거래대금 항목을 제공하지 않아 누적 거래량만 표시합니다.")


def _render_ranked(frame, title, positive=True):
    st.markdown("#### " + title)
    ordered = frame.sort_values("등락률(%)", ascending=not positive).head(6)
    if ordered.empty:
        st.caption("조건에 해당하는 종목이 없습니다.")
    for _, row in ordered.iterrows():
        name, code = str(row["종목명"]), str(row["종목코드"])
        change = float(row["등락률(%)"])
        first, second = st.columns([4.2, 1.1], vertical_alignment="center")
        first.markdown(
            f"**{escape(name)}** · {escape(code)} "
            f"　{'🟢' if change >= 0 else '🔴'} **{change:+.2f}%**"
        )
        if second.button("🔎 분석", key=f"rank_{'up' if positive else 'down'}_{code}",
                         use_container_width=True):
            _go_analyze(code)


st.markdown(
    '<div class="stock-market-hero"><h2>📊 STOCK MARKET PULSE</h2>'
    '<p>국내 주식 시장 흐름 → 관심 업종 탐색 → 개별 종목 상세 분석</p></div>',
    unsafe_allow_html=True,
)

c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
with c1:
    scope = st.radio("시장", ["전체", "KOSPI", "KOSDAQ"],
                     horizontal=True, key="stock_dashboard_market")
with c2:
    if st.button("🔄 최신 시세 새로고침", use_container_width=True,
                 key="stock_dashboard_refresh"):
        _market_quotes.clear()
        _market_rising_rank.clear()
        public_market_quote.clear()
        fresh_news.clear()
        _shared_sector_prices.clear()
        st.rerun()

with st.expander("🗺️ 종목 마켓 히트맵", expanded=False):
    if st.checkbox("마켓 히트맵 표시", key="dashboard_market_map_enabled"):
        from market_map import render_market_map
        render_market_map("dashboard_map", compact=True)

with st.spinner("주요 종목의 최신 시세 조회 중..."):
    quotes, fetched_at = _market_quotes()

st.caption(
    f"조회 요청 완료: {fetched_at} · 네이버 금융 공개 시세(지연 가능) · "
    f"주요 종목 {len(BASKET)}개 중 {len(quotes)}개 시세 확인 · 2분 캐시"
)
st.caption(
    "아래 대표주 지표와 대표주 히트맵은 표본 비교이며 공식 업종지수가 아닙니다. 별도 상승률 TOP 30은 KIS 순위 기준입니다. "
    "조회 시각은 실제 체결시각이 아니고, 휴장·장 종료 시 마지막 제공 시세가 표시될 수 있습니다."
)
if quotes.empty:
    st.warning("시세 제공처에서 종목 가격을 확인하지 못했습니다. "
               "잠시 후 새로고침하거나 제공처 연결 상태를 확인하세요.")
    st.stop()

if scope != "전체":
    quotes = quotes.loc[quotes["시장"] == scope].copy()
if quotes.empty:
    st.warning("선택한 시장에서 조회된 종목이 없습니다.")
    st.stop()

count_up = int((quotes["등락률(%)"] > 0).sum())
count_down = int((quotes["등락률(%)"] < 0).sum())
sector = (quotes.groupby("업종", as_index=False)
          .agg(평균등락률=("등락률(%)", "mean"), 종목수=("종목코드", "nunique")))
sector["평균등락률"] = sector["평균등락률"].round(2)
sector = sector.sort_values("평균등락률", ascending=False).reset_index(drop=True)
expected_by_sector = {}
for info in BASKET.values():
    if scope == "전체" or info["시장"] == scope:
        name = info["업종"]
        expected_by_sector[name] = expected_by_sector.get(name, 0) + 1
observed_by_sector = dict(zip(sector["업종"], sector["종목수"]))
coverage_gaps = [
    f"{name} ({observed_by_sector.get(name, 0)}/{total})"
    for name, total in expected_by_sector.items()
    if observed_by_sector.get(name, 0) < total
]
st.caption(f"대표주 업종 시세 확인: {len(observed_by_sector)}/{len(expected_by_sector)}개 업종")
if coverage_gaps:
    st.warning("대표주 시세 일부 또는 전체 미확인: " + " · ".join(coverage_gaps))


m1, m2, m3, m4 = st.columns(4)
m1.metric("상승 종목", f"{count_up}개")
m2.metric("하락 종목", f"{count_down}개")
m3.metric("대표주 기준 최강세", str(sector.iloc[0]["업종"]),
          f'{float(sector.iloc[0]["평균등락률"]):+.2f}%')
m4.metric("시세 확인 종목", f"{len(quotes)}개")

from mobile_summary import cards as mobile_cards
mobile_cards(sector, "대표주 표본 강세 업종", "업종",
             [("평균등락률","평균 등락률 (%)"),("종목수","확인 종목 수")], sector_quotes=quotes)

# Independent three-minute refresh for the market insight card.
render_market_insight(scope, _market_quotes)

_render_market_rising_rank(scope)

st.subheader("🌐 ETF 업종 모멘텀 · 전체 테마 자동 반영")
st.caption(
    "ETF Finder와 동일한 국내 ETF 분류 DB·동일한 시세 기준을 사용합니다. "
    "기존의 제한된 대표주 목록과 별도로, 등록된 전체 테마를 자동 점검합니다. "
    "업종지수 또는 KRX 전체 업종의 수익률은 아닙니다."
)
etf_pulse = get_domestic_sector_pulse()
etf_sector_all = etf_pulse["summary"]
etf_sector_live = etf_sector_all.loc[
    etf_sector_all["시세확인 ETF"].gt(0)
].sort_values("등락률(%)", ascending=False).reset_index(drop=True)
etf_sector_missing = etf_sector_all.loc[
    etf_sector_all["시세확인 ETF"].eq(0)
].copy()
st.caption(
    f"등록된 ETF 분류 {len(etf_sector_all)}개 · "
    f"시세 확인 {len(etf_sector_live)}개 · "
    f"확인 불가/ETF 없는 분류 {len(etf_sector_missing)}개 · "
    + etf_pulse["source"]
)
if not etf_sector_missing.empty:
    with st.expander(
        f"⚠️ 시세 확인 불가 또는 ETF 미등록 분류 {len(etf_sector_missing)}개",
        expanded=False,
    ):
        st.caption("이 목록의 업종을 0%로 처리하지 않으며, 실제 상승·하락 판단에서 제외합니다.")
        st.dataframe(etf_sector_missing[["업종","ETF수","상태"]],
                     hide_index=True,use_container_width=True)

if not etf_sector_live.empty:
    eb1,eb2,eb3 = st.columns(3)
    eb1.metric("ETF 기준 최강세", str(etf_sector_live.iloc[0]["업종"]),
               f'{float(etf_sector_live.iloc[0]["등락률(%)"]):+.2f}%')
    eb2.metric("상승 분류", f'{int((etf_sector_live["등락률(%)"]>0).sum())}개')
    eb3.metric("하락 분류", f'{int((etf_sector_live["등락률(%)"]<0).sum())}개')
    etf_valid_names = set(etf_sector_live["업종"].astype(str))
    etf_active_key = "dashboard_etf_active_theme"
    etf_active = st.session_state.get(etf_active_key)
    if etf_active not in etf_valid_names:
        etf_active = None
        st.session_state.pop(etf_active_key, None)
    if etf_active is None:
        st.markdown(
            '<div class="stock-dashboard-hint">👇 <b>ETF 업종 네모칸을 클릭하세요!</b> '
            '선택한 업종의 실제 시세 확인 ETF 상위 5개를 보여드립니다.</div>',
            unsafe_allow_html=True,
        )
        ef = go.Figure(go.Treemap(
            ids=["etfpulse/"+str(x) for x in etf_sector_live["업종"]],
            labels=etf_sector_live["업종"].astype(str).tolist(),
            parents=[""]*len(etf_sector_live),
            values=(etf_sector_live["등락률(%)"].abs()+.30).tolist(),
            text=[f"{name} ▶<br>{float(pct):+.2f}%"
                  for name,pct in zip(etf_sector_live["업종"],etf_sector_live["등락률(%)"])],
            textinfo="text",
            customdata=etf_sector_live[["등락률(%)","시세확인 ETF"]].to_numpy(),
            hovertemplate="%{label}<br>ETF 평균 %{customdata[0]:+.2f}%"
                          "<br>시세 확인 ETF %{customdata[1]}개"
                          "<br>클릭: ETF TOP 5<extra></extra>",
            marker=dict(colors=[_tile_color(x) for x in etf_sector_live["등락률(%)"]],
                        line=dict(color="#f4f8f7",width=3)),
            tiling=dict(packing="squarify",pad=3),
            pathbar=dict(visible=False),maxdepth=1,sort=False,
        ))
        ef.update_layout(margin=dict(l=0,r=0,t=1,b=0),height=410,
                         paper_bgcolor="rgba(0,0,0,0)")
        etf_click = st.plotly_chart(
            ef,use_container_width=True,config={"displayModeBar":False},
            key="stock_dashboard_etf_sector_heatmap",on_select="rerun",
            selection_mode="points"
        )
        try:
            ef_points = etf_click["selection"]["points"]
        except (KeyError,TypeError,AttributeError):
            ef_points = []
        if ef_points:
            q = ef_points[0]
            sid = str(q.get("id") or "")
            label = sid[len("etfpulse/"):] if sid.startswith("etfpulse/") else str(q.get("label") or "")
            if label in etf_valid_names:
                st.session_state[etf_active_key] = label
                st.rerun()
    else:
        tx,back = st.columns([4,1],vertical_alignment="center")
        with tx:
            st.markdown(f"#### 🔎 {escape(etf_active)} · ETF 등락률 TOP 5")
        with back:
            if st.button("← 전체 업종",key="dashboard_etf_sector_back",
                         use_container_width=True):
                st.session_state.pop(etf_active_key,None)
                st.rerun()
        etf_rows = etf_pulse["instruments"]
        if not etf_rows.empty:
            etf_rows = (
                etf_rows.loc[etf_rows["업종"].eq(etf_active)]
                .dropna(subset=["등락률(%)"])
                .sort_values("등락률(%)",ascending=False).head(5)
            )
            st.dataframe(
                etf_rows[["대표 ETF","티커","현재가(원)","등락률(%)"]],
                hide_index=True,use_container_width=True,
                column_config={
                    "현재가(원)":st.column_config.NumberColumn(format="%.0f"),
                    "등락률(%)":st.column_config.NumberColumn(format="%+.2f")
                }
            )
            _insight_page_link("etf_finder.py", "📈 ETF Finder에서 상세 분석", "dashboard_etf_detail", "etf")
else:
    st.warning(
        "ETF 업종 분류 또는 시세가 확인되지 않아 ETF 히트맵을 표시하지 않습니다. "
        "DB 연결/시세 제공처를 확인하세요. 기존 대표주 표본 히트맵은 아래에 유지됩니다."
    )

st.divider()
st.subheader("🟩 대표주 표본 업종 모멘텀 히트맵")
st.caption(
    "ETF Finder의 ETF 업종 등락률과는 다른 지표입니다. "
    "이곳은 대표주 표본의 업종별 등락률 단순평균 · 녹색 상승 / 빨간색 하락 · "
    "타일 면적은 등락폭 반영(최소 면적 보정) · 공식 업종지수 아님"
)

selection_key = "stock_dashboard_clicked_sector"
selection_version_key = "stock_dashboard_heatmap_version"
sector_names = set(sector["업종"].astype(str))
selected_sector = st.session_state.get(selection_key)
if selected_sector not in sector_names:
    selected_sector = None
    st.session_state.pop(selection_key, None)

if selected_sector is None:
    st.markdown(
        '<div class="stock-dashboard-hint">'
        '👇 <b>업종 네모칸을 클릭하세요!</b> '
        '클릭한 업종의 <b>종목 등락률 TOP 5</b>를 보여드립니다.'
        '</div>',
        unsafe_allow_html=True,
    )
    # Plotly's default treemap click only zooms one large tile.
    # Instead, use Streamlit's hierarchical chart click event to render
    # a separately controlled rank view. Never rely on Plotly's zoom state.
    fig = go.Figure(go.Treemap(
        ids=["industry/" + str(name) for name in sector["업종"]],
        labels=sector["업종"].tolist(),
        parents=[""] * len(sector),
        values=(sector["평균등락률"].abs() + .35).tolist(),
        text=[f"{name} ▶<br>{float(pct):+.2f}%"
              for name, pct in zip(sector["업종"], sector["평균등락률"])],
        textinfo="text",
        textfont=dict(color="white", size=16),
        customdata=sector[["평균등락률", "종목수"]].to_numpy(),
        hovertemplate="%{label}<br>평균 등락률 %{customdata[0]:+.2f}%"
                      "<br>확인된 종목 %{customdata[1]}개"
                      "<br>클릭: 종목 등락률 TOP 5<extra></extra>",
        marker=dict(colors=[_tile_color(x) for x in sector["평균등락률"]],
                    line=dict(color="#f4f8f7", width=3)),
        tiling=dict(packing="squarify", pad=3),
        pathbar=dict(visible=False),
        maxdepth=1,
        sort=False,
    ))
    fig.update_layout(
        margin=dict(l=0, r=0, t=1, b=0), height=405,
        paper_bgcolor="rgba(0,0,0,0)",
    )
    selection = st.plotly_chart(
        fig, use_container_width=True,
        config={"displayModeBar": False},
        key=f"stock_sector_heatmap_{scope}_{st.session_state.get(selection_version_key, 0)}",
        on_select="rerun",
        selection_mode="points",
    )
    try:
        points = selection["selection"]["points"]
    except (TypeError, KeyError, AttributeError):
        points = []
    if points:
        hit = points[0]
        hit_id = str(hit.get("id") or "")
        hit_label = str(hit.get("label") or "")
        clicked_sector = (hit_id[len("industry/"):]
                          if hit_id.startswith("industry/") else hit_label)
        if clicked_sector in sector_names:
            st.session_state[selection_key] = clicked_sector
            st.session_state["stock_dashboard_sector"] = clicked_sector
            st.rerun()
else:
    title, back = st.columns([4, 1], vertical_alignment="center")
    with title:
        avg = float(sector.loc[
            sector["업종"] == selected_sector, "평균등락률"
        ].iloc[0])
        st.markdown(f"#### 🔎 {escape(selected_sector)} · 종목 등락률 TOP 5")
        st.caption(f"업종 표본 평균 {avg:+.2f}% · 조회된 종목 중 등락률 높은 순")
    with back:
        if st.button("← 전체 업종으로", use_container_width=True,
                     key="stock_heatmap_back"):
            st.session_state.pop(selection_key, None)
            st.session_state[selection_version_key] = (
                st.session_state.get(selection_version_key, 0) + 1
            )
            st.rerun()

    leaders = (quotes.loc[quotes["업종"] == selected_sector]
               .sort_values("등락률(%)", ascending=False).head(5))
    if leaders.empty:
        st.warning("선택 업종에서 확인된 종목 시세가 없습니다.")
    else:
        # Streamlit buttons provide a reliable direct route to Analyze.
        # Display a maximum of three cards per row for mobile readability.
        for offset in range(0, len(leaders), 3):
            group = leaders.iloc[offset:offset + 3]
            columns = st.columns(3, gap="small")
            for i, (_, item) in enumerate(group.iterrows(), start=offset + 1):
                name = str(item["종목명"])
                code = str(item["종목코드"])
                price = int(item["현재가(원)"])
                pct = float(item["등락률(%)"])
                color = _tile_color(pct)
                with columns[(i - 1) % 3]:
                    st.markdown(
                        '<div style="background:' + color + ';color:white;'
                        'padding:13px;border-radius:9px;height:143px;'
                        'display:flex;flex-direction:column;justify-content:space-between;'
                        'box-sizing:border-box;">'
                        '<div style="font-size:12px;opacity:.90;">'
                        + str(i) + '위 · ' + escape(code) + '</div>'
                        '<div style="font-size:17px;font-weight:750;line-height:1.3;">'
                        + escape(name) + '</div>'
                        '<div style="font-size:20px;font-weight:800;">'
                        + f"{pct:+.2f}%" + '</div></div>',
                        unsafe_allow_html=True,
                    )
                    st.caption(f"현재가 {price:,}원 · 지연 시세 가능")
                    if st.button(
                        "🔎 Analyze 상세 분석",
                        key=f"stock_sector_analyze_{code}",
                        use_container_width=True,
                    ):
                        _go_analyze(code)
        st.caption(
            f"상위 종목은 {len(BASKET)}개 대표주 표본에서 해당 업종으로 분류된 "
            "조회 성공 종목만 비교한 결과입니다. 전종목 순위가 아닙니다."
        )

st.markdown('<div class="stock-dashboard-hint">🔎 관심 업종을 선택해 '
            '종목별 등락률을 비교하거나, 아래 종목의 <b>분석</b> 버튼으로 '
            '기존 Analyze 화면에 바로 이동하세요.</div>',
            unsafe_allow_html=True)
chosen_sector = st.selectbox(
    "업종 선택 · 관련 종목 확인", sector["업종"].tolist(),
    key="stock_dashboard_sector"
)
if st.button(
    "📊 선택 업종의 종목 TOP 5 카드 보기",
    key="stock_dashboard_sector_open",
    use_container_width=True,
):
    st.session_state[selection_key] = chosen_sector
    st.rerun()

members = quotes.loc[quotes["업종"] == chosen_sector].sort_values(
    "등락률(%)", ascending=False
)
st.dataframe(
    members[["종목명", "종목코드", "시장", "현재가(원)", "등락률(%)"]],
    hide_index=True, use_container_width=True, height=min(350, 37 * len(members) + 45),
    column_config={
        "현재가(원)": st.column_config.NumberColumn(format="%d"),
        "등락률(%)": st.column_config.NumberColumn(format="%+.2f")
    },
)
selected_code = st.selectbox(
    "상세 분석할 종목", members["종목코드"].tolist(),
    format_func=lambda code: f"{BASKET[code]['종목명']} ({code})",
    key="stock_dashboard_analyze_code"
)
if st.button("🔎 선택 종목 Analyze 상세분석", type="primary",
             use_container_width=True):
    _go_analyze(selected_code)

st.divider()
left, right = st.columns(2)
with left:
    _render_ranked(quotes.loc[quotes["등락률(%)"] > 0], "📈 강세 종목 TOP 6", True)
with right:
    _render_ranked(quotes.loc[quotes["등락률(%)"] < 0], "📉 약세 종목 TOP 6", False)

with st.expander("📋 전체 모니터링 종목 보기", expanded=False):
    st.dataframe(
        quotes.sort_values("등락률(%)", ascending=False),
        hide_index=True, use_container_width=True, height=430,
        column_config={
            "현재가(원)": st.column_config.NumberColumn(format="%d"),
            "등락률(%)": st.column_config.NumberColumn(format="%+.2f")
        },
    )
# Market-wide calendar is independent of the selected stock's analysis view.
render_market_calendar(
    selected_code=str(selected_code),
    selected_name=str(BASKET.get(selected_code, {}).get("종목명", "")),
)

st.caption("CREATED BY K.H.AHN · 시장 대시보드는 투자 참고용이며, "
           "개별 종목 분석과 매매 판단은 별도로 검토해야 합니다.")
