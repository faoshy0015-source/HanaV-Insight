"""Market Insight: combined ETF Finder and Stock Analyzer Streamlit entrypoint."""
from __future__ import annotations
import hmac
import os
import streamlit as st

st.set_page_config(page_title="Market Insight",page_icon="📊",layout="wide",
                   initial_sidebar_state="auto")

# Register routes on EVERY run, including unauthenticated sessions.
# Otherwise st.stop() on the login screen prevents Streamlit from knowing
# /analyze, /etf, etc., and causes "Page not found" after a deployment.
pages=[
    st.Page("insight_home.py",title="Market Insight 2.7",icon="🏠",default=True),
    st.Page("pages/2_시장_대시보드.py",title="시장 대시보드",icon="📊",url_path="dashboard"),
    st.Page("market_map.py",title="Market Map",icon="🗺️",url_path="market-map"),
    st.Page("pages/5_실시간_마켓보드.py",title="실시간 마켓보드",icon="⚡",url_path="market-board"),
    st.Page("pages/4_뉴스센터.py",title="실시간 뉴스센터",icon="📰",url_path="news-center"),
    st.Page("etf_finder.py",title="ETF Finder",icon="📈",url_path="etf"),
    st.Page("stock_analyze.py",title="Analyze",icon="🔎",url_path="analyze"),
    st.Page("pages/0_전종목_수급_레이더.py",title="전종목 수급 레이더",icon="📡",url_path="flow-radar"),
    st.Page("pages/1_수급_전환_검색.py",title="수급전환 검색",icon="🔄",url_path="flow-reversal"),
    st.Page("pages/3_선물_시그널_레이더.py",title="선물 시그널 레이더",icon="🚨",url_path="futures-radar"),
    st.Page("us_treasury.py",title="미국 국채",icon="🏛️",url_path="us-treasury"),
    st.Page("br_treasury.py",title="브라질 국채",icon="🌎",url_path="br-treasury"),
    st.Page("gold_insight.py",title="금 현물",url_path="gold"),
]
page=st.navigation(pages,position="hidden")

st.markdown("""
<style>
/* The native Streamlit page links share one gold-bar icon across layouts. */
a:is([href$="/gold"],[href="gold"],[href$="/gold/"])::before {
    content:""; display:inline-block; width:1.35rem; height:1.2rem;
    flex:0 0 1.35rem; vertical-align:middle; margin-right:3px;
    background:center / contain no-repeat url("data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20viewBox%3D%220%200%2032%2026%22%3E%3Cdefs%3E%3Cg%20id%3D%22b%22%20stroke-linejoin%3D%22round%22%3E%3Cpath%20d%3D%22M1%2011%203%204%207%201h11l2%207-5%203Z%22%20fill%3D%22%23ffb600%22%20stroke%3D%22%23935000%22%2F%3E%3Cpath%20d%3D%22M3%204%207%201h11l-5%203Z%22%20fill%3D%22%23fff49a%22%2F%3E%3Cpath%20d%3D%22M13%204l5-3%202%207-5%203Z%22%20fill%3D%22%23cd7200%22%2F%3E%3Cpath%20d%3D%22M2%2010l1.5-5h9l1.4%205Z%22%20fill%3D%22%23ffcf35%22%2F%3E%3Cpath%20d%3D%22M4%205h4l-3%205H3Z%22%20fill%3D%22%23ffeb89%22%2F%3E%3C%2Fg%3E%3C%2Fdefs%3E%3Cuse%20href%3D%22%23b%22%20x%3D%226%22%20y%3D%221%22%2F%3E%3Cuse%20href%3D%22%23b%22%20x%3D%2211%22%20y%3D%2212%22%2F%3E%3Cuse%20href%3D%22%23b%22%20x%3D%220%22%20y%3D%2214%22%2F%3E%3C%2Fsvg%3E");
}

@import url('https://cdn.jsdelivr.net/gh/innks/NanumSquareRound@master/nanumsquareround.css');
.stApp,.stApp button,.stApp input,.stApp [data-testid="stMarkdownContainer"]{
 font-family:'NanumSquareRound','Malgun Gothic',sans-serif!important}
.stApp section[data-testid="stSidebar"]{
 background:linear-gradient(165deg,#004f40 0%,#003b33 100%)!important;
 border-right:1px solid #137663!important}
.stApp section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a,
.stApp section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a span,
.stApp section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a p{
 color:#ffffff!important}
.stApp section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a[aria-current="page"]{
 background:#008b70!important;border-radius:9px}
.stApp section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a:hover{
 background:#106b59!important;border-radius:9px}
.stApp section[data-testid="stSidebar"] h1,
.stApp section[data-testid="stSidebar"] h2,
.stApp section[data-testid="stSidebar"] h3,
.stApp section[data-testid="stSidebar"] p,
.stApp section[data-testid="stSidebar"] label,
.stApp section[data-testid="stSidebar"] [data-testid="stCaptionContainer"]{
 color:#e6f5ef!important}
.stApp section[data-testid="stSidebar"] hr{border-color:#276d5b!important}
.stApp section[data-testid="stSidebar"] [data-testid="stButton"] button{
 background:#f6fbf8!important;color:#075443!important;
 border:1px solid #b6d9c9!important}
/* Streamlit wraps sidebar button captions in a Markdown <p>. Override
   the pale sidebar paragraph text specifically inside enabled buttons. */
.stApp section[data-testid="stSidebar"] [data-testid="stButton"] button:not(:disabled) p,
.stApp section[data-testid="stSidebar"] [data-testid="stButton"] button:not(:disabled) span,
.stApp section[data-testid="stSidebar"] [data-testid="stButton"] button:not(:disabled) [data-testid="stMarkdownContainer"],
.stApp section[data-testid="stSidebar"] [data-testid="stButton"] button:not(:disabled) [data-testid="stMarkdownContainer"] *{
 color:#075443!important;
 opacity:1!important;
 font-weight:800!important
}
.stApp section[data-testid="stSidebar"] [data-testid="stButton"] button:not(:disabled):hover{
 background:#dff4e8!important;border-color:#008b70!important
}
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"],
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p,
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"]{
 color:#eafbf2!important;font-weight:700!important;
}
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover{
 background:#0b8067!important;border-radius:10px
}
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"]{
 background:#009574!important;border-radius:10px
}
.insight-nav-brand{font-size:26px;font-weight:900;color:#fff;line-height:1.2;padding:12px 0 2px}
.insight-nav-brand strong{color:#6de2b7}
.insight-nav-subtitle{font-size:11px;color:#d5e6df;line-height:1.5;margin-bottom:8px}
.insight-shortcuts{display:grid;gap:3px;margin:0 0 10px}
.insight-shortcuts small{color:#ffdc8b;font-size:13px;font-weight:800;padding:0 8px 5px}
section[data-testid="stSidebar"] .insight-shortcuts a{
 display:flex;align-items:center;gap:9px;padding:7px 8px;border-radius:9px;
 color:#f3fffa!important;text-decoration:none;font-size:15px;font-weight:700;line-height:1.4}
.insight-shortcuts a::after{content:"↗";margin-left:auto;color:#93eacd;font-size:17px}
.insight-shortcuts a:hover,.insight-shortcuts a:focus-visible{background:#0b8067}
.insight-shortcuts a:focus-visible{outline:2px solid #ffdc8b}
.insight-global-label{font-size:21px;font-weight:850;color:#08634f;padding-top:7px}
</style>""",unsafe_allow_html=True)

def _secret(name):
    try:
        val=st.secrets.get(name,"")
        if isinstance(val,str) and val.strip():
            return val.strip()
    except Exception:
        pass
    return os.environ.get(name,"").strip()

# Preserve the existing ETF Finder's password-only gate by default.
# Opt-in email approval requires ENABLE_EMAIL_AUTH=true and complete Supabase Auth secrets.
from email_access import email_access_enabled, require_approved_email, SESSION_KEY
from user_usage import enabled as identified_enabled, choose as choose_identified, record as record_identified
verified_email = None
# New analytics uses only the server-validated Supabase identity, never a
# typed address or Community Cloud headers. Keep the legacy auth path intact.
if (_secret("ENABLE_EMAIL_AUTH").lower() in ("1","true","yes","on")
        or (identified_enabled(_secret) and email_access_enabled(st.secrets))):
    require_approved_email(st)
    if email_access_enabled(st.secrets):
        verified_email = st.session_state.get(SESSION_KEY, {}).get("email")

password=_secret("APP_PASSWORD")
if not password:
    st.error("APP_PASSWORD가 설정되지 않았습니다. 기존 ETF Finder Streamlit Secrets를 확인하세요.")
    st.stop()
if not st.session_state.get("_etf_authenticated",False):
    st.markdown("""<div style="text-align:center;margin:10vh auto 25px">
    <h1 style="color:#008878">📊 Market Insight</h1>
    <p>ETF · 주식 · 국채 통합 투자분석 플랫폼</p>
    <small>Designed &amp; Built by K.H. Ahn</small></div>""",unsafe_allow_html=True)
    _,center,_=st.columns([1,1.2,1])
    with center:
        with st.form("_insight_login_form"):
            attempt=st.text_input("접속 비밀번호",type="password",placeholder="비밀번호를 입력하세요")
            submitted=st.form_submit_button("🔐 로그인",type="primary",use_container_width=True)
        if submitted:
            if hmac.compare_digest(attempt.encode("utf-8"),password.encode("utf-8")):
                st.session_state["_etf_authenticated"]=True
                st.rerun()
            else:
                st.error("비밀번호가 올바르지 않습니다.")
    st.stop()

# The admin view is excluded from usage counts and requires its own password.
from usage_analytics import record_usage, render_admin
if st.query_params.get("usage_admin") == "1":
    render_admin(_secret, verified_email)
    st.stop()

# The optional identified summary requires the verified identity and an
# explicit, informed choice; declining does not prevent app access.
if identified_enabled(_secret) and verified_email:
    if choose_identified(verified_email):
        record_identified(verified_email, _secret)

# Aggregate only after the existing login gate. Never collect identity or queries.
try:
    record_usage(page.title, _secret)
except Exception:
    pass  # Analytics must not interrupt the core app.

# Shared responsive shell; keep page data and widgets unchanged.
# CSS viewport detection also works when a phone uses desktop user-agent.
with st.container(key="hv_view_switch"):
    mode = st.radio("화면 모드", ["자동 전환", "모바일 보기", "PC 버전 보기"],
                    horizontal=True, key="_hv_view_widget", label_visibility="collapsed",
                    index=["자동 전환", "모바일 보기", "PC 버전 보기"].index(
                        st.session_state.get("_hv_view_mode", "자동 전환")))
    st.session_state["_hv_view_mode"] = mode

_mobile_css = """
.stMainBlockContainer {padding-left:12px!important;padding-right:12px!important;
 padding-top:3.5rem!important;padding-bottom:100px!important;max-width:760px!important}
.stMain [data-testid="stHorizontalBlock"] {flex-wrap:wrap!important;gap:8px!important}
.stMain [data-testid="stColumn"] {flex:1 1 100%!important;width:100%!important;min-width:0!important}
.stMain [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] [data-testid="stMetric"]):not(:has(> [data-testid="stColumn"] [data-testid="stDataFrame"])) > [data-testid="stColumn"] {flex:1 1 calc(50% - 8px)!important;width:calc(50% - 8px)!important}
.stMain [data-testid="stMetric"] {border:1px solid #bfdcd4;border-radius:12px;padding:10px;background:rgba(0,136,120,.045);min-width:0}
.stMain [data-testid="stMetricValue"] {font-size:clamp(18px,5vw,26px)!important}
.stMain h1 {font-size:25px!important;overflow-wrap:anywhere}
.stMain h2 {font-size:21px!important;overflow-wrap:anywhere}
.stMain h3 {font-size:17px!important;overflow-wrap:anywhere}
.stMain [data-testid="stDataFrame"], .stMain [data-testid="stPlotlyChart"] {max-width:100%!important;min-width:0!important}
.stMain [data-testid="stMarkdownContainer"] table {display:block;max-width:100%;overflow-x:auto}
.stMain button {min-height:40px}
.stMain input {font-size:16px!important}
.stMain [data-baseweb="tab-list"] {overflow-x:auto;flex-wrap:nowrap}
.stMain [data-baseweb="tab"] {white-space:nowrap}
.st-key-hv_view_switch [role="radiogroup"] {display:flex;flex-wrap:wrap;gap:6px}
.st-key-hv_mobile_nav {display:block!important;position:fixed!important;bottom:0;left:0;right:0;z-index:999;
 background:var(--background-color,#fff);border-top:1px solid #80bcb0;
 padding:6px 8px calc(6px + env(safe-area-inset-bottom));box-shadow:0 -3px 14px #003b3319}
.st-key-hv_mobile_nav [data-testid="stHorizontalBlock"] {display:flex!important;flex-wrap:nowrap!important;gap:2px!important}
.st-key-hv_mobile_nav [data-testid="stColumn"] {flex:1 1 0!important;width:0!important;min-width:0!important}
.st-key-hv_mobile_nav a {padding:4px 1px!important;justify-content:center!important;flex-direction:column!important;gap:1px!important}
.st-key-hv_mobile_nav a p {font-size:10px!important;white-space:nowrap!important}
.st-key-hv_mobile_nav a[aria-current="page"] {background:#00887822;border-radius:8px;color:#008878!important}
.st-key-hv_mobile_nav [data-testid="stVerticalBlock"] {gap:3px!important}
.st-key-hv_mobile_extra {display:block!important}
"""
# A desktop-like layout on a narrow viewport retains columns and allows scrolling.
_pc_css = """
.stMainBlockContainer {min-width:980px!important;max-width:none!important}
.stMain {overflow-x:auto!important}
.stMain [data-testid="stHorizontalBlock"] {flex-wrap:nowrap!important}
.stMain [data-testid="stColumn"] {flex-shrink:1!important;min-width:0!important}
"""
st.markdown("<style>.st-key-hv_mobile_nav,.st-key-hv_mobile_extra{display:none}"
            + (_mobile_css if mode == "모바일 보기" else
               "@media(max-width:760px){" + _mobile_css + "}" if mode == "자동 전환" else
               "@media(max-width:760px){" + _pc_css + "}")
            + "</style>", unsafe_allow_html=True)

with st.container(key="hv_mobile_nav"):
    nav_columns = st.columns(5, gap="small")
    for col, path, label, icon in zip(nav_columns,
        ["pages/2_시장_대시보드.py", "stock_analyze.py",
         "pages/0_전종목_수급_레이더.py", "pages/1_수급_전환_검색.py", "etf_finder.py"],
        ["시장", "분석", "수급", "전환", "ETF"],
        ["📊", "🔎", "📡", "🔄", "📈"]):
        with col:
            st.page_link(path, label=label, icon=icon, use_container_width=True)

if page.url_path:
    st.page_link("insight_home.py",label="통합 홈 · 시그널 · 보유 점검 · 성과",icon="🏠")
with st.container(key="hv_mobile_extra"):
    with st.expander("마켓맵 · 마켓보드 · 뉴스 · 선물 · 국채 · 금 현물"):
        st.page_link("market_map.py", label="Market Map", icon="🗺️")
        st.page_link("pages/5_실시간_마켓보드.py", label="실시간 마켓보드", icon="⚡")
        st.page_link("pages/4_뉴스센터.py", label="실시간 뉴스센터", icon="📰")
        st.page_link("pages/3_선물_시그널_레이더.py", label="선물 시그널 레이더", icon="🚨")
        st.page_link("us_treasury.py", label="미국 국채", icon="🏛️")
        st.page_link("br_treasury.py", label="브라질 국채", icon="🌎")
        st.page_link("gold_insight.py", label="금 현물")
        st.caption("페이지별 설정과 로그아웃은 좌측 메뉴에서 이용할 수 있습니다.")

with st.sidebar:
    st.markdown('<div class="insight-nav-brand">📊 Market <strong>Insight</strong></div>'
                '<div class="insight-nav-subtitle">ETF · 주식 · 국채 통합 투자분석 플랫폼</div>',
                unsafe_allow_html=True)
    st.divider()

with st.sidebar:
    for path,title,icon in (
        ("insight_home.py","통합 홈 · 2.7","🏠"),
        ("market_map.py","Market Map","🗺️"),
        ("pages/2_시장_대시보드.py","시장 대시보드","📊"),
        ("pages/5_실시간_마켓보드.py","실시간 마켓보드","⚡"),
        ("pages/4_뉴스센터.py","실시간 뉴스센터","📰"),
        ("etf_finder.py","ETF Finder","📈"),
        ("stock_analyze.py","Analyze","🔎"),
        ("pages/0_전종목_수급_레이더.py","전종목 수급 레이더","📡"),
        ("pages/1_수급_전환_검색.py","수급전환 검색","🔄"),
        ("pages/3_선물_시그널_레이더.py","선물 시그널 레이더","🚨"),
        ("us_treasury.py","미국 국채","🏛️"),
        ("br_treasury.py","브라질 국채","🌎"),
        ("gold_insight.py","금 현물",None),
    ):
        st.page_link(path,label=title,icon=icon,use_container_width=True)

def _submit_global_search():
    # Callback runs before the page is rendered, including Enter submissions.
    st.session_state["query"] = str(st.session_state.get("_insight_global_query", "")).strip()
    st.session_state.pop("hanav_sidebar_selected_stock", None)
    st.session_state["_insight_open_analyzer"] = True

if page.url_path not in ("market-map", "us-treasury", "br-treasury", "gold"):
    a,b=st.columns([1.5,3.25],vertical_alignment="bottom")
    with a:
        st.markdown('<div class="insight-global-label">Market Insight</div>',unsafe_allow_html=True)
    with b:
        with st.form("_insight_global_search_form",border=False):
            search_col,submit_col=st.columns([2.6,.65],vertical_alignment="bottom")
            with search_col:
                st.text_input("통합 종목검색",key="_insight_global_query",
                              placeholder="🔎 종목명 또는 종목코드 (예: 삼성전자, 005930)",
                              label_visibility="collapsed")
            with submit_col:
                st.form_submit_button("검색",type="primary",use_container_width=True,
                                      on_click=_submit_global_search)
# On Analyze itself, run the page with the new query instead of navigating
# to the very same page and risking stale widget state.
if st.session_state.pop("_insight_open_analyzer", False) and page.url_path != "analyze":
    st.switch_page("stock_analyze.py")

with st.sidebar:
    st.divider()
    st.markdown("""<nav class="insight-shortcuts" aria-label="관리자 전용 바로가기">
<small>🔐 관리자 전용</small>
<a href="https://corporate-finder-khahn.streamlit.app/" target="_blank" rel="noopener noreferrer" title="Corporate Finder 새 탭에서 열기"><span aria-hidden="true">🏢</span>Corporate Finder</a>
<a href="https://pensiontax-khahn.streamlit.app/" target="_blank" rel="noopener noreferrer" title="HanaV Pension Lab 새 탭에서 열기"><span aria-hidden="true">🧮</span>HanaV Pension Lab</a>
</nav>""",unsafe_allow_html=True)
    if st.button("🔒 로그아웃",key="_insight_logout",use_container_width=True):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

# Legacy launchers can enter through app.py before the integrated routes exist.
requested_page = st.session_state.pop("_insight_dashboard_destination", None)
destination_paths = {"etf": "etf_finder.py", "analyze": "stock_analyze.py"}
if requested_page in destination_paths and page.url_path != requested_page:
    st.switch_page(destination_paths[requested_page])

page.run()
