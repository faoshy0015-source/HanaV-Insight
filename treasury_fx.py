"""Read-only indicative FX strip. Does not update calculator widget state."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from math import isfinite
from zoneinfo import ZoneInfo

import requests
import streamlit as st

KST = ZoneInfo("Asia/Seoul")
PAIRS = {"USD": ("KRW=X", "달러"), "BRL": ("BRLKRW=X", "헤알")}


def parse_quote(meta, currency, now):
    if meta["symbol"] != PAIRS[currency][0] or meta.get("currency", "KRW") != "KRW":
        raise ValueError("wrong currency pair")
    value = float(meta["regularMarketPrice"])
    stamp = datetime.fromtimestamp(int(meta["regularMarketTime"]), KST)
    age = (now-stamp).total_seconds()
    if not isfinite(value) or value <= 0 or age < -60 or age > 5*86400:
        raise ValueError("invalid rate or timestamp")
    return value, stamp, "Yahoo Finance"


def bank_quote(data, currency, now):
    if (data["reutersCode"] != f"FX_{currency}KRW" or data["unit"] != "KRW"
            or data["stockExchangeType"]["code"] != "HANA"):
        raise ValueError("unexpected bank quote")
    stamp = datetime.fromisoformat(data["localTradedAt"])
    if stamp.tzinfo is None:
        raise ValueError("missing timezone")
    value = float(str(data["closePrice"]).replace(",", ""))
    if not isfinite(value) or value <= 0 or not -60 <= (now-stamp).total_seconds() <= 5*86400:
        raise ValueError("invalid quote")
    return value, stamp.astimezone(KST), "하나은행 고시 · 네이버"


def latest(currency):
    symbol = PAIRS[currency][0]
    best = None
    try:
        r = requests.get("https://m.stock.naver.com/front-api/marketIndex/productDetail",
                         params={"category":"exchange", "reutersCode":f"FX_{currency}KRW"},
                         headers={"User-Agent":"Mozilla/5.0"}, timeout=(3,9))
        r.raise_for_status()
        now = datetime.now(KST)
        best = bank_quote(r.json()["result"], currency, now)
        if (now-best[1]).total_seconds() <= 300:
            return best
    except (requests.RequestException, ValueError, KeyError, TypeError, OverflowError, OSError):
        pass
    for host in ("query1", "query2"):
        try:
            r = requests.get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{symbol}",
                             params={"interval": "5m", "range": "5d"},
                             headers={"User-Agent": "Mozilla/5.0"}, timeout=(2, 5))
            r.raise_for_status()
            quote = parse_quote(r.json()["chart"]["result"][0]["meta"], currency, datetime.now(KST))
            return quote if not best or quote[1] > best[1] else best
        except (requests.RequestException, ValueError, KeyError, IndexError, TypeError, OverflowError, OSError):
            continue
    return best


@st.cache_resource
def workers():
    return ThreadPoolExecutor(max_workers=2)


@st.cache_resource(ttl=30, show_spinner=False, max_entries=2)
def request_quote(currency):
    return workers().submit(latest, currency)


@st.fragment(run_every=5)
def fx_strip(currency):
    unit = PAIRS[currency][1]
    task = request_quote(currency)
    key = "_bond_rate_"+currency
    if task.done():
        st.session_state[key] = None if task.exception() else task.result()
    result = st.session_state.get(key)
    if not task.done() and not result:
        st.caption(f"{currency}/KRW · 원·{unit} 환율 조회 중…")
        return
    if result:
        value, stamp, source = result
        delayed = (datetime.now(KST)-stamp).total_seconds() > 300
        status = "지연·마감 가능" if delayed else "참고 환율"
        amount = f"1{unit} = {value:,.2f}원"
        detail = f"{source} · {stamp:%m/%d %H:%M} KST · 30초마다 조회"
    else:
        delayed = True
        status = "조회 불가"
        amount = f"원·{unit} 환율"
        detail = "30초 뒤 다시 조회합니다. 매수 환율은 직접 입력하세요."
    accent = "#914500" if delayed else "#00665a"
    bg = "#fff4e7" if delayed else "#e4f6f1"
    st.markdown(f"""<div style="display:flex;align-items:center;flex-wrap:wrap;gap:4px 12px;
        border-left:4px solid {accent};background:{bg};padding:9px 14px;border-radius:9px;
        color:{accent};font-size:14px;line-height:1.45">
        <span style="font-weight:700">{currency}/KRW · {status}</span>
        <strong style="font-size:18px;color:#10364a;font-variant-numeric:tabular-nums">{amount}</strong>
        <span style="margin-left:auto;color:#425d68;font-size:13px">{detail}</span>
        </div>""", unsafe_allow_html=True)
