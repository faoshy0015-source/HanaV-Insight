import streamlit as st
import market_graphics as mg264
import altair as alt
import os
import hmac
from contextlib import contextmanager
import re
import requests
import sqlite3
import pandas as pd
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
st.markdown('''
<style>
/* NanumSquareRound: body, widgets, headings, metrics. Fallback for blocked CDN. */
@import url('https://cdn.jsdelivr.net/gh/innks/NanumSquareRound@master/nanumsquareround.css');
:root {color-scheme:light;--primary-color:#008878;--background-color:#F4F8F7;--secondary-background-color:#EDF5F2;--text-color:#203D35}
.stApp,
.stApp p,
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
.stApp button, .stApp input, .stApp textarea, .stApp select, .stApp label,
.stApp [data-testid="stMetric"], .stApp [data-testid="stMetric"] *,
.stApp [data-testid="stMarkdownContainer"], .stApp [data-testid="stMarkdownContainer"] *,
.stApp [data-baseweb="tab"], .stApp [data-baseweb="select"] span,
.stApp [role="option"], .stApp [data-testid="stDataFrame"] {
    font-family:'NanumSquareRound','Malgun Gothic','Apple SD Gothic Neo',sans-serif!important;
}
.stApp,[data-testid="stAppViewContainer"]{background:#F4F8F7;color:#203D35}
.block-container{max-width:1500px;padding-top:1rem}
.st-key-full_width_theme_detail,.st-key-full_width_reverse_detail{width:100%;min-width:0}
.st-key-full_width_theme_detail [data-testid="stMetricValue"],
.st-key-full_width_reverse_detail [data-testid="stMetricValue"]{font-size:clamp(17px,2vw,27px)!important}
.st-key-full_width_theme_detail [data-testid="stMetricValue"] > div,
.st-key-full_width_reverse_detail [data-testid="stMetricValue"] > div{overflow-wrap:anywhere;white-space:normal!important}

header[data-testid="stHeader"]{background:#F4F8F7}
.hero{background:linear-gradient(105deg,#005B51 0%,#008878 65%,#DCEFE6 100%);border:1px solid #B8D6CA;border-left:6px solid #008878;padding:18px 22px;border-radius:10px;margin-bottom:14px;box-shadow:0 2px 8px rgba(20,65,47,.06)}
.hero h1{margin:0;color:white!important;font-size:30px}.hero p{margin:6px 0 0;color:#E5F3EE!important}
.step{background:linear-gradient(90deg,#DCEFE6,#F4F9F6);border:1px solid #C4DCD0;border-radius:9px;padding:10px 12px;margin:5px 0;color:#175447;font-weight:750}
.result{background:white;border:1px solid #CFDFD9;border-left:4px solid #008878;border-radius:9px;padding:12px;margin:8px 0}
.muted,[data-testid="stCaptionContainer"]{color:#60766E;font-size:12px}
h1,h2,h3,h4,[data-testid="stWidgetLabel"],[data-testid="stWidgetLabel"] p,[data-testid="stMarkdownContainer"]{color:#203D35}
section[data-testid="stSidebar"]{background:#EDF5F2;border-right:1px solid #CFDFD9}
[data-baseweb="input"],[data-baseweb="input"]>div,[data-baseweb="select"]>div,[data-baseweb="textarea"],[data-baseweb="popover"],[role="listbox"],[role="option"]{background:white!important;color:#203D35!important}
input,textarea,[data-baseweb="select"] span{color:#203D35!important;caret-color:#008878}
[data-baseweb="select"] svg{fill:#536F64}
.stButton>button[kind="secondary"],button[data-testid="stBaseButton-secondary"]{background:#FFFFFF!important;color:#205D4D!important;border:1px solid #C8DBD3!important;box-shadow:none!important}
.stButton>button[kind="secondary"]:hover,button[data-testid="stBaseButton-secondary"]:hover{background:#E5F2EC!important;color:#006F62!important;border-color:#008878!important}
.stButton>button[kind="primary"],button[data-testid="stBaseButton-primary"]{background:#008878!important;color:white!important;border:1px solid #008878!important;font-weight:750}
.stButton>button[kind="primary"] p{color:white!important}
.stButton>button[kind="primary"]:hover{background:#006F62!important}
[data-testid="stMetric"]{background:white;border:1px solid #D4E3DC;border-top:3px solid #008878;border-radius:9px;padding:12px}
[data-testid="stMetricLabel"],[data-testid="stMetricValue"]{color:#203D35}
/* 상단 DB 현황 카드 4개 전용: 상세 ETF 지표 카드는 기존 크기 유지 */
.st-key-db_summary_cards [data-testid="stMetric"]{padding:8px 12px 7px!important;border-top-width:2px}
.st-key-db_summary_cards [data-testid="stMetricLabel"],
.st-key-db_summary_cards [data-testid="stMetricLabel"] p{font-size:12px!important;line-height:1.25!important;margin:0!important}
.st-key-db_summary_cards [data-testid="stMetricValue"],
.st-key-db_summary_cards [data-testid="stMetricValue"] *{font-size:20px!important;line-height:1.2!important;margin:0!important}

/* 업종별 모멘텀: 상승/하락 카드 클릭, 최강세 업종 글씨 크기 통일 */
.st-key-sector_summary_cards [data-testid="stMetric"]{
    min-height:108px!important;
    padding:14px 17px!important;
}
.st-key-sector_summary_cards [data-testid="stMetricValue"],
.st-key-sector_summary_cards [data-testid="stMetricValue"] *{
    font-size:24px!important;
    line-height:1.25!important;
    font-weight:750!important;
}

/* 최강세 업종만 민트색 카드로 강조하고 좌상단에 손그림 빨간 별을 배치 */
.st-key-sector_best_card{overflow:visible!important}
.st-key-sector_best_card [data-testid="stMetric"]{
    position:relative!important;
    overflow:visible!important;
    background:linear-gradient(120deg,#D2F7E1 0%,#EAFBF3 65%,#C9F0DB 100%)!important;
    border:2px solid #008F68!important;
    border-top:3px solid #008F68!important;
    box-shadow:0 4px 12px rgba(0,120,86,.13)!important;
}
.st-key-sector_best_card [data-testid="stMetric"]::before{
    content:"";
    display:block;
    position:absolute;
    z-index:3;
    top:-25px;
    left:-20px;
    width:46px;
    height:46px;
    pointer-events:none;
    background-image:url("data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20viewBox%3D%220%200%2064%2064%22%3E%3Cpath%20d%3D%22M31%205%20L40%2024%20L59%2023%20L44%2037%20L48%2057%20L31%2045%20L13%2055%20L20%2036%20L5%2024%20L25%2024%20Z%22%20fill%3D%22none%22%20stroke%3D%22%23E52C32%22%20stroke-width%3D%224.5%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%2F%3E%3Cpath%20d%3D%22M30%208%20L40%2026%20L57%2025%20L42%2036%20L46%2054%20L30%2043%20L15%2053%20L21%2035%20L7%2025%20L26%2026%20Z%22%20fill%3D%22none%22%20stroke%3D%22%23F0443F%22%20stroke-opacity%3D%22.7%22%20stroke-width%3D%221.8%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%2F%3E%3C%2Fsvg%3E");
    background-size:contain;
    background-repeat:no-repeat;
}
.st-key-sector_best_card [data-testid="stMetricLabel"],
.st-key-sector_best_card [data-testid="stMetricLabel"] p{
    color:#135547!important;
    font-weight:800!important;
}
.st-key-sector_best_card [data-testid="stMetricValue"],
.st-key-sector_best_card [data-testid="stMetricValue"] *{
    color:#004E3E!important;
    font-weight:850!important;
}
/* 업종 히트맵 클릭 안내를 흐린 설명글보다 선명하게 표시 */
.hv-treemap-hint{
    background:linear-gradient(90deg,#E0F3EB,#F1FAF6);
    border:1px solid #B6DCD0;
    border-left:5px solid #008878;
    border-radius:8px;
    padding:12px 15px;
    margin:12px 0 13px;
    color:#15594D;
    font-family:'NanumSquareRound','Malgun Gothic',sans-serif;
    font-size:15px;
    font-weight:750;
    line-height:1.6;
}
.hv-treemap-hint small{display:block;font-weight:400;font-size:12px;color:#52786D;margin-top:3px}


[data-testid="stExpander"]{background:white;border:1px solid #CFDFD9;border-radius:9px}
[data-testid="stExpander"] summary{color:#203D35}
[data-baseweb="tab"]{color:#536F64}
[data-baseweb="tab"][aria-selected="true"]{background:#E3F1EB;color:#007B69}
[data-baseweb="tab-highlight"]{background:#008878}
[data-testid="stDataFrame"]{border:1px solid #CFDFD9;border-radius:7px;overflow:hidden}
hr{border-color:#D4E3DC}
.hv-brandbar{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;margin:8px 0 14px;padding:20px 24px;border:1px solid #c8e3d6;border-left:5px solid #008878;border-radius:14px;background:linear-gradient(105deg,#e1f4ed 0%,#f8fcfa 62%,#eaf7f2 100%)}
.hv-brandname{font-size:clamp(25px,3vw,35px);font-weight:850;line-height:1.2;color:#164b42;letter-spacing:-.035em}
.hv-brandsub{font-size:12px;color:#52766c;margin-top:5px}
.hv-signature{font-size:11px;letter-spacing:.04em;color:#16816d;font-weight:750;background:#ffffffc9;border:1px solid #c7e5da;padding:9px 13px;border-radius:20px}
.hv-hero-signature{margin-top:10px;font-size:11px;letter-spacing:.06em;color:#e1fffa;font-weight:700}
.hv-footer-signature{text-align:center;margin:25px 0 10px;padding:14px 0;border-top:1px solid #d0e5dc;color:#54786d;font-size:12px}
/* 로컬 DB 확인 영역만 기본 접힘: 제목은 기존 민트색 섹션 스타일 유지 */
.st-key-local_db_collapsible [data-testid="stExpander"]{border:1px solid #C5E0D5!important;border-left:5px solid #008878!important;border-radius:9px!important;overflow:hidden}
.st-key-local_db_collapsible [data-testid="stExpander"] summary{background:linear-gradient(100deg,#DDF1E9 0%,#EFF8F4 100%)!important;padding:11px 15px!important}
.st-key-local_db_collapsible [data-testid="stExpander"] summary p{font-size:22px!important;font-weight:800!important;color:#15594D!important}


/* 검색/데이터 주요 메뉴 헤더: ETF Finder 밝은 민트 테마 */
.hv-section-title{
    background:linear-gradient(100deg,#DDF1E9 0%,#EFF8F4 100%);
    border:1px solid #C5E0D5;
    border-left:5px solid #008878;
    border-radius:9px;
    padding:11px 15px;
    margin:8px 0 13px;
    box-shadow:0 1px 4px rgba(15,88,72,.04);
}
.hv-section-title h3{
    margin:0!important;
    padding:0!important;
    color:#15594D!important;
    font-size:clamp(20px,2.1vw,25px)!important;
    font-weight:800!important;
    line-height:1.4!important;
}
@media(max-width:640px){.hv-section-title{padding:9px 12px}.hv-section-title h3{font-size:20px!important}}

@media(max-width:640px){.hv-brandbar{padding:15px;gap:10px}.hv-brandname{font-size:25px}.hv-signature{font-size:10px;padding:7px 10px}}
</style>''', unsafe_allow_html=True)

# 접속 비밀번호: Cloud Secrets 또는 로컬 설정. 별도 모드/앱을 만들지 않습니다.
def _etf_setting(name):
    try:
        val = st.secrets.get(name)
        if isinstance(val, str) and val.strip():
            return val.strip()
    except Exception:
        pass
    val = os.getenv(name, '')
    if val:
        return val.strip()
    # Windows 사용자가 이미 만든 streamlit 폴더도 지원합니다.
    try:
        import tomllib
        from pathlib import Path as _Path
        root = _Path(__file__).resolve().parent
        for p in (root / '.streamlit' / 'secrets.toml',
                  root / 'streamlit' / 'secrets.toml'):
            if p.is_file():
                data = tomllib.loads(p.read_text(encoding='utf-8-sig'))
                value = data.get(name, '')
                if isinstance(value, str) and value.strip():
                    return value.strip()
    except (OSError, ValueError, ImportError):
        pass
    return ''


def _etf_app_password():
    return _etf_setting('APP_PASSWORD')


# 단일 앱의 1회성 작업 인증: 관리자 모드/세션 승격 없음.
def _etf_admin_button(label, action, *, disabled=False, button_type='secondary',
                      use_container_width=False):
    """사용자 클릭 -> 비밀번호 재확인 -> 이번 rerun에서 한 번만 실행 허가."""
    flag = '_etf_admin_pending_' + action
    if st.button(label, key='_etf_admin_request_' + action,
                 disabled=disabled, type=button_type,
                 use_container_width=use_container_width):
        st.session_state[flag] = True
    if not st.session_state.get(flag, False):
        return False
    st.info('🔒 관리자 인증 대기: 아래 비밀번호 입력 후 [인증 후 실행]을 눌러야 작업이 시작됩니다.')
    with st.form('_etf_admin_form_' + action, clear_on_submit=True):
        entered = st.text_input('관리자 비밀번호', type='password',
                                key='_etf_admin_password_' + action)
        a, b = st.columns(2)
        with a:
            proceed = st.form_submit_button('인증 후 실행', type='primary',
                                            use_container_width=True)
        with b:
            cancel = st.form_submit_button('취소', use_container_width=True)
    if cancel:
        st.session_state[flag] = False
        return False
    if not proceed:
        return False
    # 누르는 순간 pending 삭제. 비밀번호 실패/성공 모두 재사용할 수 없습니다.
    st.session_state[flag] = False
    expected = _etf_setting('ADMIN_PASSWORD')
    if not expected:
        st.error('관리자 비밀번호 미설정: Streamlit Secrets에 ADMIN_PASSWORD를 추가한 뒤 다시 시도하세요. 저장 작업은 실행하지 않았습니다.')
        return False
    if len(expected) < 12 or hmac.compare_digest(expected, _etf_app_password()):
        st.error('관리자 비밀번호는 접속 비밀번호와 달라야 하며 12자 이상이어야 합니다.')
        return False
    if not hmac.compare_digest(entered.encode('utf-8'), expected.encode('utf-8')):
        st.error('관리자 비밀번호가 올바르지 않습니다. 작업을 실행하지 않았습니다.')
        return False
    st.session_state['_etf_admin_verified_once'] = action
    return True


@contextmanager
def _etf_authorized_write(action):
    """UI 확인만 믿지 않고 실제 변경 실행시 권한을 소비/검사."""
    if st.session_state.pop('_etf_admin_verified_once', None) != action:
        raise PermissionError('관리자 비밀번호 인증 없이 DB를 변경할 수 없습니다.')
    st.session_state['_etf_admin_active_write'] = action
    try:
        yield
    finally:
        st.session_state.pop('_etf_admin_active_write', None)


def _etf_require_write():
    if not (st.session_state.get('_etf_admin_active_write') or
            st.session_state.get('_etf_trusted_bootstrap')):
        raise PermissionError('관리자 인증이 필요한 DB 변경 작업입니다.')


@contextmanager
def _etf_bootstrap():
    """앱 시작 시 저장본을 로컬 DB로 로딩하는 기존 내부 처리만 허용."""
    st.session_state['_etf_trusted_bootstrap'] = True
    try:
        yield
    finally:
        st.session_state.pop('_etf_trusted_bootstrap', None)


def _etf_check_password():
    expected = _etf_app_password()
    entered = str(st.session_state.get('_etf_password', ''))
    accepted = bool(expected) and hmac.compare_digest(
        entered.encode('utf-8'), expected.encode('utf-8')
    )
    st.session_state['_etf_authenticated'] = accepted
    st.session_state['_etf_login_error'] = not accepted
    st.session_state['_etf_password'] = ''


def _etf_logout():
    # Clear per-session selections and results together with authentication.
    for key in list(st.session_state):
        del st.session_state[key]


st.session_state.setdefault('_etf_authenticated', False)
st.session_state.setdefault('_etf_login_error', False)

if not _etf_app_password():
    st.error('APP_PASSWORD가 설정되지 않았습니다. 이 앱의 Streamlit Secrets에 APP_PASSWORD를 추가해 주세요.')
    st.stop()

if not st.session_state['_etf_authenticated']:
    st.markdown('''
    <div style="max-width:430px;margin:11vh auto 22px;text-align:center;">
      <div style="font-size:34px;font-weight:950;color:#008878;">Market Insight</div>
      <div style="margin-top:7px;color:#536F64;font-size:13px;font-weight:650;">Private Investment Dashboard</div>
      <div style="margin-top:4px;color:#60766E;font-size:11px;">Designed &amp; Built by K.H. Ahn</div>
    </div>''', unsafe_allow_html=True)
    _login_left, _login_center, _login_right = st.columns([1, 1.15, 1])
    with _login_center:
        with st.form('_etf_login_form'):
            st.text_input('비밀번호', type='password', key='_etf_password',
                          placeholder='비밀번호를 입력하세요')
            st.form_submit_button('🔐 로그인', type='primary',
                                  use_container_width=True, on_click=_etf_check_password)
        if st.session_state.get('_etf_login_error', False):
            st.error('비밀번호가 올바르지 않습니다.')
    st.stop()



st.markdown('''<div class="hero"><h1>🧭 ETF Finder</h1><p>원하는 투자대상을 따라가면 조건에 맞는 ETF를 찾는 탐색 엔진</p><p style="font-size:14px;opacity:.9;margin-top:8px;">ETF 탐색 · 구성종목 분석 · 데이터 현황 및 관리</p><div class="hv-hero-signature">Designed &amp; Built by K.H. Ahn</div></div>''', unsafe_allow_html=True)


# 분류체계는 UI/데이터와 분리해 향후 DB 기반으로 교체 가능하게 둔다.
TREE = {
    '국내자산': {
        '주식': {
            '국내 대표지수':[
                '전체','코스피 계열','코스피200','코스피100','코스피50',
                '코스닥 계열','코스닥150','KRX300'
            ],
            '반도체':[
                '전체','메모리','HBM','AI 반도체','파운드리','팹리스',
                '반도체 장비','반도체 소재·부품','후공정·패키징','전력반도체'
            ],
            '2차전지':[
                '전체','배터리 셀','양극재','음극재','전해질','분리막',
                '동박','배터리 장비','폐배터리·리사이클링','ESS/BESS'
            ],
            'AI':[
                '전체','생성형 AI','AI 반도체','AI 소프트웨어','AI 플랫폼',
                'AI 인프라','데이터센터','클라우드','AI 전력수요'
            ],
            '로봇':[
                '전체','휴머노이드','협동로봇','산업용 로봇','서비스 로봇',
                '감속기','모터·액추에이터','센서·비전','로봇 자동화'
            ],
            '자동차·모빌리티':[
                '전체','완성차','전기차','자동차 부품','자율주행',
                'ADAS','전장','스마트카','수소차'
            ],
            '전력·전기기기':[
                '전체','변압기','배전기기','전선','전력망·그리드',
                '스마트그리드','전력 인프라','데이터센터 전력'
            ],
            '원전·에너지':[
                '전체','원전','SMR','원전 기자재','태양광','풍력',
                '수소','LNG','정유·석유화학','신재생에너지'
            ],
            '방산·우주항공':[
                '전체','방산','항공우주','미사일','지상무기','레이더·전자전',
                '위성','우주산업','조선·함정'
            ],
            '조선·해운':[
                '전체','조선','조선 기자재','LNG선','친환경 선박',
                '해운','물류','항만'
            ],
            '바이오·헬스케어':[
                '전체','제약','바이오','바이오시밀러','CDMO·CMO',
                '의료기기','진단','디지털헬스','비만·당뇨'
            ],
            '인터넷·플랫폼':[
                '전체','인터넷 플랫폼','검색·포털','핀테크',
                '이커머스','광고·마케팅','클라우드'
            ],
            '게임·콘텐츠':[
                '전체','게임','웹툰·웹소설','엔터테인먼트','K-POP',
                '미디어·방송','영화·드라마','콘텐츠 플랫폼'
            ],
            '금융':[
                '전체','은행','증권','보험','카드·결제','핀테크',
                '고배당 금융'
            ],
            '소비재':[
                '전체','화장품','면세','의류·패션','음식료',
                '유통','여행·레저','호텔','K-뷰티'
            ],
            '건설·인프라':[
                '전체','건설','건설기계','시멘트','철강',
                '인프라','스마트시티','데이터센터 인프라'
            ],
            '산업재·기계':[
                '전체','산업기계','공장자동화','스마트팩토리',
                '중공업','기계부품','플랜트'
            ],
            '화학·소재':[
                '전체','화학','정유','석유화학','철강','비철금속',
                '희토류','첨단소재'
            ],
            '운송·물류':[
                '전체','항공','해운','택배·물류','철도','모빌리티'
            ],
            '배당·가치':[
                '전체','고배당','저변동성','가치주','퀄리티',
                '주주환원','밸류업'
            ],
            '중소형·스타일':[
                '전체','코스피200','코스닥150','중소형주',
                '성장주','가치주','모멘텀','저변동성'
            ],
            '친환경·ESG':[
                '전체','ESG','탄소중립','친환경','수소',
                '재생에너지','전기차','자원순환'
            ],
            '농업·식품':[
                '전체','농업','비료','사료','식품','스마트팜'
            ],
        },
        '채권': {
            '국내채권':['전체','국고채','통안채','회사채','금융채','단기채','중기채','장기채','초장기채'],
            '채권전략':['전체','금리하락 수혜','금리상승 방어','듀레이션','크레딧','우량채','고금리채']
        },
        '원자재': {
            '귀금속':['전체','금','은'],
            '에너지':['전체','원유','천연가스'],
            '산업금속':['전체','구리','알루미늄','니켈','희토류'],
            '농산물':['전체','곡물','농산물']
        },
        '리츠': {
            '리츠':['전체','국내 리츠','오피스','물류센터','데이터센터','호텔·리조트','인프라']
        },
        '혼합자산': {
            '자산배분':['전체','주식+채권','인컴','타깃리스크','멀티에셋']
        }
    },

    '해외자산': {
        '주식': {
            '미국 대표지수':[
                '전체','S&P500','NASDAQ100','다우30','러셀2000',
                '미국 대형주','미국 중소형주'
            ],
            '글로벌·국가':[
                '전체','글로벌','미국','중국','일본','인도','베트남',
                '유럽','대만','신흥국','선진국'
            ],
            '빅테크':[
                '전체','Magnificent 7','플랫폼','클라우드','소프트웨어',
                '인터넷','전자상거래'
            ],
            'AI':[
                '전체','생성형 AI','AI 반도체','AI 소프트웨어','AI 플랫폼',
                'AI 인프라','데이터센터','클라우드','AI 전력수요'
            ],
            '반도체':[
                '전체','AI 반도체','메모리·HBM','파운드리','팹리스',
                '반도체 장비','반도체 소재','전력반도체'
            ],
            '로봇':[
                '전체','휴머노이드','산업용 로봇','서비스 로봇',
                '자동화','로봇 부품'
            ],
            '사이버보안':[
                '전체','사이버보안','클라우드 보안','네트워크 보안'
            ],
            '양자컴퓨팅':[
                '전체','양자컴퓨팅','양자통신','차세대 컴퓨팅'
            ],
            '우주·항공':[
                '전체','우주산업','위성','발사체','항공우주','드론'
            ],
            '방산':[
                '전체','미국 방산','글로벌 방산','항공우주 방산',
                '미사일·전자전'
            ],
            '원전·에너지':[
                '전체','원전','SMR','우라늄','태양광','풍력',
                '수소','석유·가스','LNG','신재생에너지'
            ],
            '전력·그리드':[
                '전체','전력망','변압기','스마트그리드',
                '전력 인프라','데이터센터 전력'
            ],
            '전기차·배터리':[
                '전체','전기차','배터리','리튬','배터리 소재',
                '충전 인프라','자율주행'
            ],
            '바이오·헬스케어':[
                '전체','바이오','제약','의료기기','유전체',
                '비만·당뇨','헬스케어 혁신'
            ],
            '금융·핀테크':[
                '전체','은행','보험','자산운용','핀테크',
                '디지털결제','블록체인'
            ],
            '소비·브랜드':[
                '전체','필수소비재','임의소비재','럭셔리',
                '여행·레저','음식료','글로벌 브랜드'
            ],
            '게임·메타버스':[
                '전체','게임','e스포츠','메타버스','디지털콘텐츠'
            ],
            '산업재·인프라':[
                '전체','산업재','건설','인프라','기계',
                '스마트팩토리','물류'
            ],
            '클린테크':[
                '전체','친환경','탄소중립','재생에너지',
                '수소','에너지저장','전기차'
            ],
            '배당·스타일':[
                '전체','고배당','배당성장','퀄리티','가치주',
                '성장주','모멘텀','저변동성'
            ],
        },
        '채권': {
            '미국 국채':['전체','초단기','단기','중기','장기','초장기','물가연동채'],
            '회사채':['전체','투자등급','하이일드','우량회사채'],
            '글로벌 채권':['전체','선진국 채권','신흥국 채권','글로벌 종합채권']
        },
        '원자재': {
            '귀금속':['전체','금','은'],
            '에너지':['전체','원유','천연가스'],
            '산업금속':['전체','구리','알루미늄','니켈','리튬','우라늄'],
            '농산물':['전체','곡물','농산물']
        },
        '리츠': {
            '글로벌 리츠':['전체','미국 리츠','글로벌 리츠','데이터센터','물류','주거','헬스케어','인프라']
        },
        '혼합자산': {
            '자산배분':['전체','주식+채권','인컴','멀티에셋','리스크패리티']
        }
    }
}


# =========================================================
# US-LISTED ETF CATALOG
# - 국내 KRX ETF DB와 별개로 미국 상장 대표 ETF를 테크트리에 통합 표시
# - 가격/상위 구성종목은 선택 시 yfinance로 조회 (API Key 불필요)
# =========================================================

US_ETF_CATALOG = [
    # 미국 대표지수
    {'ticker':'SPY','name':'SPDR S&P 500 ETF Trust','issuer':'State Street','index':'S&P 500','themes':[('주식','미국 대표지수',['S&P500','미국 대형주']),('주식','글로벌·국가',['미국'])]},
    {'ticker':'VOO','name':'Vanguard S&P 500 ETF','issuer':'Vanguard','index':'S&P 500','themes':[('주식','미국 대표지수',['S&P500','미국 대형주']),('주식','글로벌·국가',['미국'])]},
    {'ticker':'IVV','name':'iShares Core S&P 500 ETF','issuer':'BlackRock','index':'S&P 500','themes':[('주식','미국 대표지수',['S&P500','미국 대형주']),('주식','글로벌·국가',['미국'])]},
    {'ticker':'QQQ','name':'Invesco QQQ Trust','issuer':'Invesco','index':'NASDAQ-100','themes':[('주식','미국 대표지수',['NASDAQ100','미국 대형주']),('주식','빅테크',['전체']),('주식','글로벌·국가',['미국'])]},
    {'ticker':'QQQM','name':'Invesco NASDAQ 100 ETF','issuer':'Invesco','index':'NASDAQ-100','themes':[('주식','미국 대표지수',['NASDAQ100','미국 대형주']),('주식','빅테크',['전체'])]},
    {'ticker':'DIA','name':'SPDR Dow Jones Industrial Average ETF Trust','issuer':'State Street','index':'Dow Jones Industrial Average','themes':[('주식','미국 대표지수',['다우30','미국 대형주'])]},
    {'ticker':'IWM','name':'iShares Russell 2000 ETF','issuer':'BlackRock','index':'Russell 2000','themes':[('주식','미국 대표지수',['러셀2000','미국 중소형주'])]},
    {'ticker':'VTWO','name':'Vanguard Russell 2000 ETF','issuer':'Vanguard','index':'Russell 2000','themes':[('주식','미국 대표지수',['러셀2000','미국 중소형주'])]},
    {'ticker':'VTI','name':'Vanguard Total Stock Market ETF','issuer':'Vanguard','index':'CRSP US Total Market','themes':[('주식','미국 대표지수',['미국 대형주','미국 중소형주']),('주식','글로벌·국가',['미국'])]},

    # 글로벌 / 국가
    {'ticker':'VT','name':'Vanguard Total World Stock ETF','issuer':'Vanguard','index':'FTSE Global All Cap','themes':[('주식','글로벌·국가',['글로벌','선진국','신흥국'])]},
    {'ticker':'ACWI','name':'iShares MSCI ACWI ETF','issuer':'BlackRock','index':'MSCI ACWI','themes':[('주식','글로벌·국가',['글로벌','선진국','신흥국'])]},
    {'ticker':'EFA','name':'iShares MSCI EAFE ETF','issuer':'BlackRock','index':'MSCI EAFE','themes':[('주식','글로벌·국가',['선진국'])]},
    {'ticker':'EEM','name':'iShares MSCI Emerging Markets ETF','issuer':'BlackRock','index':'MSCI Emerging Markets','themes':[('주식','글로벌·국가',['신흥국'])]},
    {'ticker':'MCHI','name':'iShares MSCI China ETF','issuer':'BlackRock','index':'MSCI China','themes':[('주식','글로벌·국가',['중국'])]},
    {'ticker':'FXI','name':'iShares China Large-Cap ETF','issuer':'BlackRock','index':'FTSE China 50','themes':[('주식','글로벌·국가',['중국'])]},
    {'ticker':'EWJ','name':'iShares MSCI Japan ETF','issuer':'BlackRock','index':'MSCI Japan','themes':[('주식','글로벌·국가',['일본'])]},
    {'ticker':'INDA','name':'iShares MSCI India ETF','issuer':'BlackRock','index':'MSCI India','themes':[('주식','글로벌·국가',['인도'])]},
    {'ticker':'VNM','name':'VanEck Vietnam ETF','issuer':'VanEck','index':'MarketVector Vietnam Local','themes':[('주식','글로벌·국가',['베트남'])]},
    {'ticker':'VGK','name':'Vanguard FTSE Europe ETF','issuer':'Vanguard','index':'FTSE Developed Europe','themes':[('주식','글로벌·국가',['유럽','선진국'])]},
    {'ticker':'EWT','name':'iShares MSCI Taiwan ETF','issuer':'BlackRock','index':'MSCI Taiwan 25/50','themes':[('주식','글로벌·국가',['대만'])]},

    # 빅테크 / AI / 반도체
    {'ticker':'MAGS','name':'Roundhill Magnificent Seven ETF','issuer':'Roundhill','index':'Magnificent Seven','themes':[('주식','빅테크',['Magnificent 7','플랫폼']),('주식','AI',['AI 플랫폼'])]},
    {'ticker':'XLK','name':'Technology Select Sector SPDR Fund','issuer':'State Street','index':'S&P Technology Select Sector','themes':[('주식','빅테크',['소프트웨어','플랫폼']),('주식','AI',['AI 소프트웨어'])]},
    {'ticker':'VGT','name':'Vanguard Information Technology ETF','issuer':'Vanguard','index':'MSCI US IMI Information Technology 25/50','themes':[('주식','빅테크',['소프트웨어','플랫폼']),('주식','AI',['AI 소프트웨어'])]},
    {'ticker':'IGV','name':'iShares Expanded Tech-Software Sector ETF','issuer':'BlackRock','index':'S&P North American Expanded Technology Software','themes':[('주식','빅테크',['소프트웨어']),('주식','AI',['AI 소프트웨어'])]},
    {'ticker':'SKYY','name':'First Trust Cloud Computing ETF','issuer':'First Trust','index':'ISE CTA Cloud Computing','themes':[('주식','빅테크',['클라우드']),('주식','AI',['클라우드','AI 인프라'])]},
    {'ticker':'AIQ','name':'Global X Artificial Intelligence & Technology ETF','issuer':'Global X','index':'Indxx Artificial Intelligence & Big Data','themes':[('주식','AI',['생성형 AI','AI 소프트웨어','AI 플랫폼','AI 인프라'])]},
    {'ticker':'IRBO','name':'iShares Robotics and Artificial Intelligence Multisector ETF','issuer':'BlackRock','index':'NYSE FactSet Global Robotics and AI','themes':[('주식','AI',['생성형 AI','AI 소프트웨어']),('주식','로봇',['산업용 로봇','서비스 로봇','자동화'])]},
    {'ticker':'SMH','name':'VanEck Semiconductor ETF','issuer':'VanEck','index':'MVIS US Listed Semiconductor 25','themes':[('주식','반도체',['AI 반도체','파운드리','팹리스','반도체 장비'])]},
    {'ticker':'SOXX','name':'iShares Semiconductor ETF','issuer':'BlackRock','index':'NYSE Semiconductor','themes':[('주식','반도체',['AI 반도체','파운드리','팹리스','반도체 장비'])]},
    {'ticker':'SOXQ','name':'Invesco PHLX Semiconductor ETF','issuer':'Invesco','index':'PHLX Semiconductor Sector','themes':[('주식','반도체',['AI 반도체','파운드리','팹리스','반도체 장비'])]},
    {'ticker':'XSD','name':'SPDR S&P Semiconductor ETF','issuer':'State Street','index':'S&P Semiconductor Select Industry','themes':[('주식','반도체',['AI 반도체','팹리스','반도체 장비'])]},

    # 로봇 / 보안 / 양자 / 우주 / 방산
    {'ticker':'BOTZ','name':'Global X Robotics & Artificial Intelligence ETF','issuer':'Global X','index':'Indxx Global Robotics & AI Thematic','themes':[('주식','로봇',['산업용 로봇','서비스 로봇','자동화','로봇 부품']),('주식','AI',['AI 인프라'])]},
    {'ticker':'ROBO','name':'ROBO Global Robotics and Automation Index ETF','issuer':'ROBO Global','index':'ROBO Global Robotics and Automation','themes':[('주식','로봇',['산업용 로봇','서비스 로봇','자동화','로봇 부품'])]},
    {'ticker':'CIBR','name':'First Trust NASDAQ Cybersecurity ETF','issuer':'First Trust','index':'Nasdaq CTA Cybersecurity','themes':[('주식','사이버보안',['사이버보안','클라우드 보안','네트워크 보안'])]},
    {'ticker':'HACK','name':'Amplify Cybersecurity ETF','issuer':'Amplify','index':'ETFMG Prime Cyber Security','themes':[('주식','사이버보안',['사이버보안','클라우드 보안','네트워크 보안'])]},
    {'ticker':'QTUM','name':'Defiance Quantum ETF','issuer':'Defiance','index':'BlueStar Machine Learning and Quantum Computing','themes':[('주식','양자컴퓨팅',['양자컴퓨팅','차세대 컴퓨팅'])]},
    {'ticker':'ARKX','name':'ARK Space Exploration & Innovation ETF','issuer':'ARK Invest','index':'Active','themes':[('주식','우주·항공',['우주산업','위성','발사체','항공우주','드론'])]},
    {'ticker':'UFO','name':'Procure Space ETF','issuer':'ProcureAM','index':'S-Network Space','themes':[('주식','우주·항공',['우주산업','위성','발사체','항공우주'])]},
    {'ticker':'ITA','name':'iShares U.S. Aerospace & Defense ETF','issuer':'BlackRock','index':'Dow Jones U.S. Select Aerospace & Defense','themes':[('주식','방산',['미국 방산','항공우주 방산','미사일·전자전'])]},
    {'ticker':'XAR','name':'SPDR S&P Aerospace & Defense ETF','issuer':'State Street','index':'S&P Aerospace & Defense Select Industry','themes':[('주식','방산',['미국 방산','항공우주 방산','미사일·전자전'])]},
    {'ticker':'PPA','name':'Invesco Aerospace & Defense ETF','issuer':'Invesco','index':'SPADE Defense','themes':[('주식','방산',['미국 방산','항공우주 방산'])]},

    # 에너지 / 전력 / EV
    {'ticker':'URA','name':'Global X Uranium ETF','issuer':'Global X','index':'Solactive Global Uranium & Nuclear Components','themes':[('주식','원전·에너지',['원전','우라늄']),('원자재','산업금속',['우라늄'])]},
    {'ticker':'URNM','name':'Sprott Uranium Miners ETF','issuer':'Sprott','index':'North Shore Global Uranium Mining','themes':[('주식','원전·에너지',['원전','우라늄']),('원자재','산업금속',['우라늄'])]},
    {'ticker':'NLR','name':'VanEck Uranium and Nuclear ETF','issuer':'VanEck','index':'MVIS Global Uranium & Nuclear Energy','themes':[('주식','원전·에너지',['원전','우라늄'])]},
    {'ticker':'TAN','name':'Invesco Solar ETF','issuer':'Invesco','index':'MAC Global Solar Energy','themes':[('주식','원전·에너지',['태양광','신재생에너지']),('주식','클린테크',['재생에너지','친환경'])]},
    {'ticker':'FAN','name':'First Trust Global Wind Energy ETF','issuer':'First Trust','index':'ISE Clean Edge Global Wind Energy','themes':[('주식','원전·에너지',['풍력','신재생에너지']),('주식','클린테크',['재생에너지','친환경'])]},
    {'ticker':'ICLN','name':'iShares Global Clean Energy ETF','issuer':'BlackRock','index':'S&P Global Clean Energy Transition','themes':[('주식','원전·에너지',['신재생에너지']),('주식','클린테크',['친환경','탄소중립','재생에너지'])]},
    {'ticker':'XLE','name':'Energy Select Sector SPDR Fund','issuer':'State Street','index':'S&P Energy Select Sector','themes':[('주식','원전·에너지',['석유·가스','LNG'])]},
    {'ticker':'GRID','name':'First Trust NASDAQ Clean Edge Smart Grid Infrastructure ETF','issuer':'First Trust','index':'Nasdaq OMX Clean Edge Smart Grid Infrastructure','themes':[('주식','전력·그리드',['전력망','스마트그리드','전력 인프라','데이터센터 전력'])]},
    {'ticker':'PAVE','name':'Global X U.S. Infrastructure Development ETF','issuer':'Global X','index':'Indxx U.S. Infrastructure Development','themes':[('주식','산업재·인프라',['산업재','건설','인프라']),('주식','전력·그리드',['전력 인프라'])]},
    {'ticker':'DRIV','name':'Global X Autonomous & Electric Vehicles ETF','issuer':'Global X','index':'Solactive Autonomous & Electric Vehicles','themes':[('주식','전기차·배터리',['전기차','자율주행','충전 인프라'])]},
    {'ticker':'LIT','name':'Global X Lithium & Battery Tech ETF','issuer':'Global X','index':'Solactive Global Lithium','themes':[('주식','전기차·배터리',['배터리','리튬','배터리 소재']),('원자재','산업금속',['리튬'])]},
    {'ticker':'BATT','name':'Amplify Lithium & Battery Technology ETF','issuer':'Amplify','index':'EQM Lithium & Battery Technology','themes':[('주식','전기차·배터리',['배터리','리튬','배터리 소재'])]},

    # 헬스케어 / 금융 / 소비 / 게임 / 산업재
    {'ticker':'XLV','name':'Health Care Select Sector SPDR Fund','issuer':'State Street','index':'S&P Health Care Select Sector','themes':[('주식','바이오·헬스케어',['헬스케어 혁신','제약','의료기기'])]},
    {'ticker':'IBB','name':'iShares Biotechnology ETF','issuer':'BlackRock','index':'ICE Biotechnology','themes':[('주식','바이오·헬스케어',['바이오','유전체'])]},
    {'ticker':'XBI','name':'SPDR S&P Biotech ETF','issuer':'State Street','index':'S&P Biotechnology Select Industry','themes':[('주식','바이오·헬스케어',['바이오','유전체'])]},
    {'ticker':'IHI','name':'iShares U.S. Medical Devices ETF','issuer':'BlackRock','index':'Dow Jones U.S. Select Medical Equipment','themes':[('주식','바이오·헬스케어',['의료기기'])]},
    {'ticker':'XLF','name':'Financial Select Sector SPDR Fund','issuer':'State Street','index':'S&P Financial Select Sector','themes':[('주식','금융·핀테크',['은행','보험','자산운용'])]},
    {'ticker':'KBE','name':'SPDR S&P Bank ETF','issuer':'State Street','index':'S&P Banks Select Industry','themes':[('주식','금융·핀테크',['은행'])]},
    {'ticker':'KRE','name':'SPDR S&P Regional Banking ETF','issuer':'State Street','index':'S&P Regional Banks Select Industry','themes':[('주식','금융·핀테크',['은행'])]},
    {'ticker':'FINX','name':'Global X FinTech ETF','issuer':'Global X','index':'Indxx Global FinTech Thematic','themes':[('주식','금융·핀테크',['핀테크','디지털결제'])]},
    {'ticker':'BLOK','name':'Amplify Transformational Data Sharing ETF','issuer':'Amplify','index':'Active','themes':[('주식','금융·핀테크',['블록체인'])]},
    {'ticker':'XLP','name':'Consumer Staples Select Sector SPDR Fund','issuer':'State Street','index':'S&P Consumer Staples Select Sector','themes':[('주식','소비·브랜드',['필수소비재','음식료','글로벌 브랜드'])]},
    {'ticker':'XLY','name':'Consumer Discretionary Select Sector SPDR Fund','issuer':'State Street','index':'S&P Consumer Discretionary Select Sector','themes':[('주식','소비·브랜드',['임의소비재','여행·레저','글로벌 브랜드'])]},
    {'ticker':'ESPO','name':'VanEck Video Gaming and eSports ETF','issuer':'VanEck','index':'MVIS Global Video Gaming & eSports','themes':[('주식','게임·메타버스',['게임','e스포츠','디지털콘텐츠'])]},
    {'ticker':'HERO','name':'Global X Video Games & Esports ETF','issuer':'Global X','index':'Solactive Video Games & Esports','themes':[('주식','게임·메타버스',['게임','e스포츠','디지털콘텐츠'])]},
    {'ticker':'METV','name':'Roundhill Ball Metaverse ETF','issuer':'Roundhill','index':'Ball Metaverse','themes':[('주식','게임·메타버스',['메타버스','디지털콘텐츠'])]},
    {'ticker':'XLI','name':'Industrial Select Sector SPDR Fund','issuer':'State Street','index':'S&P Industrial Select Sector','themes':[('주식','산업재·인프라',['산업재','기계','인프라'])]},

    # 배당 / 스타일
    {'ticker':'SCHD','name':'Schwab U.S. Dividend Equity ETF','issuer':'Schwab','index':'Dow Jones U.S. Dividend 100','themes':[('주식','배당·스타일',['고배당','배당성장','퀄리티'])]},
    {'ticker':'VIG','name':'Vanguard Dividend Appreciation ETF','issuer':'Vanguard','index':'S&P U.S. Dividend Growers','themes':[('주식','배당·스타일',['배당성장','퀄리티'])]},
    {'ticker':'DGRO','name':'iShares Core Dividend Growth ETF','issuer':'BlackRock','index':'Morningstar US Dividend Growth','themes':[('주식','배당·스타일',['배당성장','퀄리티'])]},
    {'ticker':'VTV','name':'Vanguard Value ETF','issuer':'Vanguard','index':'CRSP US Large Cap Value','themes':[('주식','배당·스타일',['가치주'])]},
    {'ticker':'VUG','name':'Vanguard Growth ETF','issuer':'Vanguard','index':'CRSP US Large Cap Growth','themes':[('주식','배당·스타일',['성장주'])]},
    {'ticker':'QUAL','name':'iShares MSCI USA Quality Factor ETF','issuer':'BlackRock','index':'MSCI USA Sector Neutral Quality','themes':[('주식','배당·스타일',['퀄리티'])]},
    {'ticker':'MTUM','name':'iShares MSCI USA Momentum Factor ETF','issuer':'BlackRock','index':'MSCI USA Momentum SR Variant','themes':[('주식','배당·스타일',['모멘텀'])]},
    {'ticker':'USMV','name':'iShares MSCI USA Min Vol Factor ETF','issuer':'BlackRock','index':'MSCI USA Minimum Volatility','themes':[('주식','배당·스타일',['저변동성'])]},

    # 미국채 / 회사채 / 글로벌채
    {'ticker':'SGOV','name':'iShares 0-3 Month Treasury Bond ETF','issuer':'BlackRock','index':'ICE 0-3 Month US Treasury Securities','themes':[('채권','미국 국채',['초단기'])]},
    {'ticker':'BIL','name':'SPDR Bloomberg 1-3 Month T-Bill ETF','issuer':'State Street','index':'Bloomberg 1-3 Month U.S. Treasury Bill','themes':[('채권','미국 국채',['초단기'])]},
    {'ticker':'SHY','name':'iShares 1-3 Year Treasury Bond ETF','issuer':'BlackRock','index':'ICE U.S. Treasury 1-3 Year','themes':[('채권','미국 국채',['단기'])]},
    {'ticker':'IEF','name':'iShares 7-10 Year Treasury Bond ETF','issuer':'BlackRock','index':'ICE U.S. Treasury 7-10 Year','themes':[('채권','미국 국채',['중기'])]},
    {'ticker':'TLT','name':'iShares 20+ Year Treasury Bond ETF','issuer':'BlackRock','index':'ICE U.S. Treasury 20+ Year','themes':[('채권','미국 국채',['장기','초장기'])]},
    {'ticker':'EDV','name':'Vanguard Extended Duration Treasury ETF','issuer':'Vanguard','index':'Bloomberg US Treasury STRIPS 20-30 Year Equal Par Bond','themes':[('채권','미국 국채',['초장기'])]},
    {'ticker':'TIP','name':'iShares TIPS Bond ETF','issuer':'BlackRock','index':'ICE U.S. Treasury Inflation Linked','themes':[('채권','미국 국채',['물가연동채'])]},
    {'ticker':'LQD','name':'iShares iBoxx $ Investment Grade Corporate Bond ETF','issuer':'BlackRock','index':'Markit iBoxx USD Liquid Investment Grade','themes':[('채권','회사채',['투자등급','우량회사채'])]},
    {'ticker':'HYG','name':'iShares iBoxx $ High Yield Corporate Bond ETF','issuer':'BlackRock','index':'Markit iBoxx USD Liquid High Yield','themes':[('채권','회사채',['하이일드'])]},
    {'ticker':'EMB','name':'iShares J.P. Morgan USD Emerging Markets Bond ETF','issuer':'BlackRock','index':'J.P. Morgan EMBI Global Core','themes':[('채권','글로벌 채권',['신흥국 채권'])]},
    {'ticker':'BNDW','name':'Vanguard Total World Bond ETF','issuer':'Vanguard','index':'Bloomberg Global Aggregate Float Adjusted Composite','themes':[('채권','글로벌 채권',['글로벌 종합채권','선진국 채권'])]},

    # 원자재 / 리츠 / 자산배분
    {'ticker':'GLD','name':'SPDR Gold Shares','issuer':'State Street','index':'Gold Bullion','themes':[('원자재','귀금속',['금'])]},
    {'ticker':'IAU','name':'iShares Gold Trust','issuer':'BlackRock','index':'Gold Bullion','themes':[('원자재','귀금속',['금'])]},
    {'ticker':'SLV','name':'iShares Silver Trust','issuer':'BlackRock','index':'Silver Bullion','themes':[('원자재','귀금속',['은'])]},
    {'ticker':'USO','name':'United States Oil Fund','issuer':'USCF','index':'WTI Crude Oil Futures','themes':[('원자재','에너지',['원유'])]},
    {'ticker':'UNG','name':'United States Natural Gas Fund','issuer':'USCF','index':'Natural Gas Futures','themes':[('원자재','에너지',['천연가스'])]},
    {'ticker':'CPER','name':'United States Copper Index Fund','issuer':'USCF','index':'SummerHaven Copper Index','themes':[('원자재','산업금속',['구리'])]},
    {'ticker':'DBA','name':'Invesco DB Agriculture Fund','issuer':'Invesco','index':'DBIQ Diversified Agriculture','themes':[('원자재','농산물',['곡물','농산물'])]},
    {'ticker':'VNQ','name':'Vanguard Real Estate ETF','issuer':'Vanguard','index':'MSCI US Investable Market Real Estate 25/50','themes':[('리츠','글로벌 리츠',['미국 리츠'])]},
    {'ticker':'REET','name':'iShares Global REIT ETF','issuer':'BlackRock','index':'FTSE EPRA Nareit Global REITs','themes':[('리츠','글로벌 리츠',['글로벌 리츠','미국 리츠'])]},
    {'ticker':'AOR','name':'iShares Core Growth Allocation ETF','issuer':'BlackRock','index':'S&P Target Risk Growth','themes':[('혼합자산','자산배분',['주식+채권','멀티에셋'])]},
    {'ticker':'AOM','name':'iShares Core Moderate Allocation ETF','issuer':'BlackRock','index':'S&P Target Risk Moderate','themes':[('혼합자산','자산배분',['주식+채권','멀티에셋'])]},
    {'ticker':'RPAR','name':'RPAR Risk Parity ETF','issuer':'RPAR','index':'Risk Parity','themes':[('혼합자산','자산배분',['리스크패리티','멀티에셋'])]},
]


def _normalize_etf_identifier(value):
    s=str(value or '').strip()
    if s.isdigit():
        return s.zfill(6)
    return s.upper()


def _is_krx_etf_identifier(value):
    s=_normalize_etf_identifier(value)
    # KRX short codes can include letters (e.g. 0219B0, 0000Z0).
    # Explicit listing-market metadata and the local master take precedence.
    if re.fullmatch(r'[0-9][0-9A-Z]{5}',s):
        return True
    if s and db_available():
        try:
            with _db_connect() as conn:
                return conn.execute("SELECT 1 FROM etf_master WHERE etf_code=? LIMIT 1",(s,)).fetchone() is not None
        except Exception:
            pass
    return False


def _us_catalog_rows():
    rows=[]
    for rank,item in enumerate(US_ETF_CATALOG,1):
        for asset,sector,subs in item.get('themes',[]):
            rows.append({
                'etf_name':item['name'],
                'etf_code':item['ticker'],
                'issuer':item.get('issuer',''),
                'aum':None,
                'turnover':None,
                'fee':None,
                'index_name':item.get('index',''),
                'as_of':'실시간 조회',
                'theme_score':25.0,
                'match_evidence':'미국상장 ETF 테마 분류',
                'listing_market':'미국',
                '_asset':asset,
                '_sector':sector,
                '_subs':subs,
                '_rank':rank,
            })
    return pd.DataFrame(rows)


def search_us_etf_catalog(region,asset,sector,subsector):
    if region!='해외자산':
        return pd.DataFrame()
    df=_us_catalog_rows()
    if df.empty:
        return pd.DataFrame()
    q=df[(df['_asset']==asset)&(df['_sector']==sector)].copy()
    if subsector!='전체':
        q=q[q['_subs'].apply(lambda xs: subsector in (xs or []))]
    if q.empty:
        return pd.DataFrame()
    q=q.sort_values(['_rank','etf_code']).drop_duplicates('etf_code',keep='first')
    return q[[
        'etf_name','etf_code','issuer','aum','turnover','fee','index_name','as_of',
        'theme_score','match_evidence','listing_market'
    ]].reset_index(drop=True)


def get_us_etf_catalog_item(ticker):
    t=str(ticker or '').strip().upper()
    for item in US_ETF_CATALOG:
        if item.get('ticker','').upper()==t:
            return dict(item)
    return {}


@st.cache_data(ttl=3600,show_spinner=False)
def search_us_etf_yahoo(query_text):
    """Yahoo/yfinance 검색으로 카탈로그 밖 미국상장 ETF도 빠른검색에 보완."""
    key=str(query_text or '').strip()
    if not key:
        return pd.DataFrame()
    try:
        yf=_import_yfinance()
        quotes=yf.Search(
            key,max_results=20,news_count=0,lists_count=0,
            include_cb=False,include_nav_links=False,include_research=False,
            enable_fuzzy_query=True,raise_errors=False
        ).quotes
    except Exception:
        return pd.DataFrame()

    rows=[]
    us_exchange_codes={'NMS','NGM','NCM','NYQ','PCX','ASE','BTS','NAS','NYSE','NASDAQ','ARCA'}
    for q in quotes or []:
        if str(q.get('quoteType','')).upper()!='ETF':
            continue
        symbol=str(q.get('symbol','')).strip().upper()
        exch=str(q.get('exchange','')).strip().upper()
        exch_disp=str(q.get('exchDisp','')).strip()
        if not symbol:
            continue
        is_us=(exch in us_exchange_codes) or any(x in exch_disp.lower() for x in ['nasdaq','nyse','arca','cboe'])
        if not is_us:
            continue
        name=str(q.get('longname') or q.get('shortname') or symbol).strip()
        rows.append({
            'etf_name':name,'etf_code':symbol,'issuer':'','aum':None,'turnover':None,
            'fee':None,'index_name':'','as_of':'Yahoo 검색','listing_market':'미국'
        })
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).drop_duplicates('etf_code',keep='first').reset_index(drop=True)


def search_etf_direct(query_text):
    """ETF 자체를 코드/티커/이름으로 빠르게 검색: KRX 로컬 DB + 미국상장 대표 ETF."""
    key=str(query_text or '').strip()
    if not key:
        return pd.DataFrame()
    key_n=key.lower().replace(' ','')
    parts=[]

    # KRX 로컬 ETF
    if db_available():
        try:
            m=load_master_db(db_token()).copy()
            if not m.empty:
                code_s=m['etf_code'].fillna('').astype(str)
                name_s=m['etf_name'].fillna('').astype(str)
                mask=(
                    code_s.str.lower().str.replace(' ','',regex=False).str.contains(key_n,regex=False)
                    | name_s.str.lower().str.replace(' ','',regex=False).str.contains(key_n,regex=False)
                )
                k=m.loc[mask,[c for c in ['etf_name','etf_code','issuer','aum','turnover','fee','index_name','as_of'] if c in m.columns]].copy()
                if not k.empty:
                    k['listing_market']='KRX'
                    parts.append(k.head(50))
        except Exception:
            pass

    # 미국상장 ETF 카탈로그
    us=[]
    for rank,item in enumerate(US_ETF_CATALOG,1):
        hay=f"{item.get('ticker','')} {item.get('name','')} {item.get('issuer','')} {item.get('index','')}".lower().replace(' ','')
        if key_n in hay:
            us.append({
                'etf_name':item['name'],'etf_code':item['ticker'],'issuer':item.get('issuer',''),
                'aum':None,'turnover':None,'fee':None,'index_name':item.get('index',''),
                'as_of':'실시간 조회','listing_market':'미국','_rank':rank
            })
    if us:
        u=pd.DataFrame(us).sort_values('_rank').drop(columns=['_rank'])
        parts.append(u)

    # 카탈로그에 없는 미국 ETF도 yfinance Search로 보완
    try:
        live_us=search_us_etf_yahoo(key)
        if isinstance(live_us,pd.DataFrame) and not live_us.empty:
            parts.append(live_us)
    except Exception:
        pass

    if not parts:
        return pd.DataFrame()
    out=pd.concat(parts,ignore_index=True,sort=False)
    out=out.drop_duplicates(subset=['listing_market','etf_code'],keep='first')
    # 티커/코드 정확일치를 맨 위로
    code_norm=out['etf_code'].fillna('').astype(str).str.lower()
    out['_exact']=(code_norm==key.lower()).astype(int)
    out=out.sort_values(['_exact','listing_market','etf_name'],ascending=[False,True,True]).drop(columns=['_exact'])
    return out.reset_index(drop=True)


def _import_yfinance():
    try:
        import yfinance as yf
        return yf
    except ModuleNotFoundError as e:
        raise RuntimeError(
            '미국상장 ETF 조회에는 yfinance가 필요합니다. '
            'requirements.txt에 yfinance>=0.2.50 을 추가한 뒤 Streamlit Cloud를 재부팅해 주세요.'
        ) from e


@st.cache_data(ttl=1800,show_spinner=False)
def get_us_etf_price_history(ticker,period_label):
    yf=_import_yfinance()
    period_map={'1개월':'1mo','3개월':'3mo','6개월':'6mo','1년':'1y'}
    t=yf.Ticker(str(ticker).upper())
    df=t.history(period=period_map.get(period_label,'6mo'),auto_adjust=False)
    if df is None or df.empty or 'Close' not in df.columns:
        return pd.DataFrame()
    out=df.reset_index().copy()
    date_col='Date' if 'Date' in out.columns else out.columns[0]
    out[date_col]=pd.to_datetime(out[date_col],errors='coerce')
    out['Close']=pd.to_numeric(out['Close'],errors='coerce')
    out=out.dropna(subset=[date_col,'Close'])
    return out.rename(columns={date_col:'날짜','Close':'종가'})[['날짜','종가']]


def _get_us_etf_holdings_yahoo(ticker):
    yf=_import_yfinance()
    t=yf.Ticker(str(ticker).upper())
    try:
        funds=t.funds_data
        top=funds.top_holdings if funds is not None else None
    except Exception as e:
        return {'rows':[],'error':str(e)}

    if top is None or getattr(top,'empty',True):
        return {'rows':[],'error':'상위 구성종목 데이터가 비어 있습니다.'}

    df=top.copy().reset_index()
    # yfinance 표준 형태: index=Symbol, columns=['Name','Holding Percent']
    symbol_col=None
    for c in ['Symbol','symbol','index']:
        if c in df.columns:
            symbol_col=c; break
    if symbol_col is None:
        symbol_col=df.columns[0]
    name_col='Name' if 'Name' in df.columns else None
    weight_col='Holding Percent' if 'Holding Percent' in df.columns else None
    if weight_col is None:
        for c in df.columns:
            if 'holding' in str(c).lower() and 'percent' in str(c).lower():
                weight_col=c; break
    if name_col is None:
        name_col=symbol_col
    if weight_col is None:
        return {'rows':[],'error':f'구성비중 컬럼을 찾지 못했습니다: {list(df.columns)}'}

    out=pd.DataFrame({
        '종목코드':df[symbol_col].astype(str),
        '구성종목':df[name_col].astype(str),
        '비중(%)':pd.to_numeric(df[weight_col],errors='coerce')
    }).dropna(subset=['비중(%)'])
    if not out.empty and float(out['비중(%)'].max())<=1.0:
        out['비중(%)']=out['비중(%)']*100.0
    out=out.sort_values('비중(%)',ascending=False).reset_index(drop=True)
    return {'rows':out.to_dict('records'),'error':''}



def _parse_public_us_holdings(html):
    """외부 ETF 공개자료 표에서 심볼, 구성종목명, 비중을 추출한다."""
    parser=_ETFHTMLTableParser()
    parser.feed(html or '')
    all_rows=[]
    for table in parser.tables:
        for header_at,head in enumerate(table[:5]):
            norm=[re.sub(r'[^a-z0-9%]', '',str(x).lower()) for x in head]
            def idx(names):
                return next((i for i,x in enumerate(norm) if x in names),None)
            sym=idx({'symbol','ticker'})
            name=idx({'fundname','name','holdingname'})
            weight=idx({'weight','weight%','weightweight','weight%weight','%ofassets','percentofassets'})
            if any(x is None for x in (sym,name,weight)):
                continue
            rows=[]
            for record in table[header_at+1:]:
                if len(record)<=max(sym,name,weight):
                    continue
                code=str(record[sym]).upper().strip()
                title=' '.join(str(record[name]).split())
                n=re.search(r'\d+(?:\.\d+)?',str(record[weight]).replace(',',''))
                if not n or not re.fullmatch(r'[A-Z0-9.\-]{1,12}',code):
                    continue
                pct=float(n.group())
                if title and 0 < pct <=100:
                    rows.append({'종목코드':code,'구성종목':title,'비중(%)':pct})
            if len(rows)>=3:
                all_rows.append(rows)
    if not all_rows:
        return []
    df=pd.DataFrame(max(all_rows,key=len))
    df=df.drop_duplicates(subset=['종목코드']).sort_values('비중(%)',ascending=False)
    return df.to_dict('records')


def _get_public_us_holdings(ticker):
    symbol=str(ticker).strip().upper()
    sources=[]
    if symbol=='SCHD':
        sources.append(('Schwab 공식 운용사',
                        'https://www.schwabassetmanagement.com/allholdings/schd'))
    sources.append(('StockAnalysis / Finnhub 공개자료',
                    f'https://stockanalysis.com/etf/{symbol.lower()}/holdings/'))
    errors=[]
    for name,url in sources:
        try:
            response=requests.get(url,timeout=10,headers={
                'User-Agent':'Mozilla/5.0',
                'Accept':'text/html,application/xhtml+xml',
                'Accept-Language':'en-US,en;q=0.9'})
            if response.status_code!=200:
                errors.append(f'{name}: HTTP {response.status_code}')
                continue
            rows=_parse_public_us_holdings(response.text)
            if rows:
                return {'rows':rows,'error':'','source':name,'source_url':url}
            errors.append(f'{name}: 구성종목 표가 없음')
        except Exception as e:
            errors.append(f'{name}: {type(e).__name__}')
    return {'rows':[],'error':' / '.join(errors)}


@st.cache_data(ttl=1800,show_spinner=False)
def get_us_etf_holdings(ticker):
    yahoo=_get_us_etf_holdings_yahoo(ticker)
    if yahoo.get('rows'):
        yahoo['source']='Yahoo Finance / yfinance'
        return yahoo
    alternative=_get_public_us_holdings(ticker)
    if alternative.get('rows'):
        return alternative
    error='Yahoo: '+str(yahoo.get('error') or '구성종목 없음')
    extra=alternative.get('error')
    if extra:
        error+=' / 다른 공개출처: '+extra
    return {'rows':[],'error':error}


def render_us_etf_detail(ticker,key_prefix='us_detail'):
    code=str(ticker or '').strip().upper()
    meta=get_us_etf_catalog_item(code)
    etf_name=meta.get('name') or st.session_state.get('selected_etf_name') or code

    st.markdown('---')
    st.subheader(f'🇺🇸 {etf_name} · {code}')
    st.caption('미국 상장 ETF · 가격과 상위 구성종목은 Yahoo Finance/yfinance 공개 데이터를 선택 시 조회합니다.')

    info_cols=st.columns(4)
    info_cols[0].metric('티커',code)
    info_cols[1].metric('상장시장','미국')
    info_cols[2].metric('운용사',str(meta.get('issuer') or '-')[:22])
    info_cols[3].metric('추종지수',str(meta.get('index') or '-')[:28])

    chart_col,holding_col=st.columns([1.2,1],gap='medium')
    with chart_col:
        st.markdown('#### 가격 차트')
        period=st.radio(
            '조회기간',['1개월','3개월','6개월','1년'],index=2,horizontal=True,
            key=f'{key_prefix}_period_{code}'
        )
        try:
            with st.spinner(f'{code} 가격 데이터를 불러오는 중...'):
                p=get_us_etf_price_history(code,period)
            if p.empty:
                st.info('해당 기간의 가격 데이터를 불러오지 못했습니다.')
            else:
                p=p.dropna().sort_values('날짜')
                last=float(p['종가'].iloc[-1])
                prev=float(p['종가'].iloc[-2]) if len(p)>=2 else last
                change=((last/prev)-1)*100 if prev else 0.0
                m1,m2=st.columns(2)
                m1.metric('최근 종가',f'${last:,.2f}',f'{change:+.2f}%')
                m2.metric('조회 데이터',f'{len(p):,}일')
                st.altair_chart(
                    alt.Chart(p).mark_line(color='#008878').encode(
                        x=alt.X('날짜:T',title='날짜'),
                        y=alt.Y('종가:Q',title='종가 (USD)',scale=alt.Scale(zero=False)),
                        tooltip=[alt.Tooltip('날짜:T'),alt.Tooltip('종가:Q',format=',.2f')]
                    ).properties(height=390,background='white').configure_axis(
                        labelColor='#536F64',titleColor='#203D35',gridColor='#E1EBE6'
                    ).configure_view(stroke='#CFDFD9').interactive(),
                    use_container_width=True,theme=None
                )
                st.caption(f"{p['날짜'].min():%Y-%m-%d} ~ {p['날짜'].max():%Y-%m-%d} · USD")
        except Exception as e:
            st.warning(f'미국 ETF 가격 조회 실패: {e}')

    with holding_col:
        st.markdown('#### 주요 구성종목')
        try:
            with st.spinner(f'{code} 상위 구성종목을 불러오는 중...'):
                h=get_us_etf_holdings(code)
            rows=h.get('rows') or []
            if not rows:
                st.warning('Yahoo Finance 접근 제한 또는 대체 공개자료 조회 실패로 구성종목을 표시하지 못했습니다.')
                if h.get('error'):
                    st.caption(f"조회 오류: {h.get('error')}")
                if code=='SCHD':
                    st.link_button('Schwab 공식 구성종목 직접 확인',
                                   'https://www.schwabassetmanagement.com/allholdings/schd')
                else:
                    st.caption('공개 데이터 제공처의 응답이 복구되면 다시 조회할 수 있습니다.')
            else:
                hd=pd.DataFrame(rows)
                top=hd.head(10).copy()
                st.altair_chart(
                    alt.Chart(top).mark_bar(color='#008878').encode(
                        x=alt.X('비중(%):Q',title='편입비중 (%)',axis=alt.Axis(format='.1f')),
                        y=alt.Y('구성종목:N',sort='-x',title=None,axis=alt.Axis(labelLimit=150)),
                        tooltip=['종목코드','구성종목',alt.Tooltip('비중(%):Q',format='.2f')]
                    ).properties(height=300,background='white').configure_axis(
                        labelColor='#536F64',titleColor='#203D35',gridColor='#E1EBE6'
                    ).configure_view(stroke='#CFDFD9'),
                    use_container_width=True,theme=None
                )
                st.dataframe(
                    hd,use_container_width=True,hide_index=True,height=420,
                    column_config={'비중(%)':st.column_config.NumberColumn(format='%.2f%%')}
                )
                st.caption(f"구성종목 출처: {h.get('source','Yahoo Finance / yfinance')} · 공시 기준일은 원문에서 확인하세요.")
                if h.get('source_url'):
                    st.link_button('구성종목 데이터 원문 확인',h['source_url'])
        except Exception as e:
            st.warning(f'미국 ETF 구성종목 조회 실패: {e}')


# =========================================================
# AUTO THEME MAPPING
# ETF명 + 추종지수 + 구성종목명/비중을 이용한 로컬 규칙 기반 자동 매핑
# =========================================================

THEME_RULES_VERSION='2026-09-30-v2'

THEME_KEYWORDS={
    '반도체':['반도체','semiconductor','semicon','chip','sox'],
    '메모리':['메모리','memory','dram','nand'],
    'HBM':['hbm','high bandwidth memory'],
    'AI 반도체':['ai반도체','ai semiconductor','gpu','npu','accelerator','엔비디아','nvidia'],
    '파운드리':['파운드리','foundry','tsmc'],
    '팹리스':['팹리스','fabless'],
    '반도체 장비':['반도체장비','semiconductor equipment','asml','한미반도체','hpsp','원익ips','유진테크','주성엔지니어링'],
    '반도체 소재·부품':['반도체소재','반도체부품','소부장','wafer','웨이퍼','솔브레인','isc'],
    '후공정·패키징':['후공정','패키징','packaging','osat','테스트소켓','test socket'],
    '전력반도체':['전력반도체','power semiconductor','sic','gan'],

    '2차전지':['2차전지','이차전지','배터리','battery','리튬','lithium'],
    '배터리 셀':['배터리셀','battery cell','lg에너지솔루션','삼성sdi','sk온'],
    '양극재':['양극재','cathode','에코프로비엠','포스코퓨처엠','엘앤에프'],
    '음극재':['음극재','anode'],
    '전해질':['전해질','electrolyte'],
    '분리막':['분리막','separator'],
    '동박':['동박','copper foil','skc'],
    '배터리 장비':['배터리장비','battery equipment','피엔티','윤성에프앤씨'],
    '폐배터리·리사이클링':['폐배터리','리사이클','recycling','recycle'],
    'ESS/BESS':['ess','bess','에너지저장','energy storage'],

    'AI':['인공지능','artificial intelligence','generative ai','생성형ai','ai반도체','ai소프트웨어','ai플랫폼','ai인프라'],
    '생성형 AI':['생성형ai','generative ai','llm','chatgpt'],
    'AI 소프트웨어':['ai소프트웨어','ai software','software'],
    'AI 플랫폼':['ai플랫폼','ai platform'],
    'AI 인프라':['ai인프라','ai infrastructure','gpu','accelerator'],
    '데이터센터':['데이터센터','data center','datacenter'],
    '클라우드':['클라우드','cloud'],
    'AI 전력수요':['ai전력','전력수요','power demand','data center power'],

    '로봇':['로봇','robot','robotics','휴머노이드','humanoid'],
    '휴머노이드':['휴머노이드','humanoid','레인보우로보틱스'],
    '협동로봇':['협동로봇','cobot','두산로보틱스'],
    '산업용 로봇':['산업용로봇','industrial robot'],
    '서비스 로봇':['서비스로봇','service robot','로보티즈'],
    '감속기':['감속기','reducer','gearbox','에스피지'],
    '모터·액추에이터':['모터','motor','액추에이터','actuator','하이젠알앤엠'],
    '센서·비전':['센서','sensor','비전','vision'],
    '로봇 자동화':['로봇자동화','automation','factory automation'],

    '자동차·모빌리티':['자동차','완성차','모빌리티','mobility','자율주행','전기차'],
    '완성차':['완성차','현대차','기아','automaker'],
    '전기차':['전기차','electric vehicle','tesla','테슬라'],
    '자동차 부품':['자동차부품','auto parts','현대모비스'],
    '자율주행':['자율주행','autonomous driving','self driving'],
    'ADAS':['adas','첨단운전자'],
    '전장':['전장','automotive electronics'],
    '스마트카':['스마트카','smart car','connected car'],
    '수소차':['수소차','fuel cell vehicle'],

    '전력·전기기기':['전력','전기기기','변압기','전선','그리드','grid'],
    '전력·그리드':['전력','그리드','grid','power infrastructure','변압기'],
    '변압기':['변압기','transformer','hd현대일렉트릭','효성중공업','제룡전기'],
    '배전기기':['배전','distribution equipment','ls electric'],
    '전선':['전선','cable','대한전선','일진전기'],
    '전력망·그리드':['전력망','power grid','grid'],
    '스마트그리드':['스마트그리드','smart grid'],
    '전력 인프라':['전력인프라','power infrastructure'],
    '데이터센터 전력':['데이터센터전력','data center power'],

    '원전·에너지':['원전','원자력','nuclear','smr','우라늄','uranium','태양광','solar','풍력','wind','수소','hydrogen','에너지'],
    '원전':['원전','원자력','nuclear'],
    'SMR':['smr','소형모듈원전','small modular reactor'],
    '원전 기자재':['원전기자재','두산에너빌리티','한전기술','한전kps','비에이치아이'],
    '태양광':['태양광','solar'],
    '풍력':['풍력','wind'],
    '수소':['수소','hydrogen'],
    'LNG':['lng','천연가스','natural gas'],
    '우라늄':['우라늄','uranium'],
    '신재생에너지':['신재생','renewable'],

    '방산·우주항공':['방산','국방','defense','defence','항공우주','aerospace','우주','space'],
    '방산':['방산','defense','defence','한화에어로스페이스','lig넥스원','현대로템'],
    '항공우주':['항공우주','aerospace','한국항공우주'],
    '미사일':['미사일','missile','lig넥스원'],
    '지상무기':['지상무기','현대로템'],
    '레이더·전자전':['레이더','radar','전자전','한화시스템'],
    '위성':['위성','satellite'],
    '우주산업':['우주','space'],
    '조선·함정':['함정','naval','한화오션','hd현대중공업'],

    '조선·해운':['조선','해운','shipbuilding','shipping','선박'],
    '조선':['조선','shipbuilding','hd한국조선해양','hd현대중공업','한화오션','삼성중공업'],
    '조선 기자재':['조선기자재','ship equipment'],
    'LNG선':['lng선','lng carrier'],
    '친환경 선박':['친환경선박','green ship'],
    '해운':['해운','shipping','hmm'],
    '물류':['물류','logistics','cj대한통운'],
    '항만':['항만','port'],

    '바이오·헬스케어':['바이오','bio','제약','pharma','헬스케어','healthcare','의료'],
    '제약':['제약','pharma','유한양행'],
    '바이오':['바이오','bio','삼성바이오로직스','셀트리온','알테오젠'],
    '바이오시밀러':['바이오시밀러','biosimilar','셀트리온'],
    'CDMO·CMO':['cdmo','cmo','삼성바이오로직스'],
    '의료기기':['의료기기','medical device'],
    '진단':['진단','diagnostic'],
    '디지털헬스':['디지털헬스','digital health'],
    '비만·당뇨':['비만','obesity','당뇨','diabetes'],

    '인터넷·플랫폼':['인터넷','platform','플랫폼','naver','카카오','이커머스'],
    '인터넷 플랫폼':['인터넷플랫폼','naver','카카오','platform'],
    '검색·포털':['검색','포털','search','naver'],
    '핀테크':['핀테크','fintech','카카오페이'],
    '이커머스':['이커머스','ecommerce','e-commerce','쿠팡','coupang'],
    '광고·마케팅':['광고','advertising','marketing'],

    '게임·콘텐츠':['게임','gaming','콘텐츠','content','엔터','entertainment','k-pop','웹툰'],
    '게임':['게임','gaming','크래프톤','엔씨소프트','넷마블','펄어비스'],
    '웹툰·웹소설':['웹툰','webtoon','웹소설'],
    '엔터테인먼트':['엔터','entertainment','하이브','jyp','sm엔터'],
    'K-POP':['k-pop','kpop','하이브','jyp'],
    '미디어·방송':['미디어','media','방송'],
    '영화·드라마':['영화','드라마','movie','drama'],
    '콘텐츠 플랫폼':['콘텐츠플랫폼','content platform'],

    '금융':['금융','은행','bank','증권','보험','financial'],
    '은행':['은행','bank','kb금융','신한지주','하나금융지주','우리금융지주'],
    '증권':['증권','securities','미래에셋증권','한국금융지주'],
    '보험':['보험','insurance','삼성생명','삼성화재'],
    '카드·결제':['결제','payment','card'],
    '고배당 금융':['고배당금융','금융고배당'],

    '소비재':['소비','consumer','화장품','cosmetic','뷰티','beauty','음식료','food','유통','retail','여행'],
    '화장품':['화장품','cosmetic','아모레퍼시픽','lg생활건강','코스맥스','한국콜마'],
    'K-뷰티':['k-beauty','k뷰티','화장품'],
    '음식료':['음식료','food','삼양식품','농심','오리온','cj제일제당'],
    '여행·레저':['여행','레저','travel','leisure'],
    '호텔':['호텔','hotel'],

    '건설·인프라':['건설','construction','인프라','infrastructure','시멘트','건설기계'],
    '산업재·인프라':['산업재','industrial','인프라','infrastructure','건설','기계'],
    '산업재·기계':['산업재','산업기계','기계','machinery','스마트팩토리','중공업'],
    '화학·소재':['화학','chemical','소재','materials','철강','steel','희토류','rare earth'],
    '운송·물류':['운송','물류','transport','logistics','항공','해운'],
    '친환경·ESG':['esg','친환경','탄소중립','green','clean','재생에너지'],
    '클린테크':['cleantech','clean tech','친환경','탄소중립','renewable'],
    '농업·식품':['농업','agriculture','식품','food','곡물','비료','사료'],

    '미국 대표지수':['s&p500','sp500','nasdaq100','나스닥100','dow','다우','russell','러셀'],
    'S&P500':['s&p500','s&p 500','sp500'],
    'NASDAQ100':['nasdaq100','nasdaq 100','나스닥100'],
    '다우30':['dow30','dow 30','다우30'],
    '러셀2000':['russell2000','russell 2000','러셀2000'],

    '글로벌·국가':['글로벌','global','world','msci','중국','china','일본','japan','인도','india','베트남','vietnam','유럽','europe','대만','taiwan','신흥국'],
    '빅테크':['빅테크','bigtech','big tech','magnificent','매그니피센트','fang'],
    'Magnificent 7':['magnificent 7','magnificent7','매그니피센트7','m7'],
    '플랫폼':['platform','플랫폼'],
    '소프트웨어':['software','소프트웨어'],
    '인터넷':['internet','인터넷'],
    '전자상거래':['ecommerce','e-commerce','전자상거래'],

    '사이버보안':['cybersecurity','cyber security','사이버보안'],
    '클라우드 보안':['cloud security','클라우드보안'],
    '네트워크 보안':['network security','네트워크보안'],
    '양자컴퓨팅':['quantum computing','양자컴퓨팅','quantum'],
    '양자통신':['quantum communication','양자통신'],

    '배당·가치':['고배당','배당','dividend','밸류업','value','가치','저변동','퀄리티'],
    '배당·스타일':['고배당','배당','dividend','배당성장','quality','value','momentum','저변동'],
    '고배당':['고배당','high dividend'],
    '배당성장':['배당성장','dividend growth'],
    '저변동성':['저변동','low volatility'],
    '가치주':['가치','value'],
    '퀄리티':['퀄리티','quality'],
    '밸류업':['밸류업','value up'],
    '성장주':['성장','growth'],
    '모멘텀':['모멘텀','momentum'],
    '코스피200':['코스피200','kospi200'],
    '코스닥150':['코스닥150','kosdaq150'],
}

# 대표 구성종목 → 산업/세부분야 보강 규칙
COMPANY_THEME_HINTS={
    '삼성전자':[('반도체','메모리'),('AI','AI 반도체')],
    'sk하이닉스':[('반도체','메모리'),('반도체','HBM'),('AI','AI 반도체')],
    '한미반도체':[('반도체','반도체 장비'),('반도체','HBM')],
    'hpsp':[('반도체','반도체 장비')],
    '원익ips':[('반도체','반도체 장비')],
    'lg에너지솔루션':[('2차전지','배터리 셀')],
    '삼성sdi':[('2차전지','배터리 셀')],
    '에코프로비엠':[('2차전지','양극재')],
    '포스코퓨처엠':[('2차전지','양극재')],
    '레인보우로보틱스':[('로봇','휴머노이드')],
    '두산로보틱스':[('로봇','협동로봇')],
    '로보티즈':[('로봇','서비스 로봇')],
    '에스피지':[('로봇','감속기')],
    '하이젠알앤엠':[('로봇','모터·액추에이터')],
    'hd현대일렉트릭':[('전력·전기기기','변압기')],
    '효성중공업':[('전력·전기기기','변압기')],
    '제룡전기':[('전력·전기기기','변압기')],
    '두산에너빌리티':[('원전·에너지','원전 기자재')],
    '한전기술':[('원전·에너지','원전 기자재')],
    '한전kps':[('원전·에너지','원전 기자재')],
    '한화에어로스페이스':[('방산·우주항공','방산')],
    'lig넥스원':[('방산·우주항공','미사일')],
    '한국항공우주':[('방산·우주항공','항공우주')],
    '현대로템':[('방산·우주항공','지상무기')],
    '한화시스템':[('방산·우주항공','레이더·전자전')],
    'hd한국조선해양':[('조선·해운','조선')],
    'hd현대중공업':[('조선·해운','조선')],
    '한화오션':[('조선·해운','조선')],
    '삼성중공업':[('조선·해운','조선')],
    '삼성바이오로직스':[('바이오·헬스케어','CDMO·CMO'),('바이오·헬스케어','바이오')],
    '셀트리온':[('바이오·헬스케어','바이오시밀러')],
    '유한양행':[('바이오·헬스케어','제약')],
    'naver':[('인터넷·플랫폼','인터넷 플랫폼'),('AI','AI 플랫폼')],
    '카카오':[('인터넷·플랫폼','인터넷 플랫폼')],
    '크래프톤':[('게임·콘텐츠','게임')],
    '하이브':[('게임·콘텐츠','K-POP')],
    'kb금융':[('금융','은행')],
    '신한지주':[('금융','은행')],
    '하나금융지주':[('금융','은행')],
    '아모레퍼시픽':[('소비재','화장품')],
    '코스맥스':[('소비재','화장품')],
    '한국콜마':[('소비재','화장품')],
    'nvidia':[('AI','AI 반도체'),('반도체','AI 반도체')],
    '엔비디아':[('AI','AI 반도체'),('반도체','AI 반도체')],
    'tsmc':[('반도체','파운드리')],
    'asml':[('반도체','반도체 장비')],
    'amd':[('반도체','AI 반도체')],
    'microsoft':[('AI','AI 소프트웨어'),('빅테크','소프트웨어')],
    'alphabet':[('AI','AI 플랫폼'),('빅테크','플랫폼')],
    'amazon':[('AI','클라우드'),('빅테크','전자상거래')],
    'meta platforms':[('AI','AI 플랫폼'),('빅테크','플랫폼')],
    'tesla':[('전기차·배터리','전기차')],
}


def _norm_theme_text(value):
    s=str(value or '').lower()
    s=s.replace('&',' and ')
    return re.sub(r'[\s_\-·/,+()\[\]{}:;.%]+','',s)


def _theme_keywords(label):
    vals=[label]
    vals.extend(THEME_KEYWORDS.get(label,[]))
    # 복합 라벨은 각 단어도 보조 키워드로 사용
    for v in re.split(r'[·/+]',str(label)):
        if len(v.strip())>=2:
            vals.append(v.strip())
    out=[]
    seen=set()
    for v in vals:
        n=_norm_theme_text(v)
        if n and n not in seen:
            out.append(n)
            seen.add(n)
    return out


def _infer_region_asset(etf_name,index_name):
    n=_norm_theme_text(f'{etf_name} {index_name}')

    overseas=[
        '미국','s&p','sp500','nasdaq','나스닥','dow','다우','russell','러셀',
        'global','글로벌','world','msci','china','중국','japan','일본','india','인도',
        'vietnam','베트남','europe','유럽','taiwan','대만','emerging','신흥국',
        '해외','treasury','미국채'
    ]
    region='해외자산' if any(_norm_theme_text(x) in n for x in overseas) else '국내자산'

    if any(_norm_theme_text(x) in n for x in ['리츠','reit']):
        asset='리츠'
    elif any(_norm_theme_text(x) in n for x in [
        '채권','국고채','국채','회사채','통안채','bond','treasury','하이일드'
    ]):
        asset='채권'
    elif any(_norm_theme_text(x) in n for x in [
        '원자재','commodity','gold','골드','silver','원유','oil','천연가스','구리','copper'
    ]):
        asset='원자재'
    elif any(_norm_theme_text(x) in n for x in ['혼합','자산배분','멀티에셋','multiasset']):
        asset='혼합자산'
    else:
        asset='주식'

    if asset not in TREE.get(region,{}):
        asset='주식'
    return region,asset


# V0.1 샘플 스키마. 실제 ETF 결과는 다음 단계의 수집 DB가 연결되기 전에는 생성하지 않는다.
ETF_COLUMNS=['etf_code','etf_name','issuer','asset_region','asset_class','sector','subsector','aum','turnover','fee','index_name','as_of','source','collected_at']
HOLDING_COLUMNS=['etf_code','holding_code','holding_name','weight','quantity','as_of','source','collected_at']

from datetime import timedelta
from pathlib import Path
import json, time, inspect

DATA_DIR=Path(__file__).resolve().parent/'data'
DATA_DIR.mkdir(exist_ok=True)
MASTER_FILE=DATA_DIR/'etf_master.csv'
HOLDINGS_FILE=DATA_DIR/'etf_holdings.csv'
STATUS_FILE=DATA_DIR/'collection_status.json'
DB_FILE=DATA_DIR/'etf_finder.db'

def _secret_or_env(name):
    return _etf_setting(name)

def _import_pykrx():
    # KRX 로그인 정보는 .streamlit/secrets.toml 또는 Streamlit Cloud Secrets에서 자동 사용.
    krx_id=_secret_or_env('KRX_ID')
    krx_pw=_secret_or_env('KRX_PW')
    if not krx_id or not krx_pw:
        raise RuntimeError(
            'KRX 로그인 정보가 없습니다. '
            '로컬은 .streamlit/secrets.toml, Streamlit Cloud는 App Settings → Secrets에 '
            'KRX_ID와 KRX_PW를 저장해 주세요.'
        )

    os.environ['KRX_ID']=krx_id
    os.environ['KRX_PW']=krx_pw

    try:
        import pykrx
        from pykrx import stock
        ver=getattr(pykrx,'__version__',getattr(pykrx,'version',''))
        return stock, f'pykrx {ver}'.strip()
    except ModuleNotFoundError as e:
        raise RuntimeError(
            'pykrx가 현재 Streamlit Cloud 환경에 설치되지 않았습니다. '
            'GitHub 저장소에서 app.py와 requirements.txt가 같은 폴더에 있는지 확인한 뒤 '
            'Streamlit Cloud를 재부팅(Reboot)해 주세요. '
            'requirements.txt에는 pykrx==1.2.9가 포함되어 있어야 합니다.'
        ) from e
    except Exception as e:
        raise RuntimeError(f'pykrx 로딩 실패: {e}') from e

def _candidate_dates(days=12):
    d=datetime.now(timezone(timedelta(hours=9)))
    for _ in range(days):
        if d.weekday()<5: yield d.strftime('%Y%m%d')
        d-=timedelta(days=1)

def _find_latest_market_date(stock, minimum_date=''):
    # An ETF listing alone does not establish availability of daily holdings.
    # Check representative funds before running the expensive full collection.
    checked=[]
    for ds in _candidate_dates(20):
        if minimum_date and ds < minimum_date:
            break
        try:
            tickers=list(stock.get_etf_ticker_list(ds) or [])
            if not tickers:
                checked.append(ds+': 목록 없음')
                continue
            codes=[str(t).zfill(6) for t in tickers]
            probes=[t for t in ('069500','102110','229200','148020','278530') if t in codes][:3]
            if len(probes)<2:
                probes=list(dict.fromkeys(probes+codes[:3]))[:3]
            valid=0
            for ticker in probes:
                try:
                    pdf=_get_etf_pdf(stock,ticker,ds)
                    if pdf is not None and not pdf.empty:
                        valid+=1
                except Exception:
                    pass
            if valid>=min(2,len(probes)) and valid>0:
                return ds,tickers
            checked.append(ds+': 구성종목 미수신')
        except Exception:
            checked.append(ds+': 조회 실패')
    raise RuntimeError('최신 KRX ETF 구성종목 기준일을 확인하지 못했습니다. 기존 DB 유지. 확인 결과: '+', '.join(checked[:8]))

def _pick_col(df,candidates):
    for c in candidates:
        if c in df.columns: return c
    return None

def _num(v):
    try: return float(str(v).replace(',','').replace('%','').strip())
    except Exception: return None


def _get_etf_pdf(stock, ticker, asof):
    """Installed pykrx signature에 맞춰 ETF PDF를 안전하게 호출."""
    fn = stock.get_etf_portfolio_deposit_file
    try:
        params = list(inspect.signature(fn).parameters.keys())
    except Exception:
        params = []

    if params:
        first = params[0].lower()
        if "date" in first or first in ("fromdate", "trddate"):
            return fn(asof, ticker)
        if "ticker" in first or "code" in first:
            return fn(ticker, asof)

    errors = []
    for args in ((asof, ticker), (ticker, asof)):
        try:
            df = fn(*args)
            if df is not None and not df.empty:
                return df
            errors.append(f"{args}: 빈 DataFrame")
        except Exception as e:
            errors.append(f"{args}: {e}")
    raise RuntimeError("ETF PDF 조회 실패 · " + " | ".join(errors))

def collect_krx_etf_snapshot(progress=None,pause=0.05,market_snapshot=None):
    _etf_require_write()
    stock,collector_mode=_import_pykrx()
    asof,tickers=market_snapshot or _find_latest_market_date(stock)
    collected_at=datetime.now(timezone(timedelta(hours=9))).isoformat(timespec='seconds')
    master_rows=[]; holding_rows=[]; failures=[]
    try:
        ohlcv=stock.get_etf_ohlcv_by_ticker(asof)
    except Exception:
        ohlcv=pd.DataFrame()

    total=len(tickers)
    consecutive_failures=0
    fail_fast_limit=5

    for i,ticker in enumerate(tickers,1):
        ticker=str(ticker).zfill(6)
        pending_holdings=[]
        try:
            name=stock.get_etf_ticker_name(ticker) or ticker
            turnover=None
            if not ohlcv.empty and ticker in ohlcv.index and '거래대금' in ohlcv.columns:
                turnover=_num(ohlcv.loc[ticker,'거래대금'])

            pdf=_get_etf_pdf(stock,ticker,asof)
            if pdf is None or pdf.empty:
                raise RuntimeError('PDF 구성종목이 비어 있음')

            d=pdf.reset_index().copy()
            code_col=_pick_col(d,['티커','ticker','종목코드','구성종목코드','index']) or d.columns[0]
            name_col=_pick_col(d,['구성종목명','종목명','name'])
            weight_col=_pick_col(d,['비중','비중(%)','weight'])
            qty_col=_pick_col(d,['계약수','수량','quantity'])
            amount_col=_pick_col(d,['금액','평가금액','amount'])

            amounts=pd.to_numeric(d[amount_col],errors='coerce') if amount_col else None
            amount_total=float(amounts.fillna(0).sum()) if amounts is not None else 0.0
            valid=0

            for _,row in d.iterrows():
                hcode=str(row.get(code_col,'')).strip()
                if hcode.endswith('.0'):
                    hcode=hcode[:-2]
                if hcode.isdigit() and len(hcode)<=6:
                    hcode=hcode.zfill(6)

                hname=str(row.get(name_col,'')).strip() if name_col else ''
                if not hname and hcode.isdigit() and len(hcode)==6:
                    try:
                        hname=stock.get_market_ticker_name(hcode) or hcode
                    except Exception:
                        hname=hcode
                if not hname:
                    hname=hcode or '기타자산'

                w=_num(row.get(weight_col)) if weight_col else None
                if w is None and amount_col and amount_total>0:
                    w=(_num(row.get(amount_col)) or 0.0)/amount_total*100.0
                q=_num(row.get(qty_col)) if qty_col else None

                pending_holdings.append({
                    'etf_code':ticker,'holding_code':hcode,'holding_name':hname,
                    'weight':round(float(w or 0),6),'quantity':q,'as_of':asof,
                    'source':'KRX PDF (Portfolio Deposit File)',
                    'collected_at':collected_at
                })
                valid+=1

            if not valid:
                raise RuntimeError('유효 구성종목 없음')

            holding_rows.extend(pending_holdings)
            master_rows.append({
                'etf_code':ticker,'etf_name':name,'issuer':'',
                'asset_region':'','asset_class':'','sector':'','subsector':'',
                'aum':None,'turnover':turnover,'fee':None,'index_name':'',
                'as_of':asof,'source':'KRX Data Marketplace',
                'collected_at':collected_at
            })
            consecutive_failures=0

        except Exception as e:
            failures.append({'etf_code':ticker,'error':str(e)[:600]})
            consecutive_failures+=1
            if consecutive_failures>=fail_fast_limit and (not master_rows or consecutive_failures>=fail_fast_limit*3):
                if progress:
                    progress(i,total,ticker,len(failures))
                sample=' / '.join(
                    f"{x['etf_code']}: {x['error']}" for x in failures[-3:]
                )
                raise RuntimeError(
                    f'ETF 목록 {total:,}개는 조회됐지만 구성종목 조회가 '
                    f'연속 {consecutive_failures}건 실패해 중단했습니다. 최근 오류: {sample}'
                )

        if progress:
            progress(i,total,ticker,len(failures))
        if pause:
            time.sleep(pause)

    master=pd.DataFrame(master_rows,columns=ETF_COLUMNS)
    holdings=pd.DataFrame(holding_rows,columns=HOLDING_COLUMNS)

    if master.empty or holdings.empty:
        raise RuntimeError('수집 결과가 비어 있어 기존 DB를 변경하지 않았습니다.')

    # Do not replace the last good DB with a heavily incomplete collection.
    if len(master)/max(total,1)<0.95:
        raise RuntimeError(f'수집률 {len(master)/max(total,1):.1%} ({len(master):,}/{total:,})로 95% 미만입니다. 기존 DB를 유지합니다.')
    status={
        'as_of':asof,'collected_at':collected_at,'total_etfs':total,
        'success_etfs':len(master),'failed_etfs':len(failures),
        'holding_rows':len(holdings),'failures':failures,
        'source':f'KRX Data Marketplace / PDF (Portfolio Deposit File) · {collector_mode}'
    }
    # SQLite is the authoritative snapshot. Write only after validation in save_local_db.
    return master,holdings,status


def load_snapshot():
    '''기존 CSV 스냅샷 호환용.'''
    master=pd.read_csv(MASTER_FILE,dtype={'etf_code':str}) if MASTER_FILE.exists() else pd.DataFrame(columns=ETF_COLUMNS)
    holdings=pd.read_csv(HOLDINGS_FILE,dtype={'etf_code':str,'holding_code':str}) if HOLDINGS_FILE.exists() else pd.DataFrame(columns=HOLDING_COLUMNS)
    status=json.loads(STATUS_FILE.read_text(encoding='utf-8')) if STATUS_FILE.exists() else {}
    for df in (master,holdings):
        if 'etf_code' in df:
            df['etf_code']=df['etf_code'].astype(str).str.zfill(6)
    if 'holding_code' in holdings:
        holdings['holding_code']=holdings['holding_code'].fillna('').astype(str)
    return master,holdings,status


# =========================================================
# LOCAL SQLITE DB
# =========================================================

def _db_connect():
    conn=sqlite3.connect(str(DB_FILE),timeout=30)
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA synchronous=NORMAL')
    return conn


def save_local_db(master, holdings, status=None):
    """기존 DB를 건드리지 않고 임시 SQLite에서 구축·검증한 뒤 교체합니다."""
    _etf_require_write()
    if master is None or master.empty or holdings is None or holdings.empty:
        raise RuntimeError('저장할 ETF 데이터가 없습니다. 기존 DB를 유지합니다.')

    m = master.copy()
    h = holdings.copy()
    for df in (m, h):
        if 'etf_code' in df.columns:
            df['etf_code'] = df['etf_code'].astype(str).str.zfill(6)
    if 'holding_code' in h.columns:
        h['holding_code'] = h['holding_code'].fillna('').astype(str)
    if 'holding_name' in h.columns:
        h['holding_name'] = h['holding_name'].fillna('').astype(str)
    if 'weight' in h.columns:
        h['weight'] = pd.to_numeric(h['weight'], errors='coerce').fillna(0.0)

    # Build in isolation; failure in KRX data or SQL construction will not wipe
    # the previous usable DB. SQLite backup writes a consistent snapshot.
    import tempfile as _tempfile
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    with _tempfile.NamedTemporaryFile(suffix='.sqlite3', delete=False) as f:
        staging = Path(f.name)
    try:
        with sqlite3.connect(str(staging)) as conn:
            m.to_sql('etf_master', conn, if_exists='replace', index=False)
            h.to_sql('etf_holdings', conn, if_exists='replace', index=False)
            conn.execute('CREATE INDEX idx_master_etf_code ON etf_master(etf_code)')
            conn.execute('CREATE INDEX idx_master_tree ON etf_master(asset_region,asset_class,sector,subsector)')
            conn.execute('CREATE INDEX idx_hold_etf_code ON etf_holdings(etf_code)')
            conn.execute('CREATE INDEX idx_hold_stock_code ON etf_holdings(holding_code)')
            conn.execute('CREATE INDEX idx_hold_stock_name ON etf_holdings(holding_name)')
            conn.execute('CREATE TABLE etf_sync_meta (key TEXT PRIMARY KEY, value TEXT)')
            if status is not None:
                conn.execute("INSERT INTO etf_sync_meta(key,value) VALUES('collection_status',?)",
                             (json.dumps(status, ensure_ascii=False, default=str),))
            conn.commit()
            if conn.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                raise ValueError('SQLite 검증 실패: 기존 DB를 유지합니다.')
            if conn.execute('SELECT COUNT(*) FROM etf_master').fetchone()[0] == 0:
                raise ValueError('ETF 데이터가 0건입니다.')

        with sqlite3.connect(str(staging)) as src, sqlite3.connect(str(DB_FILE), timeout=60) as dst:
            src.backup(dst)
    finally:
        staging.unlink(missing_ok=True)


# =========================================================
# HANAV CLOUD SQLITE SYNC — PRIVATE SUPABASE STORAGE
# Last good snapshot is kept remotely, and restored on a new server start.
# SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, SUPABASE_BUCKET are server secrets.
# Never expose the service-role key in the repository or the UI.
# =========================================================
import hashlib as _db_hashlib
import tempfile as _db_tempfile
from urllib.parse import quote as _db_quote

_DB_CLOUD_OBJECT = 'etf/etf_finder.db'
_DB_CLOUD_CONFIG_ERROR = ''


def _db_cloud_config():
    url = str(_secret_or_env('SUPABASE_URL') or '').strip().rstrip('/')
    key = str(_secret_or_env('SUPABASE_SERVICE_ROLE_KEY') or '').strip()
    bucket = str(_secret_or_env('SUPABASE_BUCKET') or 'hanav-finder-db').strip()
    if not url or not key:
        return None
    # Fail before a network request if a Secrets example was pasted verbatim.
    # Non-ASCII hostnames are often automatically rewritten to punycode, making
    # placeholder errors look like temporary DNS outages.
    from urllib.parse import urlsplit as _db_urlsplit
    if not url.startswith('https://'):
        raise RuntimeError('SUPABASE_URL은 https://로 시작하는 실제 프로젝트 주소여야 합니다.')
    _url_parts = _db_urlsplit(url)
    _host = (_url_parts.hostname or '').lower()
    if (not _host or not _host.isascii() or _host.startswith('xn--')
            or '프로젝트' in url or 'project-id' in url.lower()
            or 'projectid' in url.lower() or _host == 'id.supabase.co'
            or _url_parts.username or _url_parts.password or _url_parts.query
            or _url_parts.fragment or _url_parts.path not in ('', '/')):
        raise RuntimeError('SUPABASE_URL에 예시/잘못된 주소가 입력되었습니다. Supabase 대시보드의 Project URL을 그대로 복사해 주세요.')
    if not _host.endswith('.supabase.co') or _host.count('.') < 2:
        raise RuntimeError('SUPABASE_URL의 도메인을 확인해 주세요. 예: https://실제프로젝트참조값.supabase.co')
    if not bucket or '/' in bucket or '..' in bucket:
        raise RuntimeError('SUPABASE_BUCKET 설정을 확인해 주세요.')
    prefix = url + '/storage/v1/object/'
    suffix = _db_quote(bucket, safe='') + '/' + _db_quote(_DB_CLOUD_OBJECT, safe='/')
    return {'read_url': prefix + 'authenticated/' + suffix,
             'write_url': prefix + suffix,
             'headers': {'apikey': key, 'Authorization': 'Bearer ' + key},
             'bucket': bucket}


def _db_valid_snapshot(raw):
    if not raw or not raw.startswith(b'SQLite format 3\x00'):
        raise ValueError('백업 파일이 SQLite 형식이 아닙니다.')
    with _db_tempfile.NamedTemporaryFile(suffix='.sqlite3', delete=False) as f:
        f.write(raw)
        tmp = Path(f.name)
    try:
        with sqlite3.connect(str(tmp)) as conn:
            if conn.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                raise ValueError('DB 무결성 검사에 실패했습니다.')
            tables = {x[0] for x in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )}
            required = {'etf_master', 'etf_holdings'}
            if not required.issubset(tables):
                raise ValueError('다른 종류의 DB 파일이 저장되어 있습니다.')
            etf_count = conn.execute('SELECT COUNT(*) FROM etf_master').fetchone()[0]
            holdings_count = conn.execute('SELECT COUNT(*) FROM etf_holdings').fetchone()[0]
            if etf_count < 1 or holdings_count < 1:
                raise ValueError('ETF 또는 구성종목이 0건인 DB는 백업/복원하지 않습니다.')
            return str(conn.execute("SELECT COALESCE(MAX(as_of),'') FROM etf_master").fetchone()[0] or '')
    finally:
        tmp.unlink(missing_ok=True)


def _db_sqlite_snapshot():
    path = DB_FILE
    if not path.exists():
        raise FileNotFoundError('저장된 로컬 DB가 없습니다.')
    with _db_tempfile.NamedTemporaryFile(suffix='.sqlite3', delete=False) as f:
        tmp = Path(f.name)
    try:
        with sqlite3.connect(str(path), timeout=30) as src, sqlite3.connect(str(tmp)) as dst:
            src.backup(dst)  # WAL에 아직 남아 있는 데이터까지 포함
        raw = tmp.read_bytes()
        _db_valid_snapshot(raw)
        return raw
    finally:
        tmp.unlink(missing_ok=True)


def _db_install_snapshot(raw):
    _etf_require_write()
    _db_valid_snapshot(raw)
    with _db_tempfile.NamedTemporaryFile(suffix='.sqlite3', delete=False) as f:
        f.write(raw)
        tmp = Path(f.name)
    try:
        DB_FILE.parent.mkdir(parents=True, exist_ok=True)
        # SQLite backup (rather than replacing a live WAL DB) keeps database consistency.
        with sqlite3.connect(str(tmp)) as src, sqlite3.connect(str(DB_FILE)) as dst:
            src.backup(dst)
    finally:
        tmp.unlink(missing_ok=True)


def _db_cloud_push(show_feedback=False):
    _etf_require_write()
    cfg = _db_cloud_config()
    if cfg is None:
        return False
    try:
        raw = _db_sqlite_snapshot()
        headers = dict(cfg['headers'])
        headers.update({'Content-Type': 'application/x-sqlite3',
                        'x-upsert': 'true', 'cache-control': 'no-cache'})
        response = requests.post(cfg['write_url'], headers=headers, data=raw,
                                 timeout=(10, 180))
        response.raise_for_status()
        # A successful POST alone does not prove the snapshot can be restored.
        # Check the private object and content hash before reporting success.
        check = requests.get(cfg['read_url'], headers=cfg['headers'], timeout=(10,180))
        check.raise_for_status()
        if _db_hashlib.sha256(check.content).digest() != _db_hashlib.sha256(raw).digest():
            raise RuntimeError('업로드 후 재다운로드한 DB 파일이 일치하지 않습니다. 클라우드 저장을 완료로 표시하지 않습니다.')
        st.session_state['_db_cloud_saved_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        st.session_state.pop('_db_cloud_error', None)
        if show_feedback:
            st.success('☁️ 최신 SQLite DB가 비공개 저장소에 백업되었습니다.')
        return True
    except Exception as exc:
        st.session_state['_db_cloud_error'] = str(exc)
        if show_feedback:
            st.error(f'클라우드 DB 백업 실패. 현재 서버의 DB는 유지됩니다: {exc}')
        return False


def _db_cloud_restore_on_boot():
    # Once per Python process, before SQLite access. All browser sessions share it.
    cfg = _db_cloud_config()
    if cfg is None:
        return 'not_configured'
    try:
        response = requests.get(cfg['read_url'], headers=cfg['headers'],
                                timeout=(10, 180))
        if response.status_code == 404:
            # No implicit writes to remote Storage. Only approved user actions may back up.
            return 'remote_empty'
        response.raise_for_status()
        remote_basis=_db_valid_snapshot(response.content)
        if db_available():
            with _db_connect() as conn:
                local_basis=str(conn.execute("SELECT COALESCE(MAX(as_of),'') FROM etf_master").fetchone()[0] or '')
            if local_basis and (not remote_basis or local_basis>remote_basis):
                st.session_state['_db_cloud_error']='클라우드 백업 기준일('+str(remote_basis or '미확인')+')이 현재 로컬 DB('+local_basis+')보다 오래되어 로컬 DB를 유지합니다. 영구 저장을 다시 확인하세요.'
                return 'local_newer'
        _db_install_snapshot(response.content)
        return 'restored'
    except Exception as exc:
        st.session_state['_db_cloud_error'] = '초기 DB 동기화 실패: ' + str(exc)
        return 'offline_fallback'


@st.cache_resource(show_spinner=False)
def _db_boot_once(bucket_object, config_fingerprint):
    # No key in cache key: fingerprint only, not the secret. Cache is per server.
    return _db_cloud_restore_on_boot()


def _db_startup_restore():
    try:
        cfg = _db_cloud_config()
        fingerprint = _db_hashlib.sha256(
            (cfg['read_url'] + cfg['headers']['apikey']).encode('utf-8')
        ).hexdigest() if cfg else 'disabled'
        return _db_boot_once(_DB_CLOUD_OBJECT, fingerprint)
    except Exception as exc:
        st.session_state['_db_cloud_error'] = str(exc)
        return 'invalid_config'


def _db_cloud_indicator():
    try:
        cfg = _db_cloud_config()
    except Exception as exc:
        st.error(f'클라우드 DB 설정 오류: {exc}')
        return
    if cfg is None:
        st.warning('영구 DB 동기화 미설정: SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY가 필요합니다. 현재 SQLite는 재배포 시 사라질 수 있습니다.')
    else:
        if st.session_state.get('_db_cloud_error'):
            st.warning('☁️ 최근 동기화 오류: ' + st.session_state['_db_cloud_error'])
        if st.session_state.get('_db_cloud_saved_at'):
            st.caption('마지막 클라우드 백업: ' + st.session_state['_db_cloud_saved_at'])

        if _etf_admin_button('☁️ 현재 DB 영구 저장', 'cloud_save'):
            with _etf_authorized_write('cloud_save'):
                _db_cloud_push(show_feedback=True)


def _db_manual_backup_controls():
    """Independent rescue route when remote Storage settings/network fail."""
    with st.expander('📦 DB 직접 백업 · 복원 (재배포 전에 백업 권장)', expanded=False):
        st.caption('이 기능은 Supabase 연결 없이 현재 서버의 SQLite를 .db 파일로 내려받습니다. '
                   '브라우저로 다운로드한 파일은 외부 클라우드에 자동 전송되지 않습니다.')
        if not db_available():
            st.warning('현재 서버에서 유효한 ETF DB를 찾지 못했습니다. 복원 파일이 있으면 아래에서 업로드하세요.')
        if _etf_admin_button('📦 현재 DB 백업파일 준비', 'backup_export',
                             disabled=not db_available()):
            with _etf_authorized_write('backup_export'):
                try:
                    st.session_state['_etf_local_export'] = _db_sqlite_snapshot()
                    st.success('백업 파일 준비 완료. 아래 다운로드 버튼으로 PC에 보관하세요.')
                except Exception as exc:
                    st.error(f'백업 준비 실패: {exc}')
        raw = st.session_state.get('_etf_local_export')
        if raw:
            st.download_button('⬇️ etf_finder.db 다운로드', data=raw,
                file_name=f'etf_finder_backup_{datetime.now():%Y%m%d}.db',
                mime='application/octet-stream', key='_etf_local_export_download')
            st.caption(f'준비된 백업 용량: {len(raw):,}바이트 · 다운로드 완료 여부를 확인하세요.')
        st.divider()
        st.caption('복원은 현재 서버 DB를 덮어씁니다. 기존 DB가 살아 있다면 먼저 다운로드해 두세요.')
        uploaded = st.file_uploader('보관 중인 SQLite DB 파일 선택',
                                    type=['db', 'sqlite3'], key='_etf_restore_file')
        approved = st.checkbox('현재 서버 DB 덮어쓰기를 이해하고 복원합니다', key='_etf_restore_confirm')
        if _etf_admin_button('📂 DB 복원 실행', 'restore',
                             disabled=uploaded is None or not approved):
            with _etf_authorized_write('restore'):
                try:
                    candidate = uploaded.getvalue()
                    _db_valid_snapshot(candidate)
                    if db_available():
                        st.session_state['_etf_pre_restore_backup'] = _db_sqlite_snapshot()
                    _db_install_snapshot(candidate)
                    st.cache_data.clear()
                    st.success('현재 서버 DB 복원이 완료되었습니다.')
                    try:
                        if _db_cloud_config() and not _db_cloud_push():
                            st.warning('로컬 복원은 성공했지만 클라우드 백업은 실패했습니다. 설정을 확인하세요.')
                    except Exception as ex:
                        st.warning(f'로컬 복원 성공 / 클라우드 백업 설정 오류: {ex}')
                    st.rerun()
                except Exception as exc:
                    st.error(f'복원 실패. DB 형식/무결성을 확인해 주세요: {exc}')
        before = st.session_state.get('_etf_pre_restore_backup')
        if before:
            st.download_button('⬇️ 복원 이전 DB 다운로드 (긴급)', data=before,
                file_name='etf_finder_before_restore.db',
                mime='application/octet-stream', key='_etf_pre_restore_download')


def migrate_existing_csv_to_db():
    '''기존 CSV가 있으면 KRX 재조회 없이 최초 1회 SQLite DB로 변환.'''
    if DB_FILE.exists():
        return False
    if not (MASTER_FILE.exists() and HOLDINGS_FILE.exists()):
        return False

    master,holdings,status=load_snapshot()
    if master.empty or holdings.empty:
        return False

    save_local_db(master,holdings,status=status)
    # Migration from preexisting local CSV is local-only; remote upload needs admin approval.
    return True


def db_available():
    if not DB_FILE.exists():
        return False
    try:
        with _db_connect() as conn:
            row=conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='etf_master'"
            ).fetchone()
            row2=conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='etf_holdings'"
            ).fetchone()
        return bool(row and row2)
    except Exception:
        return False


def db_token():
    # WAL changes can precede the main database mtime. Include both file states.
    result=[]
    for path in (DB_FILE,Path(str(DB_FILE)+'-wal')):
        try:
            stat=path.stat()
            result.extend((stat.st_mtime_ns,stat.st_size))
        except OSError:
            result.extend((0,0))
    return tuple(result)


@st.cache_data(show_spinner=False)
def load_master_db(token):
    if not db_available():
        return pd.DataFrame(columns=ETF_COLUMNS)
    with _db_connect() as conn:
        df=pd.read_sql_query('SELECT * FROM etf_master',conn)
    if 'etf_code' in df.columns:
        df['etf_code']=df['etf_code'].astype(str).str.zfill(6)
    return df


@st.cache_data(show_spinner=False)
def load_holdings_preview_db(token,limit=500):
    if not db_available():
        return pd.DataFrame(columns=HOLDING_COLUMNS)
    with _db_connect() as conn:
        df=pd.read_sql_query(
            'SELECT * FROM etf_holdings ORDER BY etf_code, weight DESC LIMIT ?',
            conn,params=(int(limit),)
        )
    return df


def local_db_stats():
    if not db_available():
        return {'etfs':0,'holdings':0}
    try:
        with _db_connect() as conn:
            etfs=conn.execute('SELECT COUNT(*) FROM etf_master').fetchone()[0]
            holdings=conn.execute('SELECT COUNT(*) FROM etf_holdings').fetchone()[0]
        return {'etfs':int(etfs or 0),'holdings':int(holdings or 0)}
    except Exception:
        return {'etfs':0,'holdings':0}


def normalize_stock_query(x):
    return str(x or '').strip().replace(' ','').lower()


def reverse_search_etf_db(query_text,min_weight=0.0,require_all=True):
    '''로컬 SQLite에서만 종목 역검색. 이 함수에서는 KRX/인터넷 호출을 하지 않음.'''
    if not db_available():
        return pd.DataFrame()

    targets=[x.strip() for x in str(query_text).split(',') if x.strip()]
    if not targets:
        return pd.DataFrame()

    parts=[]
    with _db_connect() as conn:
        for raw in targets:
            key=normalize_stock_query(raw)

            if key.isdigit() or re.fullmatch(r'[0-9][0-9a-z]{5}',key):
                code=_normalize_etf_identifier(key)
                z=pd.read_sql_query(
                    '''
                    SELECT etf_code,holding_code,holding_name,weight,as_of,source
                    FROM etf_holdings
                    WHERE holding_code=?
                    ''',
                    conn,params=(code,)
                )
            else:
                z=pd.read_sql_query(
                    '''
                    SELECT etf_code,holding_code,holding_name,weight,as_of,source
                    FROM etf_holdings
                    WHERE LOWER(REPLACE(holding_name,' ',''))=?
                    ''',
                    conn,params=(key,)
                )
                if z.empty and len(key)>=2:
                    z=pd.read_sql_query(
                        '''
                        SELECT etf_code,holding_code,holding_name,weight,as_of,source
                        FROM etf_holdings
                        WHERE LOWER(REPLACE(holding_name,' ','')) LIKE ?
                        ''',
                        conn,params=(f'%{key}%',)
                    )

            if not z.empty:
                z['_target']=raw
                parts.append(z)

    if not parts:
        return pd.DataFrame()

    hits=pd.concat(parts,ignore_index=True)
    hits['weight']=pd.to_numeric(hits['weight'],errors='coerce').fillna(0.0)

    agg=(hits.groupby('etf_code',as_index=False)
             .agg(match_weight=('weight','sum'),
                  match_count=('_target','nunique'),
                  matched_stocks=('holding_name',lambda x:', '.join(dict.fromkeys(map(str,x)))),
                  as_of=('as_of','max'),
                  source=('source',lambda x:' / '.join(dict.fromkeys(str(v) for v in x if pd.notna(v))))))

    if require_all:
        agg=agg[agg['match_count']>=len(targets)]

    agg=agg[agg['match_weight']>=float(min_weight)]
    if agg.empty:
        return pd.DataFrame()

    codes=agg['etf_code'].astype(str).tolist()
    placeholders=','.join('?' for _ in codes)
    sql=(
        'SELECT etf_code,etf_name,issuer,aum,turnover,fee,index_name '
        f'FROM etf_master WHERE etf_code IN ({placeholders})'
    )
    with _db_connect() as conn:
        master=pd.read_sql_query(sql,conn,params=codes)

    out=agg.merge(master,on='etf_code',how='left')
    order=[
        c for c in [
            'etf_name','etf_code','issuer','match_weight','matched_stocks',
            'match_count','aum','turnover','fee','index_name','as_of','source'
        ] if c in out.columns
    ]
    return (
        out.sort_values(['match_weight','match_count'],ascending=[False,False])
           [order]
           .reset_index(drop=True)
    )



def _theme_source_signature():
    if not db_available():
        return ''
    with _db_connect() as conn:
        m=conn.execute(
            "SELECT COUNT(*),COALESCE(MAX(collected_at),''),COALESCE(MAX(as_of),'') FROM etf_master"
        ).fetchone()
        h=conn.execute(
            "SELECT COUNT(*),COALESCE(MAX(collected_at),''),COALESCE(MAX(as_of),'') FROM etf_holdings"
        ).fetchone()
    return f'{m[0]}|{m[1]}|{m[2]}|{h[0]}|{h[1]}|{h[2]}|{THEME_RULES_VERSION}'


def _saved_theme_signature():
    try:
        with _db_connect() as conn:
            ok=conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='theme_meta'"
            ).fetchone()
            if not ok:
                return ''
            row=conn.execute(
                "SELECT value FROM theme_meta WHERE key='source_signature'"
            ).fetchone()
        return row[0] if row else ''
    except Exception:
        return ''


def _score_keywords(name_n,index_n,holdings,keywords):
    score=0.0
    evidence=[]

    for kw in keywords:
        if kw in name_n:
            score+=8.0
            evidence.append(f'ETF명:{kw}')
        if kw in index_n:
            score+=5.0
            evidence.append(f'지수:{kw}')

    for hname_n,hname_raw,weight in holdings:
        if any(kw in hname_n for kw in keywords):
            w=max(float(weight or 0),0.0)
            score+=min(3.2,0.7+w/10.0)
            evidence.append(f'구성:{hname_raw}({w:.1f}%)')

    return score,evidence


def _company_hint_scores(holdings):
    sector_score={}
    sub_score={}
    ev={}
    for hname_n,hname_raw,weight in holdings:
        w=max(float(weight or 0),0.0)
        for company,hints in COMPANY_THEME_HINTS.items():
            if _norm_theme_text(company) in hname_n:
                bonus=min(5.0,1.4+w/7.0)
                for sector,sub in hints:
                    sector_score[sector]=sector_score.get(sector,0.0)+bonus
                    ev.setdefault(('s',sector),[]).append(f'구성:{hname_raw}({w:.1f}%)')
                    if sub:
                        sub_score[(sector,sub)]=sub_score.get((sector,sub),0.0)+bonus+0.8
                        ev.setdefault(('d',sector,sub),[]).append(f'구성:{hname_raw}({w:.1f}%)')
    return sector_score,sub_score,ev


def build_theme_map():
    """현재 SQLite DB만 사용해 자동 테마 매핑 생성. KRX/인터넷 호출 없음."""
    _etf_require_write()
    if not db_available():
        return {'mapped_etfs':0,'rows':0,'generated_at':''}

    with _db_connect() as conn:
        master_df=pd.read_sql_query(
            'SELECT etf_code,etf_name,index_name,issuer,as_of FROM etf_master',
            conn
        )
        holdings_df=pd.read_sql_query(
            'SELECT etf_code,holding_name,weight FROM etf_holdings',
            conn
        )

    if master_df.empty:
        return {'mapped_etfs':0,'rows':0,'generated_at':''}

    master_df['etf_code']=master_df['etf_code'].astype(str).str.zfill(6)
    holdings_df['etf_code']=holdings_df['etf_code'].astype(str).str.zfill(6)
    holdings_df['weight']=pd.to_numeric(holdings_df['weight'],errors='coerce').fillna(0.0)
    holdings_df=holdings_df.sort_values(['etf_code','weight'],ascending=[True,False])

    groups={}
    for code,g in holdings_df.groupby('etf_code',sort=False):
        rows=[]
        for _,r in g.head(40).iterrows():
            raw=str(r.get('holding_name','') or '')
            if raw:
                rows.append((_norm_theme_text(raw),raw,float(r.get('weight',0) or 0)))
        groups[code]=rows

    generated_at=datetime.now().isoformat(timespec='seconds')
    mapped={}

    for _,m in master_df.iterrows():
        code=m['etf_code']
        etf_name=str(m.get('etf_name','') or '')
        index_name=str(m.get('index_name','') or '')
        name_n=_norm_theme_text(etf_name)
        index_n=_norm_theme_text(index_name)
        hrows=groups.get(code,[])

        region,asset=_infer_region_asset(etf_name,index_name)
        sector_tree=TREE.get(region,{}).get(asset,{})
        if not sector_tree:
            continue

        hint_sector,hint_sub,hint_ev=_company_hint_scores(hrows)

        for sector,sub_list in sector_tree.items():
            sec_score,sec_ev=_score_keywords(
                name_n,index_n,hrows,_theme_keywords(sector)
            )
            sec_score+=hint_sector.get(sector,0.0)
            sec_ev+=hint_ev.get(('s',sector),[])

            detail=[]
            best_sub=0.0
            for sub in sub_list:
                if sub=='전체':
                    continue
                sub_score,sub_ev=_score_keywords(
                    name_n,index_n,hrows,_theme_keywords(sub)
                )
                sub_score+=hint_sub.get((sector,sub),0.0)
                sub_ev+=hint_ev.get(('d',sector,sub),[])
                best_sub=max(best_sub,sub_score)

                if sub_score>=3.0:
                    detail.append((sub,sub_score,sub_ev))

            overall=max(sec_score,best_sub*0.72)

            if overall>=2.8:
                ev=list(dict.fromkeys(sec_ev))
                if not ev and detail:
                    ev=list(dict.fromkeys(detail[0][2]))
                mapped[(code,region,asset,sector,'전체')]={
                    'etf_code':code,
                    'region':region,
                    'asset_class':asset,
                    'sector':sector,
                    'subsector':'전체',
                    'score':round(overall,2),
                    'evidence':' · '.join(ev[:6]) or '세부분야 신호',
                    'generated_at':generated_at,
                    'rules_version':THEME_RULES_VERSION
                }

            for sub,sub_score,sub_ev in detail:
                mapped[(code,region,asset,sector,sub)]={
                    'etf_code':code,
                    'region':region,
                    'asset_class':asset,
                    'sector':sector,
                    'subsector':sub,
                    'score':round(sub_score,2),
                    'evidence':' · '.join(list(dict.fromkeys(sub_ev))[:6]) or f'{sub} 키워드',
                    'generated_at':generated_at,
                    'rules_version':THEME_RULES_VERSION
                }

    cols=[
        'etf_code','region','asset_class','sector','subsector',
        'score','evidence','generated_at','rules_version'
    ]
    theme_df=pd.DataFrame(list(mapped.values()),columns=cols)

    with _db_connect() as conn:
        if theme_df.empty:
            conn.execute('DROP TABLE IF EXISTS etf_theme_map')
            conn.execute(
                'CREATE TABLE etf_theme_map('
                'etf_code TEXT,region TEXT,asset_class TEXT,sector TEXT,'
                'subsector TEXT,score REAL,evidence TEXT,generated_at TEXT,rules_version TEXT)'
            )
        else:
            theme_df.to_sql('etf_theme_map',conn,if_exists='replace',index=False)

        conn.execute(
            'CREATE INDEX IF NOT EXISTS idx_theme_tree '
            'ON etf_theme_map(region,asset_class,sector,subsector)'
        )
        conn.execute(
            'CREATE INDEX IF NOT EXISTS idx_theme_code ON etf_theme_map(etf_code)'
        )
        conn.execute(
            'CREATE TABLE IF NOT EXISTS theme_meta(key TEXT PRIMARY KEY,value TEXT)'
        )
        conn.execute(
            "INSERT OR REPLACE INTO theme_meta(key,value) VALUES('source_signature',?)",
            (_theme_source_signature(),)
        )
        conn.execute(
            "INSERT OR REPLACE INTO theme_meta(key,value) VALUES('generated_at',?)",
            (generated_at,)
        )
        conn.commit()

    return {
        'mapped_etfs':int(theme_df['etf_code'].nunique()) if not theme_df.empty else 0,
        'rows':int(len(theme_df)),
        'generated_at':generated_at
    }


def theme_map_stats():
    if not db_available():
        return {'mapped_etfs':0,'rows':0,'generated_at':''}
    try:
        with _db_connect() as conn:
            ok=conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='etf_theme_map'"
            ).fetchone()
            if not ok:
                return {'mapped_etfs':0,'rows':0,'generated_at':''}
            row=conn.execute(
                "SELECT COUNT(DISTINCT etf_code),COUNT(*),"
                "COALESCE(MAX(generated_at),'') FROM etf_theme_map"
            ).fetchone()
        return {
            'mapped_etfs':int(row[0] or 0),
            'rows':int(row[1] or 0),
            'generated_at':str(row[2] or '')
        }
    except Exception:
        return {'mapped_etfs':0,'rows':0,'generated_at':''}


def ensure_theme_map(force=False):
    if not db_available():
        return {'rebuilt':False,'mapped_etfs':0,'rows':0,'generated_at':''}
    current=_theme_source_signature()
    saved=_saved_theme_signature()
    if force or not saved or saved!=current:
        info=build_theme_map()
        info['rebuilt']=True
        return info
    info=theme_map_stats()
    info['rebuilt']=False
    return info


def search_kr_index_db(index_choice):
    """국내 대표지수를 ETF명/추종지수에서 직접 검색 (DB 매핑 재구축 불필요)."""
    if not db_available():
        return pd.DataFrame()
    allowed=TREE['국내자산']['주식']['국내 대표지수']
    if index_choice not in allowed:
        return pd.DataFrame()
    try:
        with _db_connect() as conn:
            master_df=pd.read_sql_query(
                'SELECT etf_name,etf_code,issuer,aum,turnover,fee,index_name,as_of '
                'FROM etf_master',conn
            )
    except Exception:
        return pd.DataFrame()

    results=[]
    for _,row in master_df.iterrows():
        name=str(row.get('etf_name') or '')
        index=str(row.get('index_name') or '')
        if _infer_region_asset(name,index)!=('국내자산','주식'):
            continue
        token=_norm_theme_text(name+' '+index)
        groups=set()
        if '코스피' in token or 'kospi' in token:
            groups.add('코스피 계열')
        if '코스닥' in token or 'kosdaq' in token:
            groups.add('코스닥 계열')
        if 'krx300' in token or '케이알엑스300' in token:
            groups.add('KRX300')
        for label,keys in (
            ('코스피200',('코스피200','kospi200')),
            ('코스피100',('코스피100','kospi100')),
            ('코스피50',('코스피50','kospi50')),
            ('코스닥150',('코스닥150','kosdaq150'))
        ):
            if any(key in token for key in keys):
                groups.add(label)
                groups.add('코스닥 계열' if label.startswith('코스닥') else '코스피 계열')

        # KODEX 200처럼 지수명 없이 숫자만 표기된 대표 상품에 한하여 보완.
        if not groups and not index.strip() and re.fullmatch(
            r'(?:kodex|tiger|rise|ace|sol|plus|hanaro|arirang|kbstar|kiwoom)200(?:tr)?',
            _norm_theme_text(name)
        ):
            groups.update(('코스피 계열','코스피200'))

        if not groups or (index_choice!='전체' and index_choice not in groups):
            continue
        item=row.to_dict()
        item['etf_code']=str(item.get('etf_code') or '').zfill(6)
        idx_norm=_norm_theme_text(index)
        item['theme_score']=8.0 if idx_norm and any(
            t in idx_norm for t in ('코스피','kospi','코스닥','kosdaq','krx300')
        ) else 5.0
        item['match_evidence']='추종지수: '+index if index.strip() else 'ETF명: '+name
        results.append(item)

    if not results:
        return pd.DataFrame()
    return pd.DataFrame(results).sort_values(
        ['theme_score','turnover','etf_name'],ascending=[False,False,True],
        na_position='last'
    ).reset_index(drop=True)


def search_theme_db(region,asset,sector,subsector):
    """선택된 테크트리 조건을 로컬 자동매핑 테이블에서 검색."""
    if region=='국내자산' and asset=='주식' and sector=='국내 대표지수':
        return search_kr_index_db(subsector)
    if not db_available():
        return pd.DataFrame()

    sql=(
        'SELECT m.etf_name,m.etf_code,m.issuer,m.aum,m.turnover,m.fee,'
        'm.index_name,m.as_of,t.score AS theme_score,t.evidence AS match_evidence '
        'FROM etf_theme_map t '
        'JOIN etf_master m ON m.etf_code=t.etf_code '
        'WHERE t.region=? AND t.asset_class=? AND t.sector=? AND t.subsector=? '
        'ORDER BY t.score DESC,COALESCE(m.turnover,0) DESC,m.etf_name'
    )
    try:
        with _db_connect() as conn:
            df=pd.read_sql_query(
                sql,conn,params=(region,asset,sector,subsector)
            )
        if not df.empty:
            df['etf_code']=df['etf_code'].astype(str).str.zfill(6)
        return df
    except Exception:
        return pd.DataFrame()

# =========================================================
# ETF DETAIL VIEW
# 검색 결과 행 클릭 → 가격차트 + 구성종목
# =========================================================

@st.cache_data(show_spinner=False)
def get_etf_holdings_local(etf_code,db_version):
    if not db_available():
        return pd.DataFrame(columns=HOLDING_COLUMNS)

    code=str(etf_code).zfill(6)
    sql=(
        "SELECT holding_code,holding_name,weight,quantity,as_of,source "
        "FROM etf_holdings WHERE etf_code=? "
        "ORDER BY weight DESC,holding_name"
    )
    with _db_connect() as conn:
        df=pd.read_sql_query(sql,conn,params=(code,))

    if 'weight' in df.columns:
        df['weight']=pd.to_numeric(df['weight'],errors='coerce').fillna(0.0)
    return df


@st.cache_data(show_spinner=False)
def get_etf_master_local(etf_code,db_version):
    if not db_available():
        return {}

    code=str(etf_code).zfill(6)
    sql="SELECT * FROM etf_master WHERE etf_code=? LIMIT 1"
    with _db_connect() as conn:
        df=pd.read_sql_query(sql,conn,params=(code,))
    return df.iloc[0].to_dict() if not df.empty else {}


def _kr_etf_price_frame(records,start_date):
    """가격 공급처가 달라도 차트가 읽는 날짜/종가 형식으로 표준화."""
    out=pd.DataFrame(records,columns=['날짜','종가'])
    if out.empty:
        return out
    dates=pd.to_datetime(out['날짜'],errors='coerce')
    # Yahoo(.KS) uses timezone-aware dates; preserve local calendar dates.
    if getattr(dates.dt,'tz',None) is not None:
        dates=dates.dt.tz_localize(None)
    out['날짜']=dates
    out['종가']=pd.to_numeric(out['종가'],errors='coerce')
    out=out.dropna(subset=['날짜','종가'])
    out=out[(out['종가']>0)&(out['날짜']>=pd.Timestamp(start_date.date()))]
    return out.drop_duplicates('날짜',keep='last').sort_values('날짜').reset_index(drop=True)


@st.cache_data(ttl=900,show_spinner=False)
def get_etf_price_history(etf_code,period_label):
    """한국 ETF 일별 종가: 네이버 → Yahoo → 기존 KRX(pykrx) 순서로 조회.

    가격 데이터는 무료 공개 조회이며, 로컬 ETF 구성종목 DB나 저장 상태를 건드리지 않는다.
    """
    days_map={'1개월':45,'3개월':120,'6개월':230,'1년':420}
    days=days_map.get(period_label,230)
    end=datetime.now()
    start=end-timedelta(days=days)
    code=str(etf_code).zfill(6)
    errors=[]

    # 1) 네이버 증권 일봉 XML: KRX 로그인/pykrx 패키지 초기화가 필요하지 않음.
    try:
        response=requests.get(
            'https://fchart.stock.naver.com/sise.nhn',
            params={'symbol':code,'timeframe':'day',
                    'count':min(650,max(60,int(days*0.82)+25)),
                    'requestType':'0'},
            headers={'User-Agent':'Mozilla/5.0',
                     'Referer':'https://finance.naver.com/',
                     'Accept':'application/xml,text/xml,*/*'},
            timeout=9,
        )
        response.raise_for_status()
        rows=[]
        for data in re.findall(r'<item[^>]+data="([^"]+)"',response.text):
            parts=data.split('|')
            if len(parts)>=5:
                try:
                    rows.append((parts[0],int(parts[4].replace(',',''))))
                except (ValueError,IndexError):
                    continue
        prices=_kr_etf_price_frame(rows,start)
        if not prices.empty:
            return {'data':prices,'source':'네이버 증권 일별시세','error':''}
        errors.append('네이버 증권: 가격 데이터 없음')
    except Exception as exc:
        errors.append(f'네이버 증권: {type(exc).__name__}: {str(exc)[:140]}')

    # 2) Yahoo Finance. 국내 KRX ETF는 통상 .KS (예: 469150.KS)
    try:
        yf=_import_yfinance()
        hist=yf.Ticker(f'{code}.KS').history(
            start=start.strftime('%Y-%m-%d'),
            end=(end+timedelta(days=1)).strftime('%Y-%m-%d'),
            auto_adjust=False,
        )
        if hist is not None and not hist.empty and 'Close' in hist.columns:
            frame=hist.reset_index()
            dcol='Date' if 'Date' in frame.columns else frame.columns[0]
            prices=_kr_etf_price_frame(
                list(zip(frame[dcol],frame['Close'])),start
            )
            if not prices.empty:
                return {'data':prices,'source':'Yahoo Finance (.KS)','error':''}
        errors.append('Yahoo Finance: 가격 데이터 없음')
    except Exception as exc:
        errors.append(f'Yahoo Finance: {type(exc).__name__}: {str(exc)[:140]}')

    # 3) 기존 KRX(pykrx) 조회는 최종 보조 경로로만 사용.
    try:
        stock,_collector_mode=_import_pykrx()
        df=stock.get_etf_ohlcv_by_date(
            start.strftime('%Y%m%d'),end.strftime('%Y%m%d'),code
        )
        if df is not None and not df.empty and '종가' in df.columns:
            frame=df.reset_index()
            dcol='날짜' if '날짜' in frame.columns else frame.columns[0]
            prices=_kr_etf_price_frame(
                list(zip(frame[dcol],frame['종가'])),start
            )
            if not prices.empty:
                return {'data':prices,'source':'KRX (pykrx)','error':''}
        errors.append('KRX (pykrx): 가격 데이터 없음')
    except Exception as exc:
        errors.append(f'KRX (pykrx): {type(exc).__name__}: {str(exc)[:140]}')

    return {'data':pd.DataFrame(columns=['날짜','종가']),
            'source':'','error':' / '.join(errors)}


def _set_selected_etf(etf_code,etf_name='',source='',listing_market=''):
    st.session_state['selected_etf_code']=_normalize_etf_identifier(etf_code)
    st.session_state['selected_etf_name']=str(etf_name or '')
    st.session_state['selected_etf_source']=str(source or '')
    st.session_state['selected_etf_market']=str(listing_market or '')



class _ETFHTMLTableParser(HTMLParser):
    """외부 ETF 구성종목 페이지의 HTML 표를 표준 라이브러리만으로 읽는 간단 파서."""
    def __init__(self):
        super().__init__()
        self.tables=[]
        self._in_table=False
        self._in_row=False
        self._in_cell=False
        self._table=[]
        self._row=[]
        self._cell=[]

    def handle_starttag(self,tag,attrs):
        tag=tag.lower()
        if tag=='table':
            self._in_table=True
            self._table=[]
        elif self._in_table and tag=='tr':
            self._in_row=True
            self._row=[]
        elif self._in_row and tag in ('td','th'):
            self._in_cell=True
            self._cell=[]
        elif self._in_cell and tag=='br':
            self._cell.append(' ')

    def handle_data(self,data):
        if self._in_cell:
            self._cell.append(data)

    def handle_endtag(self,tag):
        tag=tag.lower()
        if self._in_cell and tag in ('td','th'):
            value=' '.join(''.join(self._cell).split())
            self._row.append(value)
            self._in_cell=False
            self._cell=[]
        elif self._in_row and tag=='tr':
            if any(str(x).strip() for x in self._row):
                self._table.append(self._row)
            self._in_row=False
            self._row=[]
        elif self._in_table and tag=='table':
            if self._table:
                self.tables.append(self._table)
            self._in_table=False
            self._table=[]


def _parse_weight_number(value):
    s=str(value or '').replace(',','').replace('%','').strip()
    if not s or s in ('-','--','nan','None'):
        return None
    m=re.search(r'-?\d+(?:\.\d+)?',s)
    if not m:
        return None
    try:
        return float(m.group())
    except Exception:
        return None


def _clean_external_holding_name(value):
    s=' '.join(str(value or '').split())
    # FunETF 등에서 "한글명/English Name (TICKER)" 형식이면 표시명을 조금 정리
    if '/' in s:
        left,right=s.split('/',1)
        if right.strip():
            s=right.strip()
    s=re.sub(r'\s*\([A-Z0-9.\-]+\)\s*$','',s).strip()
    return s


def _extract_holdings_from_html(html_text,source_label):
    parser=_ETFHTMLTableParser()
    parser.feed(html_text or '')

    candidates=[]

    for table in parser.tables:
        header_idx=None
        name_idx=None
        weight_idx=None

        for i,row in enumerate(table[:8]):
            norm=[re.sub(r'\s+','',str(x)).lower() for x in row]
            for j,cell in enumerate(norm):
                if name_idx is None and ('종목명' in cell or cell in ('name','holding','holdings')):
                    name_idx=j
                if weight_idx is None and ('비중' in cell or 'weight' in cell):
                    weight_idx=j
            if name_idx is not None and weight_idx is not None:
                header_idx=i
                break

        if header_idx is None:
            continue

        rows=[]
        for row in table[header_idx+1:]:
            if max(name_idx,weight_idx)>=len(row):
                continue
            name=_clean_external_holding_name(row[name_idx])
            weight=_parse_weight_number(row[weight_idx])

            if not name or weight is None:
                continue
            if weight<0 or weight>100:
                continue

            # 현금/선물환은 주요 주식 구성종목 표에서 제외
            name_n=_norm_theme_text(name)
            if any(x in name_n for x in [
                '설정현금액','원화현금','현금','cash',
                '외국환포워드','fxfwd','선물환'
            ]):
                continue

            rows.append({
                'holding_name':name,
                'weight':float(weight),
                'source':source_label
            })

        if rows:
            df=pd.DataFrame(rows)
            df=df.drop_duplicates(subset=['holding_name'],keep='first')
            df=df.sort_values('weight',ascending=False).reset_index(drop=True)
            candidates.append(df)

    if not candidates:
        return pd.DataFrame(columns=['holding_name','weight','source'])

    # 행이 가장 많은 유효 표를 우선 사용
    candidates.sort(key=lambda x:(len(x),x['weight'].sum()),reverse=True)
    return candidates[0]


def _extract_basis_date_from_html(html_text):
    plain=re.sub(r'<[^>]+>',' ',html_text or '')
    plain=' '.join(plain.split())

    patterns=[
        r'(\d{4})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})일?\s*기준',
        r'(\d{2})[.\-/]\s*(\d{1,2})[.\-/]\s*(\d{1,2})\s*기준',
    ]
    for p in patterns:
        m=re.search(p,plain)
        if not m:
            continue
        y,mn,d=m.groups()
        if len(y)==2:
            y='20'+y
        try:
            return f'{int(y):04d}{int(mn):02d}{int(d):02d}'
        except Exception:
            pass
    return ''


@st.cache_data(ttl=21600,show_spinner=False)
def get_foreign_etf_weights(etf_code,etf_name):
    """
    KRX PDF가 해외 구성종목 비중을 0으로 제공하는 ETF에 한해
    선택한 ETF의 실제 공개 비중 데이터를 보완 조회한다.
    앱 전체 DB를 다시 수집하지 않는다.
    """
    code=str(etf_code).zfill(6)
    name=str(etf_name or '')
    isin=''

    try:
        stock,_mode=_import_pykrx()
        isin=str(stock.get_etf_isin(code) or '').strip()
    except Exception:
        isin=''

    headers={
        'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                     'AppleWebKit/537.36 Chrome/130 Safari/537.36',
        'Accept-Language':'ko-KR,ko;q=0.9,en;q=0.7'
    }

    sources=[]

    # TIGER는 운용사 공개 페이지를 우선 시도
    if isin and name.upper().startswith('TIGER'):
        sources.append((
            f'https://www.tigeretf.com/ko/product/search/detail/index.do?ksdFund={isin}&otherPage=asset',
            'TIGER 운용사 공개 구성종목'
        ))

    # 국내 상장 ETF 전반에 대해 ISIN 기반 공개 구성종목 페이지 보완
    if isin:
        sources.append((
            f'https://www.funetf.co.kr/product/etf/view/{isin}',
            'FunETF 공개 구성종목'
        ))

    # 종목코드 기반 보조 페이지
    sources.append((
        f'https://etf.zeroin.co.kr/etf/{code}',
        'KG제로인 공개 구성종목'
    ))

    errors=[]
    best=pd.DataFrame(columns=['holding_name','weight','source'])
    best_date=''

    for url,label in sources:
        try:
            r=requests.get(url,headers=headers,timeout=12)
            r.raise_for_status()

            df=_extract_holdings_from_html(r.text,label)
            if not df.empty:
                basis=_extract_basis_date_from_html(r.text)

                # 더 많은 유효 구성종목을 주는 출처를 채택.
                if len(df)>len(best):
                    best=df.copy()
                    best_date=basis

                # 20개 이상 확보되면 상세 표시 용도로 충분하므로 종료
                if len(best)>=20:
                    break
        except Exception as e:
            errors.append(f'{label}: {e}')

    return {
        'holdings':best.to_dict('records') if not best.empty else [],
        'basis_date':best_date,
        'error':' | '.join(errors[-3:])
    }


def _weights_are_missing(holdings):
    if holdings is None or holdings.empty or 'weight' not in holdings.columns:
        return True
    w=pd.to_numeric(holdings['weight'],errors='coerce').fillna(0.0)
    return bool(len(w)>0 and float(w.max())<=0.0)


def _prepare_holdings_for_detail(code,etf_name,local_holdings):
    """
    국내 ETF: 로컬 KRX 비중 그대로 사용
    해외 ETF 등 KRX 비중이 모두 0: 공개 구성종목 데이터로 표시용 비중 보완
    """
    if local_holdings is None:
        local_holdings=pd.DataFrame(columns=HOLDING_COLUMNS)

    if not _weights_are_missing(local_holdings):
        return local_holdings.copy(),'KRX 로컬 DB','',False

    fallback=get_foreign_etf_weights(code,etf_name)
    rows=fallback.get('holdings') or []

    if rows:
        ext=pd.DataFrame(rows)
        ext['holding_code']=''
        ext['quantity']=None
        ext['as_of']=fallback.get('basis_date') or ''
        ext['source']=ext.get('source','해외 ETF 비중 보완')
        cols=[
            'holding_code','holding_name','weight',
            'quantity','as_of','source'
        ]
        for c in cols:
            if c not in ext.columns:
                ext[c]=None
        ext['weight']=pd.to_numeric(ext['weight'],errors='coerce')
        ext=ext.dropna(subset=['weight'])
        ext=ext[ext['weight']>0]
        ext=ext.sort_values('weight',ascending=False).reset_index(drop=True)

        source=str(ext['source'].iloc[0]) if not ext.empty else '해외 ETF 공개 구성종목'
        return ext[cols],source,fallback.get('basis_date') or '',True

    return local_holdings.copy(),'KRX PDF · 해외종목 비중 미제공','',True

def render_etf_detail(etf_code,key_prefix='detail'):
    code=_normalize_etf_identifier(etf_code)
    market=''
    if st.session_state.get('selected_etf_code')==code:
        market=st.session_state.get('selected_etf_market','')
    if market in ('미국','US') or (market!='KRX' and not _is_krx_etf_identifier(code)):
        return render_us_etf_detail(code,key_prefix=key_prefix)

    master_row=get_etf_master_local(code,db_token())
    local_holdings=get_etf_holdings_local(code,db_token())

    etf_name=str(
        master_row.get('etf_name')
        or st.session_state.get('selected_etf_name')
        or code
    )

    holdings,holding_source,fallback_basis_date,used_fallback=_prepare_holdings_for_detail(
        code,
        etf_name,
        local_holdings
    )

    st.markdown('---')
    st.subheader(f'📈 {etf_name} · {code}')
    st.caption('선택한 ETF의 가격차트와 로컬 DB 구성종목입니다. · 전체 너비 상세조회')

    basis_date='-'
    if fallback_basis_date:
        basis_date=str(fallback_basis_date)
    elif master_row.get('as_of'):
        basis_date=str(master_row.get('as_of'))
    elif not holdings.empty and 'as_of' in holdings.columns:
        basis_date=str(holdings['as_of'].iloc[0])

    local_count=len(local_holdings) if local_holdings is not None else 0
    display_count=len(holdings)
    count_text=f'{local_count:,}개' if local_count else f'{display_count:,}개'

    info_cols=st.columns(4)
    info_cols[0].metric('ETF 코드',code)
    info_cols[1].metric('구성종목',count_text)
    info_cols[2].metric('구성 기준일',basis_date)
    info_cols[3].metric('추종지수',str(master_row.get('index_name') or '-')[:28])

    chart_col,holding_col=st.columns([1.2,1],gap='medium')

    with chart_col:
        st.markdown('#### 가격 차트')
        st.caption('차트 엔진: 네이버 · Yahoo · KRX 자동 전환 | 2026-10-30-FALLBACK-V2')
        period=st.radio(
            '조회기간',
            ['1개월','3개월','6개월','1년'],
            index=2,
            horizontal=True,
            key=f'{key_prefix}_period_{code}'
        )

        try:
            with st.spinner('선택 ETF 가격차트를 불러오는 중...'):
                price_result=get_etf_price_history(code,period)
                price_df=price_result['data']

            if price_df.empty:
                st.warning('가격 데이터 제공처 3곳에서 모두 조회에 실패했습니다. 잠시 후 다시 시도해 주세요.')
                if price_result.get('error'):
                    st.caption(f"가격 조회 진단: {price_result['error']}")
            else:
                p=price_df[['날짜','종가']].dropna().sort_values('날짜').copy()
                last=float(p['종가'].iloc[-1])
                prev=float(p['종가'].iloc[-2]) if len(p)>=2 else last
                change=((last/prev)-1)*100 if prev else 0.0

                m1,m2=st.columns(2)
                m1.metric('최근 종가',f'{last:,.0f}원',f'{change:+.2f}%')
                m2.metric('조회 데이터',f'{len(p):,}일')

                st.altair_chart(
                    alt.Chart(p).mark_line(color='#008878').encode(
                        x=alt.X('날짜:T', title='날짜'),
                        y=alt.Y('종가:Q', title='종가 (원)', scale=alt.Scale(zero=False)),
                        tooltip=[alt.Tooltip('날짜:T'), alt.Tooltip('종가:Q', format=',.0f')]
                    ).properties(height=390, background='white').configure_axis(
                        labelColor='#536F64', titleColor='#203D35', gridColor='#E1EBE6'
                    ).configure_view(stroke='#CFDFD9').interactive(),
                    use_container_width=True, theme=None
                )

                st.caption(
                    f"{p['날짜'].min():%Y-%m-%d} ~ {p['날짜'].max():%Y-%m-%d} · "
                    f"가격 출처: {price_result['source']} · 구성종목은 기존 로컬 DB에서 별도 조회"
                )

        except Exception as e:
            st.warning(
                '가격차트를 불러오지 못했습니다. 구성종목은 로컬 DB 데이터로 계속 확인할 수 있습니다. '
                f'차트 오류: {e}'
            )

    with holding_col:
        st.markdown('#### 주요 구성종목')

        if used_fallback and not holdings.empty and pd.to_numeric(
            holdings.get('weight',pd.Series(dtype=float)),
            errors='coerce'
        ).fillna(0).max()>0:
            st.caption(f'비중 출처: {holding_source}')
        elif used_fallback:
            st.info(
                '이 해외 ETF는 KRX PDF에서 구성종목명은 제공되지만 비중은 0으로 제공됩니다. '
                '외부 공개 비중 보완 조회도 실패하여 0.00%를 실제 비중으로 표시하지 않습니다.'
            )

        if holdings.empty:
            st.info('현재 로컬 DB에 이 ETF의 구성종목 데이터가 없습니다.')
        else:
            holdings=holdings.copy()
            holdings['weight']=pd.to_numeric(
                holdings.get('weight',0),
                errors='coerce'
            )

            valid_weight=holdings['weight'].fillna(0)>0

            if valid_weight.any():
                # 실제 양수 비중이 확보된 경우에만 비중 차트/숫자를 표시
                holdings=holdings.sort_values(
                    'weight',
                    ascending=False,
                    na_position='last'
                ).reset_index(drop=True)

                top=holdings[holdings['weight']>0].head(10).copy()

                chart_top=top[['holding_name','weight']].copy()
                chart_top=chart_top[
                    chart_top['holding_name'].fillna('').astype(str).str.len()>0
                ]
                chart_top=chart_top.sort_values('weight',ascending=False)

                if not chart_top.empty:
                    st.altair_chart(
                        alt.Chart(chart_top).mark_bar(color='#008878').encode(
                            x=alt.X('weight:Q', title='편입비중 (%)',axis=alt.Axis(format='.1f')),
                            y=alt.Y('holding_name:N',sort='-x',title=None,axis=alt.Axis(labelLimit=150)),
                            tooltip=[alt.Tooltip('holding_name:N', title='구성종목'),
                                     alt.Tooltip('weight:Q', title='비중 (%)', format='.2f')]
                        ).properties(height=300, background='white').configure_axis(
                            labelColor='#536F64', titleColor='#203D35', gridColor='#E1EBE6'
                        ).configure_view(stroke='#CFDFD9'),
                        use_container_width=True, theme=None
                    )
                    st.caption('상위 구성종목 편입비중(%) · 비중 높은 순')

                holding_show=holdings.loc[
                    holdings['weight']>0,
                    ['holding_name','weight']
                ].copy().rename(columns={
                    'holding_name':'구성종목',
                    'weight':'비중(%)'
                })

                st.dataframe(
                    holding_show,
                    use_container_width=True,
                    hide_index=True,
                    height=420,
                    column_config={
                        '구성종목':st.column_config.TextColumn(
                            '구성종목',
                            width='medium'
                        ),
                        '비중(%)':st.column_config.NumberColumn(
                            '비중(%)',
                            format='%.2f%%',
                            width='small'
                        )
                    }
                )

            else:
                # KRX 해외 ETF PDF의 0.0은 실제 0%가 아니므로 비중 숫자를 숨긴다.
                name_only=holdings[['holding_name']].copy()
                name_only=name_only[
                    name_only['holding_name'].fillna('').astype(str).str.len()>0
                ]
                name_only=name_only.rename(columns={'holding_name':'구성종목'})

                st.dataframe(
                    name_only,
                    use_container_width=True,
                    hide_index=True,
                    height=420,
                    column_config={
                        '구성종목':st.column_config.TextColumn(
                            '구성종목',
                            width='large'
                        )
                    }
                )
                st.caption('KRX 원자료에서 해외 구성종목 비중이 제공되지 않아 종목명만 표시합니다.')

            # 원래 KRX 로컬 구성종목 전체도 확인 가능
            with st.expander('전체 구성종목 상세정보'):
                source_df=local_holdings.copy() if not local_holdings.empty else holdings.copy()

                detail_cols=[
                    c for c in [
                        'holding_name','holding_code','weight','quantity','as_of'
                    ] if c in source_df.columns
                ]
                detail_show=source_df[detail_cols].copy().rename(columns={
                    'holding_name':'구성종목',
                    'holding_code':'종목코드',
                    'weight':'비중(%)',
                    'quantity':'수량',
                    'as_of':'기준일'
                })

                # 전부 0인 해외 ETF는 오해 방지를 위해 비중 칼럼 제거
                if (
                    '비중(%)' in detail_show.columns
                    and not detail_show.empty
                    and pd.to_numeric(
                        detail_show['비중(%)'],
                        errors='coerce'
                    ).fillna(0).max()<=0
                ):
                    detail_show=detail_show.drop(columns=['비중(%)'])

                if {"구성종목","비중(%)"}.issubset(detail_show.columns):
                    mg264.ranking("편입 비중 상위 · 막대는 1위 대비",zip(detail_show["구성종목"],detail_show["비중(%)"]),"%",2)
                st.dataframe(
                    detail_show,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        '비중(%)':st.column_config.NumberColumn(format='%.2f%%')
                    } if '비중(%)' in detail_show.columns else None
                )


# 기존 CSV가 있다면 네트워크 접속 없이 SQLite로 1회 변환
try:
    with _etf_bootstrap():
        _db_startup_state=_db_startup_restore()
        _migrated=migrate_existing_csv_to_db()
except Exception:
    _migrated=False

_status={}
try:
    if db_available():
        with _db_connect() as _c:
            _exists=_c.execute("SELECT name FROM sqlite_master WHERE name='etf_sync_meta'").fetchone()
            if _exists:
                _r=_c.execute("SELECT value FROM etf_sync_meta WHERE key='collection_status'").fetchone()
                if _r:
                    _status=json.loads(_r[0])
    if db_available():
        with _db_connect() as _c:
            _basis=_c.execute("SELECT MIN(as_of),MAX(as_of),MAX(collected_at) FROM etf_master").fetchone()
        if _basis and _basis[1]:
            _status['as_of']=str(_basis[1])
            _status['collected_at']=str(_basis[2] or '')
            if _basis[0]!=_basis[1]:
                _status['mixed_dates']=True
except Exception:
    _status={}

_theme_info={'rebuilt':False,'mapped_etfs':0,'rows':0,'generated_at':''}
_theme_error=''
if db_available():
    try:
        # Read-only on ordinary page loads. Manual theme rebuild requires ADMIN_PASSWORD.
        _theme_info=theme_map_stats()
        _theme_info['rebuilt']=False
    except Exception as _e:
        _theme_error=str(_e)

_token=db_token()
master=load_master_db(_token)
_stats=local_db_stats()
_theme_stats=theme_map_stats()


# =========================================================
# LOCAL DB STATUS / MANUAL UPDATE
# =========================================================


_db_cloud_indicator()
_db_manual_backup_controls()

with st.expander('🧪 배포환경 진단', expanded=False):
    import sys as _sys
    st.write('Python:', _sys.version.split()[0])
    st.write('실행 파일:', _sys.executable)
    try:
        import pykrx as _pk
        st.success(f"pykrx 설치됨 · {getattr(_pk,'__version__',getattr(_pk,'version','버전 미확인'))}")
    except Exception as _e:
        st.error(f"pykrx 미설치/로드 실패 · {_e}")
    try:
        import yfinance as _yf
        st.success(f"yfinance 설치됨 · {getattr(_yf,'__version__','버전 미확인')} · 미국상장 ETF 조회 가능")
    except Exception as _e:
        st.warning(f"yfinance 미설치 · 미국상장 ETF 상세조회 제한 · {_e}")



# =========================================================
# SECTOR MOMENTUM — current/latest ETF prices, refresh on demand
# The proxy is ONE unlevered representative ETF per theme, not a sector index.
# Data is never written to the local/cloud ETF database.
# =========================================================

_KR_SECTOR_PROXIES=[
    ('반도체',('반도체',),('091160','396500')),
    ('2차전지',('2차전지','2차 전지'),('305720','305540')),
    ('방산',('방산','방위산업'),('449450',)),
    ('전력기기',('전력기기','전력인프라','AI전력','전력설비'),()),
    ('로봇',('로봇',),('445290',)),
    ('바이오',('바이오','헬스케어'),('143860',)),
    ('금융·은행',('금융','은행'),('091220','139270')),
    ('자동차',('자동차',),('091180',)),
    ('조선',('조선',),()),
    ('인터넷',('인터넷','플랫폼'),()),
    ('게임',('게임',),()),
    ('화장품',('화장품',),())
]

# 미국은 전체 ETF가 아니라 대표 ETF 후보 목록만 비교 (앱 화면에도 표시).
_US_SECTOR_PROXIES=[
    ('반도체','SOXX','iShares Semiconductor ETF'),
    ('반도체','SMH','VanEck Semiconductor ETF'),
    ('반도체','SOXQ','Invesco PHLX Semiconductor ETF'),
    ('기술·AI','XLK','Technology Select Sector SPDR'),
    ('기술·AI','VGT','Vanguard Information Technology ETF'),
    ('기술·AI','IYW','iShares U.S. Technology ETF'),
    ('방산·항공','ITA','iShares U.S. Aerospace & Defense ETF'),
    ('방산·항공','XAR','SPDR S&P Aerospace & Defense ETF'),
    ('방산·항공','PPA','Invesco Aerospace & Defense ETF'),
    ('로봇·자동화','BOTZ','Global X Robotics & AI ETF'),
    ('로봇·자동화','ROBO','ROBO Global Robotics & Automation ETF'),
    ('바이오','XBI','SPDR S&P Biotech ETF'),
    ('바이오','IBB','iShares Biotechnology ETF'),
    ('바이오','BBH','VanEck Biotech ETF'),
    ('금융','XLF','Financial Select Sector SPDR'),
    ('금융','VFH','Vanguard Financials ETF'),
    ('금융','IYF','iShares U.S. Financials ETF'),
    ('에너지','XLE','Energy Select Sector SPDR'),
    ('에너지','VDE','Vanguard Energy ETF'),
    ('에너지','IYE','iShares U.S. Energy ETF'),
    ('전력·유틸리티','XLU','Utilities Select Sector SPDR'),
    ('전력·유틸리티','VPU','Vanguard Utilities ETF'),
    ('전력·유틸리티','IDU','iShares U.S. Utilities ETF'),
    ('산업재','XLI','Industrial Select Sector SPDR'),
    ('산업재','VIS','Vanguard Industrials ETF'),
    ('산업재','IYJ','iShares U.S. Industrials ETF'),
    ('헬스케어','XLV','Health Care Select Sector SPDR'),
    ('헬스케어','VHT','Vanguard Health Care ETF'),
    ('헬스케어','IYH','iShares U.S. Healthcare ETF'),
    ('소비재','XLY','Consumer Discretionary Select Sector SPDR'),
    ('소비재','VCR','Vanguard Consumer Discretionary ETF'),
    ('소비재','IYC','iShares U.S. Consumer Discretionary ETF'),
    ('커뮤니케이션','XLC','Communication Services Select Sector SPDR'),
    ('커뮤니케이션','VOX','Vanguard Communication Services ETF'),
    ('커뮤니케이션','FCOM','Fidelity MSCI Communication Services ETF')
]


def _sector_kr_representatives(master_frame):
    """Use every matching non-leveraged ETF in the local master, not one preferred issuer."""
    if master_frame is None or master_frame.empty or not {'etf_code','etf_name'}.issubset(master_frame.columns):
        return []
    source=master_frame[['etf_code','etf_name']].dropna().copy()
    source['etf_code']=source['etf_code'].astype(str).str.strip().str.zfill(6)
    source=source[source['etf_code'].str.fullmatch(r'[0-9A-Z]{6}',na=False)].drop_duplicates('etf_code')
    source['etf_name']=source['etf_name'].astype(str)
    excluded=r'인버스|레버리지|커버드콜|2X|3X|선물|채권|단기채|금리|머니마켓'
    source=source[~source['etf_name'].str.contains(excluded,case=False,regex=True,na=False)]
    result=[]
    for theme,words,_preferred in _KR_SECTOR_PROXIES:
        match=source[source['etf_name'].str.contains(
            '|'.join(re.escape(word) for word in words),case=False,regex=True,na=False
        )].sort_values(['etf_name','etf_code'])
        for row in match.itertuples(index=False):
            result.append({'업종':theme,'티커':row.etf_code,'대표 ETF':row.etf_name})
    return result


def _sector_number(value):
    try:
        return float(str(value).replace(',','').replace('%','').strip())
    except (TypeError,ValueError):
        return float('nan')


def _sector_kst_quote_time(raw):
    """Show quote time in Korea Standard Time; do not invent missing timestamps."""
    from zoneinfo import ZoneInfo
    value=str(raw or '').strip()
    if not value:
        return '시각 미제공'
    if re.fullmatch(r'\d{2}:\d{2}(?::\d{2})?',value):
        return value[:5]+' KST'
    try:
        stamp=pd.to_datetime(value,errors='coerce')
        if pd.isna(stamp):
            return '시각 미제공'
        if stamp.tzinfo is None:
            stamp=stamp.tz_localize(ZoneInfo('Asia/Seoul'))
        else:
            stamp=stamp.tz_convert(ZoneInfo('Asia/Seoul'))
        return stamp.strftime('%Y-%m-%d %H:%M KST')
    except (TypeError,ValueError,OverflowError):
        return '시각 미제공'


@st.cache_data(ttl=120,show_spinner=False)
def _sector_kr_quotes(proxies):
    """Naver quotes for every matching ETF; missing quotes are excluded, never invented."""
    if not proxies:
        return {'rows':pd.DataFrame(),'error':'조회할 ETF가 없습니다.',
                'source':'네이버 금융','total':0}
    codes=list(dict.fromkeys(code for _theme,code,_name in proxies))
    details={}
    headers={'User-Agent':'Mozilla/5.0','Referer':'https://finance.naver.com/',
             'Accept':'application/json, text/plain, */*'}
    for start in range(0,len(codes),8):
        batch=codes[start:start+8]
        try:
            response=requests.get('https://polling.finance.naver.com/api/realtime',
                                  params={'query':'SERVICE_ITEM:'+','.join(batch)},
                                  headers=headers,timeout=8)
            response.raise_for_status()
            areas=response.json().get('result',{}).get('areas',[])
            for area in areas:
                for q in area.get('datas',[]):
                    if isinstance(q,dict) and q.get('cd'):
                        details[str(q['cd']).zfill(6)]=q
        except Exception:
            continue

    # If a bulk response omits instruments, sample evenly across EVERY theme.
    # Parallel bounded fallback prevents the first theme from monopolizing requests.
    missing=set(code for code in codes if code not in details)
    by_theme={}
    for theme,code,_name in proxies:
        if code in missing and code not in by_theme.setdefault(theme,[]):
            by_theme[theme].append(code)
    fallback=[]
    while len(fallback)<48 and any(by_theme.values()):
        for theme_codes in by_theme.values():
            if theme_codes:
                code=theme_codes.pop(0)
                if code not in fallback:
                    fallback.append(code)
            if len(fallback)>=48:
                break

    if fallback:
        from concurrent.futures import ThreadPoolExecutor, as_completed
        def _single_quote(code):
            try:
                response=requests.get('https://polling.finance.naver.com/api/realtime',
                                      params={'query':'SERVICE_ITEM:'+code},
                                      headers=headers,timeout=4)
                response.raise_for_status()
                for area in response.json().get('result',{}).get('areas',[]):
                    for q in area.get('datas',[]):
                        if isinstance(q,dict) and str(q.get('cd','')).zfill(6)==code:
                            return code,q
            except Exception:
                pass
            return code,None

        with ThreadPoolExecutor(max_workers=10) as executor:
            futures=[executor.submit(_single_quote,code) for code in fallback]
            for future in as_completed(futures):
                code,quote=future.result()
                if quote is not None:
                    details[code]=quote

    rows=[]
    for theme,code,name in proxies:
        q=details.get(code)
        if not q:
            continue
        price=_sector_number(q.get('nv'))
        change=_sector_number(q.get('cr'))
        if not pd.notna(price) or not pd.notna(change) or price<=0 or abs(change)>100:
            continue
        sign=str(q.get('rf',''))
        if sign in ('4','5'):
            change=-abs(change)
        elif sign in ('1','2'):
            change=abs(change)
        amount=_sector_number(q.get('aa'))
        rows.append({'업종':theme,'대표 ETF':name,'티커':code,
                     '현재가(원)':price,'등락률(%)':round(change,2),
                     '거래대금(억원)':round(amount/1e8,1) if pd.notna(amount) else float('nan'),
                     '시세시각':_sector_kst_quote_time(q.get('localTradedAt'))})
    valid=len({row['티커'] for row in rows})
    return {'rows':pd.DataFrame(rows),
            'error':f'시세 수신 {valid}/{len(codes)}개 종목' if valid<len(codes) else '',
            'source':'네이버 금융 공개 시세 (지연 가능)','total':len(codes)}


@st.cache_data(ttl=120,show_spinner=False)
def _sector_us_quotes():
    """Latest completed 5-minute bar vs preceding session's 5-minute close."""
    try:
        import yfinance as yf
        from zoneinfo import ZoneInfo
        symbols=[p[1] for p in _US_SECTOR_PROXIES]
        prices=yf.download(symbols,period='5d',interval='5m',
                           auto_adjust=False,prepost=False,group_by='ticker',
                           progress=False,threads=6,timeout=14)
        if prices is None or prices.empty:
            raise ValueError('Yahoo 장중 데이터 응답 없음')
        rows=[]
        for theme,ticker,name in _US_SECTOR_PROXIES:
            try:
                series=prices[ticker] if isinstance(prices.columns,pd.MultiIndex) else prices
                values=series[['Close','Volume']].copy()
                values['Close']=pd.to_numeric(values['Close'],errors='coerce')
                values=values.dropna(subset=['Close'])
                values=values[values['Close']>0]
                if values.empty:
                    continue
                dates=pd.to_datetime(values.index)
                if dates.tz is None:
                    dates=dates.tz_localize('America/New_York')
                else:
                    dates=dates.tz_convert('America/New_York')
                values['session']=[d.date().isoformat() for d in dates]
                sessions=values['session'].drop_duplicates().tolist()
                if len(sessions)<2:
                    continue
                today=sessions[-1]
                previous=sessions[-2]
                last=values[values['session']==today].iloc[-1]
                prev=values[values['session']==previous].iloc[-1]
                pct=(float(last['Close'])/float(prev['Close'])-1)*100
                if abs(pct)>100:
                    continue
                stamp=dates[-1].tz_convert(ZoneInfo('Asia/Seoul')).strftime('%Y-%m-%d %H:%M KST')
                rows.append({'업종':theme,'대표 ETF':name,'티커':ticker,
                             '현재가(달러)':round(float(last['Close']),2),
                             '등락률(%)':round(pct,2),'시세시각':stamp})
            except (KeyError,IndexError,TypeError,ValueError):
                continue
        return {'rows':pd.DataFrame(rows),
                'error':'일부 ETF 시세 누락' if len(rows)<len(symbols) else '',
                'source':'Yahoo Finance 5분봉 (지연 가능)'}
    except Exception as exc:
        return {'rows':pd.DataFrame(),'error':f'{type(exc).__name__}: {str(exc)[:120]}',
                'source':'Yahoo Finance'}


def _render_sector_momentum():
    st.markdown('<div class="hv-section-title"><h3>📈 ETF 업종별 등락률 · 시장 모멘텀</h3></div>',
                unsafe_allow_html=True)
    markets,refresh=st.columns([3,1])
    with markets:
        market=st.radio('시장',('🇰🇷 국내','🇺🇸 미국'),horizontal=True,
                        key='sector_momentum_market',label_visibility='collapsed')
    with refresh:
        pressed=st.button('🔄 현재 시세 새로고침',key='sector_momentum_refresh',
                          use_container_width=True)
    if pressed:
        if market=='🇰🇷 국내':
            from sector_pulse import _prices as _shared_sector_prices
            _shared_sector_prices.clear()
        else:
            _sector_us_quotes.clear()
        st.rerun()

    try:
        from zoneinfo import ZoneInfo
        requested_at=datetime.now(ZoneInfo('Asia/Seoul')).strftime('%Y-%m-%d %H:%M:%S')
        if market=='🇰🇷 국내':
            from sector_pulse import get_domestic_sector_pulse
            full_pulse=get_domestic_sector_pulse()
            instruments=full_pulse['instruments'].copy()
            result={'rows':instruments,'source':full_pulse['source'],
                    'error':full_pulse['error']}
            if not instruments.empty:
                instruments=instruments.dropna(subset=['등락률(%)']).copy()
        else:
            result=_sector_us_quotes()
            instruments=result['rows'].copy()
    except Exception as exc:
        instruments=pd.DataFrame()
        result={'error':f'{type(exc).__name__}: {str(exc)[:120]}','source':'조회 실패'}
        requested_at='-'

    if market=='🇰🇷 국내' and 'full_pulse' in locals():
        missed=full_pulse['summary'].loc[
            full_pulse['summary']['시세확인 ETF'].eq(0),
            ['업종','ETF수','상태']
        ]
        st.caption(
            f"국내 ETF 분류 {len(full_pulse['summary'])}개 자동 점검 · "
            f"시세 확인 {len(full_pulse['summary'])-len(missed)}개 · "
            f"미확인 {len(missed)}개 (미확인은 0%로 처리하지 않음)"
        )
        if not missed.empty:
            with st.expander(f"⚠️ 시세 미확인/미등록 분류 {len(missed)}개 보기", expanded=False):
                st.dataframe(missed, hide_index=True, use_container_width=True)
    if instruments.empty:
        st.warning('업종별 시세를 조회하지 못했습니다. '
                   +str(result.get('error') or '데이터 제공처 연결 상태를 확인하세요.'))
        _render_etf_rising_rank()
        return

    # Equal-weight mean: each ETF counts once within its theme.
    # This is NOT the return of an industry index or market-cap weighted basket.
    summary=(instruments.groupby('업종',as_index=False)
             .agg(**{'등락률(%)':('등락률(%)','mean'),'ETF수':('티커','nunique')}))
    summary['등락률(%)']=summary['등락률(%)'].round(2)
    summary=summary.sort_values('등락률(%)',ascending=False).reset_index(drop=True)
    positive=int((summary['등락률(%)']>0).sum())
    negative=int((summary['등락률(%)']<0).sum())
    best=summary.iloc[0]
    market_code='kr' if market=='🇰🇷 국내' else 'us'
    with st.container(key='sector_summary_cards'):
        a,b,c=st.columns(3)
        with a:
            with st.container(key='sector_best_card'):
                st.metric('최강세 업종',str(best['업종']),f"{best['등락률(%)']:+.2f}%")
        b.metric('↗ 상승 업종',f'{positive}개')
        c.metric('↘ 하락 업종',f'{negative}개')

    st.caption(
        f"시세 조회 요청: {requested_at} KST · {result['source']} · "
        f"업종 {len(summary)}개 / 시세 확인 ETF {instruments['티커'].nunique()}개"
    )
    if market=='🇰🇷 국내':
        st.caption('국내: ETF Finder 테마 분류 DB에서 업종을 자동 구성합니다. '
                   '규모 기준 업종별 최대 12개 비레버리지 ETF를 조회하고 '
                   '시세 확인된 ETF의 등락률을 단순평균합니다. '
                   '표시되지 않은 업종은 위 미확인 목록에서 확인할 수 있습니다.')
    else:
        st.caption('미국: 화면에 등록된 대표 ETF 후보의 단순평균입니다. '
                   '미국 시장 전체 업종 또는 모든 ETF를 집계한 결과는 아닙니다.')
    st.caption('업종지수 수익률이 아니며 레버리지·인버스 상품은 제외합니다. '
               '장중 지연 시세 또는 최근 거래일 시세가 포함될 수 있습니다.')
    if result.get('error'):
        st.caption('데이터 참고: '+str(result['error']))

    # Keep the ETF ranking immediately above the heatmap instructions.
    _render_etf_rising_rank()

    # Broadcast-style sector heatmap (green: gains, red: losses).
    # Tile area tracks absolute sector return (positive and negative equally).
    # Small readability floor prevents near-zero sectors from disappearing.
    # This is neither market-cap nor fund-count weighting.
    import plotly.graph_objects as go
    heat=summary.copy()
    heat['타일크기']=heat['등락률(%)'].abs()+0.30

    def _sector_tile_color(pct):
        if pct>0:
            if pct>=3: return '#075b3d'
            if pct>=1.5: return '#0c744d'
            if pct>=0.7: return '#168760'
            return '#2b9b70'
        if pct<0:
            if pct<=-3: return '#9b2335'
            if pct<=-1.5: return '#b12d42'
            if pct<=-0.7: return '#bf3e50'
            return '#cc5665'
        return '#647a85'

    heat['색상']=heat['등락률(%)'].apply(_sector_tile_color)
    from html import escape as _html_escape
    drill_key='sector_heatmap_clicked_'+market_code
    selected_sector=st.session_state.get(drill_key)
    known_sectors=set(heat['업종'].astype(str))
    if selected_sector not in known_sectors:
        selected_sector=None
        st.session_state.pop(drill_key,None)

    if selected_sector is None:
        st.markdown(
            '<div class="hv-treemap-hint">'
            '👇 아래 업종 네모칸을 클릭하세요! '
            '<strong>해당 업종 ETF 등락률 TOP 5</strong>를 바로 확인할 수 있습니다.'
            '<small>↗ 표시가 있는 타일을 선택하세요 · 녹색 상승 / 빨간색 하락</small>'
            '</div>',
            unsafe_allow_html=True
        )
        st.caption('타일 면적은 업종 평균 등락률의 절댓값에 비례하며 최소 크기를 보정합니다.')
        # Keep the overview flat. The previous two-level Plotly treemap
        # zoomed into a large single sector tile rather than showing ETFs.
        # Capture the sector click in Streamlit and render the ETF view separately.
        overview=go.Figure(go.Treemap(
            ids=['sector/'+str(name) for name in heat['업종']],
            labels=heat['업종'].tolist(),
            parents=['']*len(heat),
            values=heat['타일크기'].tolist(),
            text=[
                f'{_html_escape(str(name))} ↗<br>{float(pct):+.2f}%'
                for name,pct in zip(heat['업종'],heat['등락률(%)'])
            ],
            textinfo='text',
            textfont=dict(size=18,color='white',
                          family='NanumSquareRound, Malgun Gothic, sans-serif'),
            customdata=heat[['등락률(%)','ETF수']].to_numpy(),
            hovertemplate=(
                '%{label}<br>업종 ETF 평균 등락률: %{customdata[0]:+.2f}%'
                '<br>집계 ETF: %{customdata[1]}개'
                '<br>클릭: ETF 상위 5개 보기<extra></extra>'
            ),
            marker=dict(
                colors=heat['색상'].tolist(),
                line=dict(color='#F4F8F7',width=3)
            ),
            tiling=dict(packing='squarify',pad=3),
            pathbar=dict(visible=False),
            maxdepth=1,
            sort=False
        ))
        overview.update_layout(
            margin=dict(l=2,r=2,t=2,b=2),
            height=445,
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(family='NanumSquareRound, Malgun Gothic, sans-serif'),
            uniformtext=dict(minsize=11,mode='hide')
        )
        clicked=st.plotly_chart(
            overview,use_container_width=True,
            config={'displayModeBar':False},
            key='sector_heatmap_overview_'+market_code,
            on_select='rerun',
            selection_mode='points'
        )
        try:
            click_points=clicked['selection']['points']
        except (KeyError,TypeError,AttributeError):
            click_points=[]
        if click_points:
            clicked_id=str(click_points[0].get('id') or '')
            clicked_name=clicked_id.removeprefix('sector/')
            if clicked_id.startswith('sector/') and clicked_name in known_sectors:
                st.session_state[drill_key]=clicked_name
                st.session_state['sector_momentum_detail_'+market_code]=clicked_name
                st.rerun()

        # Streamlit builds without hierarchical plot-click support can use
        # this explicit selector. It also offers an accessible keyboard route.
        with st.expander('⌄ 업종 직접 선택 (타일 클릭이 안 될 때)',expanded=False):
            manual_sector=st.selectbox(
                'ETF 상위 5개를 확인할 업종',
                ['업종 선택']+heat['업종'].astype(str).tolist(),
                key='sector_heatmap_manual_'+market_code
            )
            if manual_sector!='업종 선택':
                st.session_state[drill_key]=manual_sector
                st.session_state['sector_momentum_detail_'+market_code]=manual_sector
                st.rerun()
    else:
        left,right=st.columns([4,1])
        with left:
            sector_avg=float(heat.loc[
                heat['업종'].astype(str)==selected_sector,'등락률(%)'
            ].iloc[0])
            st.markdown(
                f'#### {_html_escape(selected_sector)} ETF 등락률 TOP 5'
            )
            st.caption(
                f'업종 평균 {sector_avg:+.2f}% · 조회된 개별 ETF 중 등락률이 높은 순'
            )
        with right:
            if st.button('← 전체 업종으로',key='sector_heatmap_back_'+market_code,
                         use_container_width=True):
                st.session_state.pop(drill_key,None)
                st.session_state['sector_heatmap_manual_'+market_code]='업종 선택'
                st.rerun()

        leaders=(
            instruments.loc[instruments['업종'].astype(str)==selected_sector]
            .sort_values('등락률(%)',ascending=False)
            .drop_duplicates('티커',keep='first')
            .head(5)
        )
        if leaders.empty:
            st.info('이 업종의 ETF 시세가 없습니다.')
        else:
            tiles=st.columns(len(leaders),gap='small')
            for rank,(_,row) in enumerate(leaders.iterrows(),1):
                etf_name=str(row['대표 ETF'])
                etf_code=str(row['티커'])
                pct=float(row['등락률(%)'])
                fill=_sector_tile_color(pct)
                with tiles[rank-1]:
                    st.markdown(
                        '<div style="height:157px;background:'+fill+';'
                        'border-radius:8px;padding:13px 11px;color:white;'
                        'box-sizing:border-box;display:flex;flex-direction:column;'
                        'justify-content:space-between;box-shadow:0 1px 5px #1a605224;">'
                        '<div style="font-size:12px;opacity:.90;font-weight:600;">'
                        +str(rank)+'위 · '+_html_escape(etf_code)+'</div>'
                        '<div style="font-size:14px;font-weight:800;line-height:1.3;'
                        'overflow-wrap:anywhere;overflow:hidden;max-height:57px;">'
                        +_html_escape(etf_name)+'</div>'
                        '<div style="font-size:22px;font-weight:800;line-height:1;">'
                        +f'{pct:+.2f}%</div></div>',
                        unsafe_allow_html=True
                    )
            table_columns=['대표 ETF','티커','등락률(%)']
            if market=='🇰🇷 국내':
                table_columns.append('거래대금(억원)')
            st.dataframe(
                leaders[[col for col in table_columns if col in leaders.columns]],
                hide_index=True,use_container_width=True,
                column_config={
                    '대표 ETF':st.column_config.TextColumn('ETF명',width='large'),
                    '등락률(%)':st.column_config.NumberColumn(format='%+.2f')
                }
            )

    st.markdown('#### 🔎 업종별 ETF 상세 비교')
    themes=summary['업종'].tolist()
    chosen=st.selectbox('비교할 업종',themes,
                        key='sector_momentum_detail_'+('kr' if market=='🇰🇷 국내' else 'us'))
    detail=(instruments.loc[instruments['업종']==chosen]
            .sort_values('등락률(%)',ascending=False).reset_index(drop=True))
    if market=='🇰🇷 국내':
        # Count all selected candidates, including ETFs with missing quotes.
        candidate_rows=full_pulse['summary'].loc[full_pulse['summary']['업종']==chosen,'ETF수']
        candidates=int(candidate_rows.iloc[0]) if not candidate_rows.empty else int(detail['티커'].nunique())
    else:
        candidates=len({v[1] for v in _US_SECTOR_PROXIES if v[0]==chosen})
    st.caption(f'{chosen} · 시세 확인 {len(detail)}개 / 대상 {candidates}개 ETF · '
               '등락률 높은 순 · 아래 표는 개별 ETF의 실제 시세')
    if len(detail)<candidates:
        st.warning('일부 ETF의 시세를 받지 못해 해당 종목은 표와 업종 평균에서 제외되었습니다.')

    columns=['대표 ETF','티커']
    columns.append('현재가(원)' if market=='🇰🇷 국내' else '현재가(달러)')
    columns.append('등락률(%)')
    if market=='🇰🇷 국내':
        columns.append('거래대금(억원)')
    columns.append('시세시각')
    st.dataframe(detail[[v for v in columns if v in detail.columns]],
                 hide_index=True,use_container_width=True,
                 height=min(500,max(125,38*len(detail)+38)),
                 column_config={
                     '대표 ETF':st.column_config.TextColumn('ETF명',width='large'),
                     '등락률(%)':st.column_config.NumberColumn('등락률(%)',format='%+.2f'),
                     '시세시각':st.column_config.TextColumn('시세시각 (KST)'),
                     '현재가(원)':st.column_config.NumberColumn('현재가(원)',format='%.0f'),
                     '현재가(달러)':st.column_config.NumberColumn('현재가(달러)',format='%.2f')
                 })


@st.cache_data(ttl=120,show_spinner=False)
def _domestic_etf_rising_snapshot():
    """All KRX ETF rows returned by Naver's ETF listing, not sector proxies."""
    columns=['ETF코드','ETF명','상승률(%)','현재가(원)','거래량(주)','거래대금(억원)']
    try:
        response=requests.get('https://finance.naver.com/api/sise/etfItemList.nhn',
            headers={'User-Agent':'Mozilla/5.0','Referer':'https://finance.naver.com/sise/etf.naver',
                     'Accept':'application/json, text/plain, */*'},
            timeout=(4,12))
        response.raise_for_status()
        items=response.json().get('result',{}).get('etfItemList',[])
        if not isinstance(items,list) or not items:
            raise ValueError('ETF 목록 응답 없음')
        records=[]
        total_codes=set()
        for item in items:
            if not isinstance(item,dict): continue
            code=str(item.get('itemcode') or '').strip().upper()
            name=str(item.get('itemname') or '').strip()
            if not re.fullmatch(r'[0-9A-Z]{6}',code) or not name: continue
            total_codes.add(code)
            price=_sector_number(item.get('nowVal'))
            change=_sector_number(item.get('changeRate'))
            sign=str(item.get('risefall') or '')
            if not pd.notna(price) or price<=0 or not pd.notna(change): continue
            if sign in ('1','2'): change=abs(change)
            elif sign in ('4','5'): change=-abs(change)
            elif sign=='3': 
                if change!=0: continue
            else: continue
            volume=_sector_number(item.get('quant'))
            amount=_sector_number(item.get('amonut'))
            records.append({'ETF코드':code,'ETF명':name,'상승률(%)':round(change,2),
                '현재가(원)':price,'거래량(주)':volume if pd.notna(volume) and volume>=0 else float('nan'),
                '거래대금(억원)':amount/100 if pd.notna(amount) and amount>=0 else float('nan')})
        frame=pd.DataFrame(records,columns=columns).drop_duplicates('ETF코드')
        if frame.empty:
            raise ValueError('유효 ETF 시세 없음')
        fetched=datetime.now(timezone(timedelta(hours=9))).strftime('%Y-%m-%d %H:%M:%S')
        return frame,len(total_codes),fetched,''
    except Exception as exc:
        return pd.DataFrame(columns=columns),0,'',f'{type(exc).__name__}: ETF 목록 시세 조회 실패'


def _render_etf_rising_rank():
    st.markdown('<div class="hv-section-title"><h3>🔥 ETF 상승률 TOP 30</h3></div>',unsafe_allow_html=True)
    st.caption('국내(KRX) 상장 ETF · 네이버 금융 전체 ETF 목록 응답 기준 · 전일 종가 대비 상승률순 · 해외자산에 투자하는 국내상장 ETF 포함')
    c1,c2=st.columns([3,1])
    with c1:
        scope=st.radio('상품 범위',['전체 ETF','레버리지·인버스 제외'],horizontal=True,
            key='etf_rise_scope',label_visibility='collapsed')
    with c2:
        if st.button('🔄 순위 새로고침',key='etf_rising_refresh',use_container_width=True):
            _domestic_etf_rising_snapshot.clear()
    with st.spinner('국내 ETF 전체 시세 조회 중...'):
        frame,total,fetched,error=_domestic_etf_rising_snapshot()
    if error:
        st.warning(error+' · 업종별 모멘텀 및 기존 검색 기능은 계속 사용할 수 있습니다.')
        return
    eligible=frame
    if scope=='레버리지·인버스 제외':
        eligible=frame[~frame['ETF명'].str.contains(r'레버리지|인버스|2X|3X',case=False,regex=True,na=False)]
    ranked=eligible[eligible['상승률(%)']>0].sort_values(
        ['상승률(%)','거래량(주)','ETF코드'],ascending=[False,False,True],na_position='last').head(30).reset_index(drop=True)
    st.caption(f'조회 {fetched} KST · 목록 {total:,}개 / 시세 확인 {len(frame):,}개 / 필터 대상 {len(eligible):,}개 · 2분 캐시 · 시세 지연 또는 최근 거래일 값일 수 있음')
    if len(frame)<total:
        st.warning('일부 ETF 시세가 누락되었습니다. 확인된 종목 내 순위입니다.')
    if ranked.empty:
        st.info('조회 범위에 상승 ETF가 없습니다.')
        return
    ranked.insert(0,'순위',range(1,len(ranked)+1))
    st.caption('ETF 행을 클릭하면 바로 아래에 가격 차트와 구성종목이 표시됩니다.')
    view=ranked[['순위','ETF명','ETF코드','상승률(%)','현재가(원)','거래량(주)','거래대금(억원)']]
    # Tie the selection to the ordered identifiers to avoid incorrect selection on refresh.
    order_key=_db_hashlib.sha256('|'.join(view['ETF코드']).encode()).hexdigest()[:16]
    styled=view.style.apply(lambda col: ['color:#c83d38;font-weight:700']*len(col),subset=['상승률(%)'])
    event=st.dataframe(styled,use_container_width=True,hide_index=True,height=560,
        on_select='rerun',selection_mode='single-row',key='etf_rise_'+scope+'_'+order_key,
        column_config={'순위':st.column_config.NumberColumn(width='small',format='%d'),
            'ETF명':st.column_config.TextColumn(width='large'),
            'ETF코드':st.column_config.TextColumn(width='small'),
            '상승률(%)':st.column_config.NumberColumn(format='%+.2f%%'),
            '현재가(원)':st.column_config.NumberColumn(format='%d'),
            '거래량(주)':st.column_config.NumberColumn(format='%d'),
            '거래대금(억원)':st.column_config.NumberColumn(format='%.2f')})
    try:
        picked=list(event.selection.rows)
    except (TypeError,AttributeError,KeyError):
        picked=[]
    if picked and 0<=picked[0]<len(ranked):
        selected=ranked.iloc[picked[0]]
        _set_selected_etf(selected['ETF코드'],selected['ETF명'],'etf_rising_rank','KRX')
        with st.container(key='etf_rising_full_detail'):
            render_etf_detail(selected['ETF코드'],key_prefix='etf_rising_detail')


_render_sector_momentum()


with st.container(key='db_summary_cards'):
    mg264.cards(("저장 ETF",f"{_stats['etfs']:,}개"),("구성종목",f"{_stats['holdings']:,}개"),
                ("기준일",_status.get('as_of','-')),("DB 방식","SQLite"))

if _status.get('collected_at'):
    st.caption('실제 DB 수집 시각: '+str(_status['collected_at']))
if _status.get('mixed_dates'):
    st.warning('DB에 서로 다른 기준일이 섞여 있습니다.')
try:
    _basis_age=(datetime.now(timezone(timedelta(hours=9))).date()-datetime.strptime(str(_status.get('as_of','')),'%Y%m%d').date()).days
    if _basis_age>4:
        st.warning(f"ETF 구성종목 DB 기준일이 {_basis_age}일 전입니다. 최신 시세와 별개이며 아래 KRX 업데이트 결과를 확인하세요.")
except (TypeError,ValueError):
    pass
if st.session_state.get('_etf_update_result'):
    _last=st.session_state['_etf_update_result']
    _display={'success':st.success,'warning':st.warning,'error':st.error}.get(_last['level'],st.info)
    _display(_last['message'])

if _migrated:
    st.success('기존 CSV 데이터를 로컬 SQLite DB로 자동 변환했습니다. KRX 재조회는 하지 않았습니다.')

if db_available():
    st.success('검색 모드: KRX 로컬 DB + 미국상장 ETF 카탈로그 · 일반 검색 시 KRX 전체 재수집 없음')

    if _theme_error:
        st.warning(f'자동 테마 매핑 오류: {_theme_error}')
    else:
        st.caption(
            f"🧠 자동 테마 매핑 · ETF {_theme_stats.get('mapped_etfs',0):,}개 · "
            f"매핑 {_theme_stats.get('rows',0):,}건 · "
            f"생성 {_theme_stats.get('generated_at','-') or '-'}"
        )
        if _theme_info.get('rebuilt'):
            st.success('ETF명·추종지수·구성종목을 기준으로 테마 매핑을 자동 생성했습니다.')

        if _etf_admin_button('🧠 테마 매핑 다시 생성', 'theme_rebuild'):
            with _etf_authorized_write('theme_rebuild'):
                with st.spinner('로컬 DB에서 테마를 다시 분류하는 중...'):
                    _new_theme=ensure_theme_map(force=True)
                    _db_cloud_push()
                    st.cache_data.clear()
                st.success(
                    f"테마 매핑 완료 · ETF {_new_theme.get('mapped_etfs',0):,}개 · "
                    f"매핑 {_new_theme.get('rows',0):,}건"
                )
                st.rerun()
else:
    st.info('아직 로컬 DB가 없습니다. 아래 버튼을 한 번 실행해 최초 DB를 생성하세요.')

_krx_ready=bool(_secret_or_env('KRX_ID') and _secret_or_env('KRX_PW'))
if _krx_ready:
    st.caption('🔐 KRX 로그인 정보: Secrets 자동 사용 · pykrx는 requirements.txt에서 배포 시 설치')
else:
    st.warning('KRX 업데이트용 Secrets가 없습니다. .streamlit/secrets.toml에 KRX_ID와 KRX_PW를 저장해 주세요.')

with st.expander('🔄 KRX에서 로컬 DB 새로고침',expanded=not db_available()):
    st.caption(
        '이 버튼을 누를 때만 KRX 전체 데이터를 조회합니다. '
        '저장 완료 후 종목검색·테크트리·ETF 조회는 모두 로컬 DB에서 실행됩니다.'
    )

    _same_date=st.checkbox('동일 기준일도 다시 수집 (기존 DB 보완용)',value=False,key='_etf_force_same_date')
    st.caption('관리자 비밀번호 입력 후 인증 후 실행을 눌러야 실제 수집합니다. 최신 구성종목을 확인한 후에만 기존 DB를 교체합니다.')
    if _etf_admin_button('KRX 전체 데이터로 로컬 DB 업데이트', 'krx_update',
                         button_type='primary', use_container_width=True):
        with _etf_authorized_write('krx_update'):
            if not _krx_ready:
                st.error('secrets.toml의 KRX_ID / KRX_PW를 먼저 확인해 주세요.')
                st.stop()

            bar=st.progress(0,text='KRX ETF 데이터를 로컬 DB용으로 수집하는 중...')

            def _progress(i,total,ticker,failed):
                bar.progress(
                    min(i/max(total,1),1.0),
                    text=f'{i:,}/{total:,} · {ticker} · 실패 {failed:,}건'
                )

            st.session_state.pop('_etf_update_result',None)
            _old_basis=str(_status.get('as_of','') or '')
            _local_saved=False
            try:
                stock,_mode=_import_pykrx()
                _new_basis,_tickers=_find_latest_market_date(stock,minimum_date=_old_basis)
                if _old_basis and _new_basis<_old_basis:
                    raise RuntimeError('KRX 기준일이 기존 DB보다 과거입니다. 기존 DB 유지.')
                if _old_basis==_new_basis and not _same_date:
                    st.session_state['_etf_update_result']={'level':'warning','message':f'KRX 구성종목 확인 결과: {_new_basis}. 기존 DB와 동일한 기준일이라 재수집하지 않았습니다. 더 최신 자료는 아직 확인되지 않았습니다.'}
                    bar.empty()
                    st.rerun()
                _m,_h,_new_status=collect_krx_etf_snapshot(progress=_progress,market_snapshot=(_new_basis,_tickers))
                save_local_db(_m,_h,status=_new_status)
                _local_saved=True
                with _db_connect() as _verify:
                    _saved=_verify.execute("SELECT MIN(as_of),MAX(as_of),COUNT(*) FROM etf_master").fetchone()
                    _saved_h=_verify.execute("SELECT MIN(as_of),MAX(as_of),COUNT(*) FROM etf_holdings").fetchone()
                if _saved!=(_new_basis,_new_basis,len(_m)) or _saved_h!=(_new_basis,_new_basis,len(_h)):
                    raise RuntimeError('저장 후 기준일 또는 건수 확인 불일치')
                _notes=[]
                try:
                    ensure_theme_map(force=True)
                except Exception:
                    _notes.append('테마 매핑 재생성 실패: 별도 재생성 필요')
                try:
                    _cloud_configured=bool(_db_cloud_config())
                    if _cloud_configured:
                        _cloud_ok=_db_cloud_push()
                        _notes.append('클라우드 백업 완료' if _cloud_ok else '클라우드 백업 실패: 재부팅 전 영구 저장 확인')
                    else:
                        _notes.append('클라우드 미설정: 재배포 전 DB 다운로드 권장')
                except Exception:
                    _notes.append('클라우드 설정 오류: 로컬 DB만 저장')
                st.cache_data.clear()
                bar.progress(1.0,text='로컬 DB 저장 및 검증 완료')
                _level='warning' if _new_status['failed_etfs'] or any(x for x in _notes if '실패' in x or '미설정' in x or '오류' in x) else 'success'
                _message=f"DB 업데이트 완료: {_old_basis or '-'} → {_new_basis} · ETF {_saved[2]:,}/{_new_status['total_etfs']:,}개 · 구성종목 {_saved_h[2]:,}건 · 실패 {_new_status['failed_etfs']:,}건"
                st.session_state['_etf_update_result']={'level':_level,'message':_message+' · '+' / '.join(_notes)}
                st.rerun()
            except Exception as e:
                if _local_saved:
                    st.cache_data.clear()
                _message=f"업데이트 실패: {e}" + (' · 로컬 DB 저장 후 오류: 실제 기준일을 확인하세요.' if _local_saved else ' · 기존 DB 유지')
                st.session_state['_etf_update_result']={'level':'error','message':_message}
                st.error(_message)


st.divider()



# =========================================================
# ETF DIRECT SEARCH - KRX + US LISTED
# =========================================================

st.markdown('<div class="hv-section-title"><h3>🔎 ETF명 · 코드/티커 빠른검색</h3></div>', unsafe_allow_html=True)
st.caption(
    f'미국상장 ETF 내장 카탈로그 {len(US_ETF_CATALOG):,}종 · QQQ/QQQM/SPY/SOXX/SMH 등은 '
    '인터넷 검색 성공 여부와 관계없이 바로 조회됩니다.'
)

with st.form('direct_etf_search_form',clear_on_submit=False):
    _d1,_d2=st.columns([4,1])
    with _d1:
        direct_query=st.text_input(
            'ETF명 / 코드 / 미국 티커',
            placeholder='예: QQQ, QQQM, SPY, SOXX, KODEX 200, 069500',
            key='direct_etf_query_input'
        )
    with _d2:
        st.write('')
        st.write('')
        direct_clicked=st.form_submit_button(
            '빠른검색',type='primary',use_container_width=True
        )

if direct_clicked:
    _q=str(direct_query or '').strip()
    st.session_state['direct_etf_query_last']=_q
    st.session_state['direct_etf_result']=search_etf_direct(_q)

_direct_result=st.session_state.get('direct_etf_result')
_direct_last=st.session_state.get('direct_etf_query_last','')
if isinstance(_direct_result,pd.DataFrame) and _direct_last:
    if _direct_result.empty:
        st.info(f'"{_direct_last}"와 일치하는 ETF를 찾지 못했습니다.')
    else:
        _direct_show=_direct_result.rename(columns={
            'etf_name':'ETF명','etf_code':'ETF코드/티커','listing_market':'상장시장',
            'issuer':'운용사','aum':'순자산','turnover':'거래대금','fee':'총보수',
            'index_name':'추종지수','as_of':'기준'
        })
        st.success(f'"{_direct_last}" 검색 결과 · {len(_direct_show):,}개')
        st.caption(
            '국내상장 ETF는 로컬 KRX DB, 미국상장 ETF는 내장 카탈로그를 우선 사용하고 '
            '카탈로그에 없는 티커만 Yahoo/yfinance 검색으로 보완합니다.'
        )
        _direct_event=st.dataframe(
            _direct_show,use_container_width=True,hide_index=True,on_select='rerun',
            selection_mode='single-row',key='direct_etf_results_table'
        )
        try:
            _direct_rows=list(_direct_event.selection.rows)
        except Exception:
            _direct_rows=[]
        if _direct_rows:
            _idx=int(_direct_rows[0])
            if 0<=_idx<len(_direct_show):
                _row=_direct_show.iloc[_idx]
                _set_selected_etf(
                    _row.get('ETF코드/티커',''),_row.get('ETF명',''),'direct',_row.get('상장시장','')
                )
        if (
            st.session_state.get('selected_etf_code')
            and st.session_state.get('selected_etf_source')=='direct'
        ):
            render_etf_detail(st.session_state['selected_etf_code'],key_prefix='direct_detail')

st.divider()

# =========================================================
# TREE SEARCH - KRX LOCAL DB + US LISTED CATALOG
# =========================================================

left,right=st.columns([0.82,1.45],gap='large')

with left:
    st.markdown('<div class="hv-section-title"><h3>🌳 ETF 테크트리</h3></div>', unsafe_allow_html=True)
    region=st.radio(
        'STEP 1 · 투자대상',
        list(TREE.keys()),
        horizontal=True,
        key='tree_region'
    )
    if region=='해외자산':
        market_scope=st.radio(
            'STEP 1-1 · ETF 상장시장',
            ['전체','국내상장','미국상장'],
            horizontal=True,
            key='tree_listing_market'
        )
    else:
        market_scope='국내상장'

    asset=st.selectbox(
        'STEP 2 · 자산군',
        list(TREE[region].keys()),
        key='tree_asset'
    )
    sector=st.selectbox(
        'STEP 3 · 산업/테마',
        list(TREE[region][asset].keys()),
        key='tree_sector'
    )
    subsector=st.selectbox(
        'STEP 4 · 세부분야',
        TREE[region][asset][sector],
        key='tree_subsector'
    )

    st.markdown(
        f'<div class="step">{region} → {asset} → {sector} → {subsector}</div>',
        unsafe_allow_html=True
    )

    tree_search_clicked=st.button(
        '🔎 선택 조건으로 ETF 검색',
        type='primary',
        use_container_width=True,
        key='tree_search_button'
    )

    current_tree=(region,asset,sector,subsector,market_scope)

    if tree_search_clicked:
        st.session_state['tree_search_params']=current_tree
        st.session_state['tree_search_requested']=True

    saved_tree=st.session_state.get('tree_search_params')
    if saved_tree and saved_tree!=current_tree:
        st.caption('선택 조건이 변경되었습니다. 새 조건으로 보려면 검색 버튼을 다시 눌러주세요.')
    else:
        st.caption('KRX ETF는 저장된 로컬 DB를 사용하고, 해외자산에서는 미국상장 대표 ETF도 함께 검색합니다.')
    if region=='국내자산' and asset=='주식' and sector=='국내 대표지수':
        st.caption('국내 대표지수 검색에는 레버리지·인버스형 ETF도 포함될 수 있으므로 상품명을 확인하세요.')

with right:
    st.markdown('<div class="hv-section-title"><h3>🔎 조건에 맞는 ETF</h3></div>', unsafe_allow_html=True)

    if not st.session_state.get('tree_search_requested'):
        st.info('왼쪽에서 조건을 선택한 뒤 **선택 조건으로 ETF 검색** 버튼을 눌러주세요.')

    else:
        params=st.session_state.get('tree_search_params')
        if not params:
            st.info('검색 조건을 선택해 주세요.')
        else:
            # 기존 세션(4개 값)이 남아 있어도 안전하게 처리
            if len(params)>=5:
                s_region,s_asset,s_sector,s_subsector,s_market_scope=params[:5]
            else:
                s_region,s_asset,s_sector,s_subsector=params[:4]
                s_market_scope='전체' if s_region=='해외자산' else '국내상장'

            _market_text=(f' → {s_market_scope}' if s_region=='해외자산' else '')
            st.caption(
                f'검색조건: {s_region}{_market_text} → {s_asset} → {s_sector} → {s_subsector}'
            )

            # 국내상장(KRX)과 미국 직접상장 ETF를 상장시장 필터에 맞게 병합한다.
            with st.spinner('ETF 테마 검색 중...'):
                q_krx=pd.DataFrame()
                if s_market_scope!='미국상장' and db_available() and not _theme_error:
                    q_krx=search_theme_db(
                        s_region,s_asset,s_sector,s_subsector
                    )
                    if not q_krx.empty:
                        q_krx=q_krx.copy()
                        q_krx['listing_market']='KRX'

                q_us=pd.DataFrame()
                if s_region=='해외자산' and s_market_scope!='국내상장':
                    q_us=search_us_etf_catalog(
                        s_region,s_asset,s_sector,s_subsector
                    )

                _parts=[x for x in [q_krx,q_us] if isinstance(x,pd.DataFrame) and not x.empty]
                q=pd.concat(_parts,ignore_index=True,sort=False) if _parts else pd.DataFrame()
                if not q.empty:
                    q=q.sort_values(
                        ['theme_score','listing_market','etf_name'],
                        ascending=[False,True,True]
                    ).reset_index(drop=True)

            if q.empty:
                if s_region=='국내자산' and not db_available():
                    st.info('국내상장 ETF 로컬 DB가 비어 있습니다. 최초 1회 KRX DB 업데이트가 필요합니다.')
                elif s_region=='국내자산' and _theme_error:
                    st.warning(f'국내 ETF 테마 매핑을 사용할 수 없습니다: {_theme_error}')
                else:
                    st.info(
                        '현재 분류 기준으로 해당 조건에 맞는 ETF를 찾지 못했습니다. '
                        '미국상장 ETF 카탈로그는 대표 상품 중심이며 계속 확대할 수 있습니다.'
                    )
            else:
                show=q.rename(columns={
                    'etf_name':'ETF명',
                    'etf_code':'ETF코드/티커',
                    'listing_market':'상장시장',
                    'issuer':'운용사',
                    'aum':'순자산',
                    'turnover':'거래대금',
                    'fee':'총보수',
                    'index_name':'추종지수',
                    'as_of':'구성 기준일',
                    'theme_score':'매핑점수',
                    'match_evidence':'매핑 근거'
                })

                if s_region=='해외자산':
                    if s_market_scope=='미국상장':
                        _scope_msg='미국 직접상장 ETF 결과입니다.'
                    elif s_market_scope=='국내상장':
                        _scope_msg='국내(KRX) 상장 해외자산 ETF 결과입니다.'
                    else:
                        _scope_msg='국내(KRX) 상장 + 미국 직접상장 ETF 통합 결과입니다.'
                else:
                    _scope_msg='ETF명·추종지수·구성종목 기반 자동 테마 매핑 결과입니다.'
                st.success(f'{len(show):,}개 ETF를 찾았습니다. {_scope_msg}')

                st.caption('👇 ETF 행을 클릭하면 아래에 가격차트와 구성종목이 표시됩니다.')

                theme_event=st.dataframe(
                    show,
                    use_container_width=True,
                    hide_index=True,
                    on_select='rerun',
                    selection_mode='single-row',
                    key='theme_search_results_table',
                    column_config={
                        '매핑점수':st.column_config.NumberColumn(format='%.2f')
                    }
                )

                try:
                    selected_rows=list(theme_event.selection.rows)
                except Exception:
                    selected_rows=[]

                if selected_rows:
                    _idx=int(selected_rows[0])
                    if 0<=_idx<len(show):
                        _row=show.iloc[_idx]
                        _set_selected_etf(
                            _row.get('ETF코드/티커',''),
                            _row.get('ETF명',''),
                            'theme',_row.get('상장시장','')
                        )

                st.caption(
                    'KRX ETF는 ETF명·추종지수·구성종목을 이용한 규칙 기반 매핑, '
                    '미국상장 ETF는 대표 상품의 검증된 테마 분류를 사용합니다. 투자성과 점수가 아닙니다.'
                )

# Render outside the two-column filter/results layout.
if (st.session_state.get('selected_etf_code')
        and st.session_state.get('selected_etf_source')=='theme'
        and st.session_state.get('tree_search_requested')
        and isinstance(locals().get('q'),pd.DataFrame)
        and not q.empty
        and st.session_state['selected_etf_code'] in q['etf_code'].astype(str).tolist()):
    with st.container(key='full_width_theme_detail'):
        render_etf_detail(st.session_state['selected_etf_code'],key_prefix='theme_detail')

st.divider()


# =========================================================
# REVERSE STOCK SEARCH - LOCAL DB ONLY
# =========================================================

@st.cache_data(ttl=3600, show_spinner=False)
def _fetch_reverse_liquidity(today_kst):
    """Retrieve the most recent completed KRX ETF session before today (KST)."""
    try:
        krx_stock,_mode=_import_pykrx()
    except Exception as exc:
        return {'as_of': '', 'rows': pd.DataFrame(),
                'error': f'KRX 연결 설정 확인 필요 ({type(exc).__name__})'}

    last_calendar_day=datetime.strptime(today_kst,'%Y-%m-%d').date()-timedelta(days=1)
    last_error=''
    for days_back in range(12):
        session=last_calendar_day-timedelta(days=days_back)
        if session.weekday()>=5:
            continue
        try:
            values=krx_stock.get_etf_ohlcv_by_ticker(session.strftime('%Y%m%d'))
        except Exception as exc:
            last_error=f'KRX 응답 오류 ({type(exc).__name__})'
            continue
        if values is None or values.empty:
            continue
        if not {'거래대금','종가','거래량'}.issubset(values.columns):
            last_error='KRX 응답 필드가 예상과 다릅니다.'
            continue

        daily=values.reset_index()
        ticker_col='티커' if '티커' in daily.columns else daily.columns[0]
        daily['ETF코드']=daily[ticker_col].astype(str).str.strip().str.upper().str.zfill(6)
        daily=daily[daily['ETF코드'].str.fullmatch(r'[0-9A-Z]{6}',na=False)].copy()
        for col in ('거래대금','종가','거래량'):
            daily[col]=pd.to_numeric(daily[col],errors='coerce')
        daily=daily[(daily['종가']>0)&(daily['거래대금']>=0)&(daily['거래량']>=0)]
        daily=daily.drop_duplicates('ETF코드',keep='first')
        if (daily['거래대금']>0).sum()<30:
            last_error='KRX 전종목 응답의 유효 ETF가 30개 미만입니다.'
            continue

        top=daily[['ETF코드','종가','거래량','거래대금']]
        return {'as_of':session.strftime('%Y-%m-%d'),
                'rows':top.reset_index(drop=True),'error':''}

    return {'as_of':'','rows':pd.DataFrame(),
            'error':last_error or '최근 거래일의 KRX ETF 시세를 조회하지 못했습니다.'}



st.markdown('<div class="hv-section-title"><h3>🔍 종목으로 ETF 찾기</h3></div>', unsafe_allow_html=True)
st.caption('편입종목은 국내상장 ETF 로컬 DB에서 검색하고, 거래량·거래대금은 최근 완료된 KRX 거래일 시세로 비교합니다.')
with st.form('reverse_search_full_width'):
    rc1,rc2,rc3=st.columns([2,1,1.15])
    with rc1:
        names=st.text_input('종목명 / 종목코드',placeholder='예: SK하이닉스 또는 000660 · 복수검색: 삼성전자, SK하이닉스')
    with rc2:
        min_weight=st.number_input('최소 합산 편입비중 (%)',min_value=0.0,max_value=100.0,value=0.0,step=0.5)
    with rc3:
        match_mode=st.selectbox('복수 종목 조건',['모두 포함','하나 이상 포함'])
    reverse_clicked=st.form_submit_button('ETF 역검색',type='primary',use_container_width=True)
if reverse_clicked:
    st.session_state['_reverse_search_revision']=st.session_state.get('_reverse_search_revision',0)+1
    if st.session_state.get('selected_etf_source')=='reverse':
        for k in ('selected_etf_code','selected_etf_name','selected_etf_source','selected_etf_market'):
            st.session_state.pop(k,None)
    if not db_available():
        st.warning('로컬 ETF DB가 없습니다. 최초 1회 DB 업데이트가 필요합니다.')
        st.session_state.pop('reverse_search_result',None)
    else:
        with st.spinner('로컬 DB 검색 중...'):
            st.session_state['reverse_search_result']=reverse_search_etf_db(
                names,min_weight=min_weight,require_all=(match_mode=='모두 포함'))
result=st.session_state.get('reverse_search_result')

if isinstance(result,pd.DataFrame):
    if result.empty:
        st.info('조건에 맞는 ETF를 찾지 못했습니다. 종목명/코드 또는 최소 편입비중을 확인해 주세요.')
    else:
        show=result.rename(columns={'etf_name':'ETF명','etf_code':'ETF코드',
            'match_weight':'합산 편입비중(%)','matched_stocks':'일치 종목','as_of':'구성 기준일'})
        today_kst=datetime.now(timezone(timedelta(hours=9))).strftime('%Y-%m-%d')
        sa,sb=st.columns([3,1])
        with sa:
            sort_options=['편입비중 높은 순','거래량 많은 순','거래대금 높은 순']
            sort_choice=st.radio('정렬 기준',sort_options,horizontal=True,key='reverse_liquidity_sort')
        with sb:
            if st.button('거래량 새로고침',key='reverse_liquidity_refresh',use_container_width=True):
                _fetch_reverse_liquidity.clear()
                st.session_state['_reverse_search_revision']=st.session_state.get('_reverse_search_revision',0)+1
        with st.spinner('최근 완료 거래일 ETF 거래량 조회 중...'):
            liquidity=_fetch_reverse_liquidity(today_kst)
        daily=liquidity['rows']
        if not daily.empty:
            daily=daily.rename(columns={'거래량':'거래량(주)','거래대금':'거래대금(원)'})
            daily['거래대금(억원)']=daily['거래대금(원)']/100000000
            show['ETF코드']=show['ETF코드'].astype(str).str.upper().str.zfill(6)
            show=show.merge(daily[['ETF코드','거래량(주)','거래대금(억원)']],on='ETF코드',how='left',validate='many_to_one')
        else:
            show['거래량(주)']=float('nan')
            show['거래대금(억원)']=float('nan')
        sort_cols={'편입비중 높은 순':['합산 편입비중(%)','거래대금(억원)'],
                   '거래량 많은 순':['거래량(주)','거래대금(억원)','합산 편입비중(%)'],
                   '거래대금 높은 순':['거래대금(억원)','거래량(주)','합산 편입비중(%)']}[sort_choice]
        show=show.sort_values(sort_cols,ascending=False,na_position='last',kind='stable').reset_index(drop=True)
        columns=['ETF명','ETF코드','합산 편입비중(%)','거래량(주)','거래대금(억원)','일치 종목','구성 기준일']
        show=show[[col for col in columns if col in show.columns]]
        st.success(f'{len(show):,}개 ETF를 찾았습니다. 로컬 DB 검색 결과입니다.')
        if liquidity['as_of']:
            received=int(show['거래량(주)'].notna().sum())
            st.caption(f"거래량·거래대금 기준: {liquidity['as_of']} KRX 정규장 완료 데이터 · 수신 {received:,}/{len(show):,}개 · 미수신은 공란(0과 다름)")
        else:
            st.warning('거래량·거래대금 조회 실패: '+str(liquidity['error'])+' · 편입종목 검색 결과는 유지합니다.')
        st.caption('거래대금은 ETF 가격 차이를 반영하는 거래활동 지표입니다. ETF 행을 클릭하면 아래 상세정보가 표시됩니다.')
        table_key='reverse_search_results_full_'+str(st.session_state.get('_reverse_search_revision',0))+'_'+str(sort_options.index(sort_choice))
        from mobile_summary import cards as mobile_cards
        mobile_cards(show, "ETF 역검색 비교", "ETF명",
                     [("ETF코드","ETF코드"),("합산 편입비중(%)","편입비중 (%)"),
                      ("거래량(주)","거래량 (주)"),("거래대금(억원)","거래대금 (억)")])

        reverse_event=st.dataframe(show,use_container_width=True,hide_index=True,height=420,
            on_select='rerun',selection_mode='single-row',key=table_key,
            column_config={
                'ETF명':st.column_config.TextColumn('ETF명',width='medium'),
                'ETF코드':st.column_config.TextColumn('ETF코드',width='small'),
                '합산 편입비중(%)':st.column_config.NumberColumn('편입비중(%)',format='%.2f%%',width='small'),
                '거래량(주)':st.column_config.NumberColumn('거래량(주)',format='%d',width='medium'),
                '거래대금(억원)':st.column_config.NumberColumn('거래대금(억원)',format='%.2f',width='medium')
            })
        try:
            reverse_rows=list(reverse_event.selection.rows)
        except Exception:
            reverse_rows=[]
        if reverse_rows:
            idx=int(reverse_rows[0])
            if 0<=idx<len(show):
                row=show.iloc[idx]
                _set_selected_etf(row['ETF코드'],row['ETF명'],'reverse','KRX')

if (st.session_state.get('selected_etf_code')
        and st.session_state.get('selected_etf_source')=='reverse'
        and isinstance(result,pd.DataFrame) and not result.empty
        and st.session_state['selected_etf_code'] in result['etf_code'].astype(str).tolist()):
    with st.container(key='full_width_reverse_detail'):
        render_etf_detail(st.session_state['selected_etf_code'],key_prefix='reverse_detail')

st.divider()


# =========================================================
# PREVIOUS KRX TRADING SESSION - ETF TURNOVER TOP 30
# Read-only live market lookup; does not update the saved ETF database.
# =========================================================

@st.cache_data(ttl=3600, show_spinner=False)
def _fetch_previous_session_etf_turnover(today_kst):
    """Retrieve the most recent completed KRX ETF session before today (KST)."""
    try:
        from pykrx import stock as krx_stock
    except Exception as exc:
        return {'as_of': '', 'rows': pd.DataFrame(),
                'error': f'pykrx 로딩 실패 ({type(exc).__name__})'}

    last_calendar_day=datetime.strptime(today_kst,'%Y-%m-%d').date()-timedelta(days=1)
    last_error=''
    for days_back in range(12):
        session=last_calendar_day-timedelta(days=days_back)
        if session.weekday()>=5:
            continue
        try:
            values=krx_stock.get_etf_ohlcv_by_ticker(session.strftime('%Y%m%d'))
        except Exception as exc:
            last_error=f'KRX 응답 오류 ({type(exc).__name__})'
            continue
        if values is None or values.empty:
            continue
        if not {'거래대금','종가','거래량'}.issubset(values.columns):
            last_error='KRX 응답 필드가 예상과 다릅니다.'
            continue

        daily=values.reset_index()
        ticker_col='티커' if '티커' in daily.columns else daily.columns[0]
        daily['ETF코드']=daily[ticker_col].astype(str).str.strip().str.upper().str.zfill(6)
        daily=daily[daily['ETF코드'].str.fullmatch(r'[0-9A-Z]{6}',na=False)].copy()
        for col in ('거래대금','종가','거래량'):
            daily[col]=pd.to_numeric(daily[col],errors='coerce').fillna(0)
        daily=daily[(daily['거래대금']>0)&(daily['종가']>0)]
        daily=daily.drop_duplicates('ETF코드',keep='first')
        if len(daily)<30:
            last_error='KRX 전종목 응답의 유효 ETF가 30개 미만입니다.'
            continue

        top=daily.nlargest(30,'거래대금')[['ETF코드','종가','거래량','거래대금']]
        return {'as_of':session.strftime('%Y-%m-%d'),
                'rows':top.reset_index(drop=True),'error':''}

    return {'as_of':'','rows':pd.DataFrame(),
            'error':last_error or '최근 거래일의 KRX ETF 시세를 조회하지 못했습니다.'}



@st.cache_data(ttl=3600,show_spinner=False)
def _fetch_us_etf_turnover_top30(cutoff_exclusive):
    """Yahoo ETF screener candidates; dollar turnover is estimated close * shares traded."""
    try:
        import yfinance as yf
        from zoneinfo import ZoneInfo
        from yfinance import ETFQuery
        response=yf.screen(
            ETFQuery('eq',['region','us']),
            size=250,offset=0,sortField='eodvolume',sortAsc=False
        )
        quotes=response.get('quotes',[]) if isinstance(response,dict) else []
        if not quotes:
            raise ValueError('Yahoo Finance ETF 스크리너 응답이 비어 있습니다.')
    except Exception as exc:
        return {'as_of':'','rows':pd.DataFrame(),'candidate_count':0,'method':'',
                'error':f'Yahoo Finance ETF 스크리너 연결 실패: {type(exc).__name__} · {str(exc)[:160]}'}

    from datetime import datetime as _dt
    candidates={}
    completed=[]
    for q in quotes:
        symbol=str(q.get('symbol') or '').strip().upper()
        if not re.fullmatch(r'[A-Z][A-Z0-9.\-]{0,11}',symbol):
            continue
        if str(q.get('quoteType','ETF')).upper()!='ETF':
            continue
        if str(q.get('currency','USD')).upper()!='USD':
            continue
        name=str(q.get('shortName') or q.get('longName') or symbol)
        close=pd.to_numeric(q.get('regularMarketPrice',q.get('regularMarketPreviousClose')),errors='coerce')
        volume=pd.to_numeric(q.get('regularMarketVolume'),errors='coerce')
        record={'ETF명':name,'티커':symbol,'종가(달러)':close,
                '거래량(주)':volume,'등락률(%)':pd.to_numeric(q.get('regularMarketChangePercent'),errors='coerce')}
        if pd.notna(close) and pd.notna(volume) and close>0 and volume>0:
            candidates[symbol]=record
        try:
            stamp=float(q.get('regularMarketTime'))
            day=_dt.fromtimestamp(stamp,tz=ZoneInfo('America/New_York')).date().isoformat()
        except (ValueError,TypeError,OverflowError,OSError):
            continue
        if day<cutoff_exclusive and symbol in candidates:
            completed.append({**record,'session':day})

    # When Yahoo quotes still reflect an ongoing US session, use completed daily bars.
    # Only the most actively traded screener candidates are downloaded to limit requests.
    if len(completed)<30:
        try:
            symbols=sorted(candidates,key=lambda s:float(
                candidates[s]['종가(달러)']*candidates[s]['거래량(주)']
            ),reverse=True)[:110]
            history=[]
            for start in range(0,len(symbols),35):
                batch=symbols[start:start+35]
                prices=yf.download(
                    batch,period='12d',interval='1d',auto_adjust=False,
                    group_by='ticker',threads=6,progress=False,timeout=12
                )
                if prices is None or prices.empty:
                    continue
                for symbol in batch:
                    try:
                        if isinstance(prices.columns,pd.MultiIndex):
                            frame=prices[symbol]
                        elif len(batch)==1:
                            frame=prices
                        else:
                            continue
                        frame=frame[['Close','Volume']].copy()
                        frame['session']=[pd.Timestamp(v).date().isoformat() for v in frame.index]
                        frame=frame[frame['session']<cutoff_exclusive]
                        frame['Close']=pd.to_numeric(frame['Close'],errors='coerce')
                        frame['Volume']=pd.to_numeric(frame['Volume'],errors='coerce')
                        frame=frame.dropna(subset=['Close','Volume'])
                        frame=frame[(frame['Close']>0)&(frame['Volume']>0)]
                        if frame.empty:
                            continue
                        last=frame.iloc[-1]
                        prior=frame.iloc[-2]['Close'] if len(frame)>1 else None
                        pct=(float(last['Close'])/float(prior)-1)*100 if prior is not None and prior>0 else None
                        history.append({
                            'ETF명':candidates[symbol]['ETF명'],'티커':symbol,
                            '종가(달러)':float(last['Close']),
                            '거래량(주)':float(last['Volume']),
                            '등락률(%)':pct,'session':str(last['session'])
                        })
                    except (KeyError,ValueError,TypeError,IndexError):
                        continue
            completed=history
            method='Yahoo 일별 종가 × 거래량 · 스크리너 후보 최대 110개'
        except Exception as exc:
            return {'as_of':'','rows':pd.DataFrame(),'candidate_count':len(quotes),
                    'method':'','error':f'미국 ETF 전일 시세 조회 실패: {type(exc).__name__}'}
    else:
        method='Yahoo 종가 × 거래량 · 스크리너 거래량 상위 후보'

    if not completed:
        return {'as_of':'','rows':pd.DataFrame(),'candidate_count':len(quotes),
                'method':method,'error':'최근 완료된 미국 거래일의 가격·거래량 자료가 없습니다.'}

    frame=pd.DataFrame(completed)
    asof=frame['session'].max()
    frame=frame[frame['session']==asof].copy()
    frame=frame.sort_values('종가(달러)',ascending=False).drop_duplicates('티커')
    if len(frame)<30:
        return {'as_of':asof,'rows':pd.DataFrame(),'candidate_count':len(quotes),
                'method':method,'error':f'{asof} 기준 유효 ETF {len(frame)}개만 확보되어 순위를 표시하지 않습니다.'}

    frame['거래대금(백만달러)']=frame['종가(달러)']*frame['거래량(주)']/1_000_000
    frame=frame.nlargest(30,'거래대금(백만달러)').reset_index(drop=True)
    frame.insert(0,'순위',range(1,len(frame)+1))
    frame['거래량(주)']=frame['거래량(주)'].astype('int64')
    return {'as_of':asof,'rows':frame[
        ['순위','ETF명','티커','종가(달러)','등락률(%)','거래대금(백만달러)','거래량(주)']
    ],'candidate_count':len(quotes),'method':method,'error':''}


st.markdown('<div class="hv-section-title"><h3>📊 전 거래일 ETF 거래대금 TOP 30</h3></div>', unsafe_allow_html=True)
_domestic_tab,_us_tab=st.tabs(['🇰🇷 국내 ETF TOP 30','🇺🇸 미국 ETF TOP 30'])
with _domestic_tab:
    st.caption('국내 상장 ETF · KRX 거래대금 기준 · 휴장일에는 직전 거래일을 적용합니다. (ETN 제외)')
    _turnover_button_col,_turnover_note_col=st.columns([1,4])
    with _turnover_button_col:
        if st.button('🔄 순위 새로고침',key='etf_turnover_top30_refresh',use_container_width=True):
            _fetch_previous_session_etf_turnover.clear()
            st.rerun()

    try:
        from zoneinfo import ZoneInfo
        _today_kst=datetime.now(ZoneInfo('Asia/Seoul')).date().isoformat()
        with st.spinner('KRX 전 거래일 ETF 거래대금을 조회하는 중...'):
            _top_etf_result=_fetch_previous_session_etf_turnover(_today_kst)
    except Exception as _exc:
        _top_etf_result={'as_of':'','rows':pd.DataFrame(),
                         'error':f'거래대금 조회 오류 ({type(_exc).__name__})'}

    if _top_etf_result['rows'].empty:
        st.warning(
            'KRX 전 거래일 순위를 확인할 수 없습니다. '
            '저장된 DB의 과거 거래대금을 최신 순위로 대체하지 않습니다. '
            f"상세: {_top_etf_result['error']}"
        )
    else:
        _turnover_rank=_top_etf_result['rows'].copy()
        _etf_names={}
        if not master.empty and {'etf_code','etf_name'}.issubset(master.columns):
            _etf_names=dict(zip(
                master['etf_code'].astype(str).str.strip().str.upper().str.zfill(6),
                master['etf_name'].fillna('').astype(str)
            ))
        _turnover_rank['ETF명']=_turnover_rank['ETF코드'].map(_etf_names).fillna('')
        _unknown_names=_turnover_rank.index[
            _turnover_rank['ETF명'].astype(str).str.strip().eq('')
        ]
        if len(_unknown_names):
            try:
                from pykrx import stock as _krx_names_stock
                for _idx in _unknown_names:
                    _ticker=_turnover_rank.at[_idx,'ETF코드']
                    try:
                        _turnover_rank.at[_idx,'ETF명']=_krx_names_stock.get_etf_ticker_name(_ticker) or _ticker
                    except Exception:
                        _turnover_rank.at[_idx,'ETF명']=_ticker
            except Exception:
                for _idx in _unknown_names:
                    _turnover_rank.at[_idx,'ETF명']=_turnover_rank.at[_idx,'ETF코드']

        _turnover_rank.insert(0,'순위',range(1,len(_turnover_rank)+1))
        _turnover_rank['종가(원)']=_turnover_rank['종가'].astype('int64')
        _turnover_rank['거래대금(억원)']=(_turnover_rank['거래대금']/100_000_000).round(1)
        _turnover_rank['거래량(주)']=_turnover_rank['거래량'].astype('int64')
        _turnover_rank=_turnover_rank[
            ['순위','ETF명','ETF코드','종가(원)','거래대금(억원)','거래량(주)']
        ]
        st.caption(
            f"📅 기준일: {_top_etf_result['as_of']} (장 마감) · "
            '출처: KRX / pykrx · 거래대금은 억원 단위, 30개 종목 모두 표 내부 스크롤로 확인'
        )
        st.caption('💡 ETF 행을 클릭하면 가격 차트와 구성종목을 바로 확인할 수 있습니다.')
        mg264.ranking("국내 ETF · 거래대금 상위",zip(_turnover_rank["ETF명"],_turnover_rank["거래대금(억원)"]),"억")
        _kr_top30_event=st.dataframe(
            _turnover_rank,hide_index=True,use_container_width=True,height=580,
            column_config={
                '순위':st.column_config.NumberColumn('순위',format='%d',width='small'),
                'ETF명':st.column_config.TextColumn('ETF명',width='large'),
                'ETF코드':st.column_config.TextColumn('ETF코드',width='small'),
                '종가(원)':st.column_config.NumberColumn('종가(원)',format='%d'),
                '거래대금(억원)':st.column_config.NumberColumn('거래대금(억원)',format='%.1f'),
                '거래량(주)':st.column_config.NumberColumn('거래량(주)',format='%d')
            },
            on_select='rerun',selection_mode='single-row',
            key='daily_etf_turnover_top30_table'
        )
        try:
            _kr_top30_selected=list(_kr_top30_event.selection.rows)
        except (AttributeError,TypeError):
            _kr_top30_selected=[]
        if _kr_top30_selected:
            _kr_top30_idx=int(_kr_top30_selected[0])
            if 0<=_kr_top30_idx<len(_turnover_rank):
                _kr_top30_row=_turnover_rank.iloc[_kr_top30_idx]
                _set_selected_etf(
                    _kr_top30_row['ETF코드'],_kr_top30_row['ETF명'],'turnover_top30_kr','KRX'
                )
                render_etf_detail(
                    st.session_state['selected_etf_code'],
                    key_prefix='turnover_top30_kr_detail'
                )

with _us_tab:
    st.caption('미국 상장 ETF · Yahoo Finance 스크리너 후보 내 거래대금 추정 순위')
    st.caption('미국 시장 전체 공식 순위가 아닙니다. Yahoo의 거래량 상위 ETF 최대 250개 후보 중 조회 가능한 종목을 비교합니다.')
    if st.button('🔄 미국 ETF 순위 새로고침',key='us_etf_turnover_refresh'):
        _fetch_us_etf_turnover_top30.clear()
        st.rerun()
    try:
        from zoneinfo import ZoneInfo
        _us_now=datetime.now(ZoneInfo('America/New_York'))
        # 17:00 ET 이후에만 당일 미국 정규장을 완료된 것으로 취급
        _us_cutoff=(_us_now.date()+timedelta(days=1) if _us_now.hour>=17 else _us_now.date()).isoformat()
        with st.spinner('Yahoo Finance 미국 ETF 거래대금 순위를 조회하는 중...'):
            _us_rank_result=_fetch_us_etf_turnover_top30(_us_cutoff)
    except Exception as _exc:
        _us_rank_result={'as_of':'','rows':pd.DataFrame(),
                         'error':f'미국 ETF 시세 조회 오류 ({type(_exc).__name__})'}
    if _us_rank_result['rows'].empty:
        st.warning('미국 ETF 거래대금 순위를 확인할 수 없습니다. '+_us_rank_result.get('error',''))
    else:
        st.caption(
            f"📅 기준일: {_us_rank_result['as_of']} (미국 현지 정규장) · "
            f"출처: Yahoo Finance · 조회 후보 {_us_rank_result['candidate_count']:,}개 · "
            '거래대금 = 종가 × 거래량 (추정치, 백만 USD)'
        )
        st.caption('💡 ETF 행을 클릭하면 가격 차트와 구성종목을 바로 확인할 수 있습니다.')
        mg264.ranking("미국 ETF · 추정 거래대금 상위",zip(_us_rank_result["rows"]["티커"],_us_rank_result["rows"]["거래대금(백만달러)"]),"백만 USD")
        _us_top30_event=st.dataframe(
            _us_rank_result['rows'],hide_index=True,use_container_width=True,height=580,
            column_config={
                '순위':st.column_config.NumberColumn('순위',format='%d',width='small'),
                'ETF명':st.column_config.TextColumn('ETF명',width='large'),
                '티커':st.column_config.TextColumn('티커',width='small'),
                '종가(달러)':st.column_config.NumberColumn('종가(달러)',format='%.2f'),
                '등락률(%)':st.column_config.NumberColumn('등락률(%)',format='%.2f'),
                '거래대금(백만달러)':st.column_config.NumberColumn('거래대금(백만달러)',format='%.1f'),
                '거래량(주)':st.column_config.NumberColumn('거래량(주)',format='%d')
            },
            on_select='rerun',selection_mode='single-row',
            key='us_etf_turnover_top30_table'
        )
        try:
            _us_top30_selected=list(_us_top30_event.selection.rows)
        except (AttributeError,TypeError):
            _us_top30_selected=[]
        if _us_top30_selected:
            _us_top30_idx=int(_us_top30_selected[0])
            if 0<=_us_top30_idx<len(_us_rank_result['rows']):
                _us_top30_row=_us_rank_result['rows'].iloc[_us_top30_idx]
                _set_selected_etf(
                    _us_top30_row['티커'],_us_top30_row['ETF명'],'turnover_top30_us','미국'
                )
                render_etf_detail(
                    st.session_state['selected_etf_code'],
                    key_prefix='turnover_top30_us_detail'
                )


st.divider()


# =========================================================
# LOCAL DB VIEW
# =========================================================

with st.container(key='local_db_collapsible'):
    with st.expander('🗄️ 로컬 ETF DB · 상세 데이터 보기', expanded=False):
        t1,t2,t3=st.tabs(['ETF Master','ETF Holdings 미리보기','자동 테마 매핑'])

        with t1:
            if master.empty:
                st.info('저장된 ETF Master 데이터가 없습니다.')
            else:
                st.dataframe(master,use_container_width=True,hide_index=True)

        with t2:
            if not db_available():
                st.info('저장된 ETF Holdings 데이터가 없습니다.')
            else:
                preview=load_holdings_preview_db(db_token(),500)
                st.caption(f"전체 {_stats['holdings']:,}건 중 최대 500건만 미리 표시합니다. 검색은 전체 DB를 대상으로 합니다.")
                st.dataframe(preview,use_container_width=True,hide_index=True)

        with t3:
            if not db_available():
                st.info('로컬 DB가 없습니다.')
            elif _theme_error:
                st.warning(f'자동 테마 매핑 오류: {_theme_error}')
            else:
                try:
                    with _db_connect() as conn:
                        theme_preview=pd.read_sql_query(
                            'SELECT etf_code,region,asset_class,sector,subsector,score,evidence '
                            'FROM etf_theme_map ORDER BY score DESC LIMIT 500',
                            conn
                        )
                    st.caption(
                        f"전체 자동 매핑 {_theme_stats.get('rows',0):,}건 중 최대 500건을 표시합니다."
                    )
                    st.dataframe(theme_preview,use_container_width=True,hide_index=True)
                except Exception as _e:
                    st.warning(f'테마 매핑 미리보기를 불러오지 못했습니다: {_e}')


st.markdown('<div class="hv-footer-signature">Market Insight · ETF Finder · <strong>Designed &amp; Built by K.H. Ahn</strong></div>', unsafe_allow_html=True)
