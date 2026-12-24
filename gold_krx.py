"""Optional read-only Kiwoom REST feed for KRX gold 99.99 (1 kg)."""
import os
from datetime import datetime
import requests
import streamlit as st
from gold_data import KST

CODE = "M04020000"
HOST = "https://api.kiwoom.com"


def credentials():
    keys = ("KIWOOM_APP_KEY", "KIWOOM_SECRET_KEY")
    try:
        return tuple(os.environ.get(k) or st.secrets.get(k, "") for k in keys)
    except FileNotFoundError:
        return tuple(os.environ.get(k, "") for k in keys)


def latest(payload, now):
    if payload.get("stk_cd", CODE) != CODE:
        return None
    ticks = []
    for row in payload.get("gds_tic_chart_qry", []):
        try:
            stamp = str(row["cntr_tm"])
            if len(stamp) == 6:
                stamp = str(row["dt"]) + stamp
            if len(stamp) != 14 or not stamp.isdigit():
                continue
            when = datetime.strptime(stamp, "%Y%m%d%H%M%S").replace(tzinfo=KST)
            price = abs(int(str(row["cur_prc"]).replace(",", "")))
            if 10000 < price < 2000000 and price % 10 == 0 and when <= now:
                ticks.append((float(price), when))
        except (KeyError, ValueError, TypeError):
            continue
    return max(ticks, key=lambda x: x[1], default=None)


def post(path, body, headers):
    response = requests.post(HOST+path, json=body, headers=headers,
                             timeout=(2, 4), allow_redirects=False)
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict) or str(data.get("return_code")) != "0":
        raise ValueError("Kiwoom response unavailable")
    return data


@st.cache_resource(ttl=3600, show_spinner=False, max_entries=4)
def token(app, secret, hour):
    result = post("/oauth2/token", dict(grant_type="client_credentials",
                  appkey=app, secretkey=secret), {"api-id":"au10001"})
    return result["token"]


@st.cache_data(ttl=12, show_spinner=False, max_entries=4)
def quote(app, secret):
    try:
        access = token(app, secret, datetime.now(KST).strftime("%Y%m%d%H"))
    except (requests.RequestException, ValueError, KeyError, TypeError):
        return None, "키움 인증 실패 · 실전용 키와 서버 허용 IP를 확인하세요."
    try:
        result = post("/api/dostk/chart",
                      dict(stk_cd=CODE, tic_scope="1", upd_stkpc_tp="0"),
                      {"api-id":"ka50079", "authorization":"Bearer "+access})
        tick = latest(result, datetime.now(KST))
        if tick:
            return tick, ""
    except (requests.RequestException, ValueError, KeyError, TypeError):
        pass
    return None, "키움 금 현물 체결가 조회 실패"


def fresh(stamp, now, seconds):
    return stamp.date() == now.date() and 0 <= (now-stamp).total_seconds() <= seconds


def in_session(now):
    return now.weekday() < 5 and 900 <= now.hour*100+now.minute <= 1530
