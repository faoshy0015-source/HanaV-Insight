"""Opt-in, authenticated usage summaries; no IP, queries or per-person page history."""
from datetime import datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo
from urllib.parse import urlsplit
import time

import pandas as pd
import requests
import streamlit as st

TABLE = "hanav_user_usage"
NOTICE = "서비스 운영 및 개선을 위해 동의한 이용자의 인증 이메일, 접속 세션 수, 최초·최근 이용 시각을 최대 30일간 기록합니다. 관리자만 조회하며, IP·검색 종목·검색어는 수집하지 않습니다. 동의하지 않아도 앱을 이용할 수 있습니다."


def enabled(secret):
    return secret("USER_USAGE_ENABLED").lower() == "true"


def _now():
    return datetime.now(ZoneInfo("Asia/Seoul"))


def _config(secret):
    url = secret("SUPABASE_URL").rstrip("/")
    key = secret("SUPABASE_SERVICE_ROLE_KEY")
    u = urlsplit(url)
    if (not key or u.scheme != "https" or not u.hostname
            or not u.hostname.endswith(".supabase.co") or u.username
            or u.password or u.path or u.query or u.fragment or u.port is not None):
        raise RuntimeError("Storage not configured")
    return url + "/rest/v1/" + TABLE, {
        "apikey": key, "Authorization": "Bearer " + key,
        "Content-Type": "application/json"}


def _purge(url, headers, now):
    r = requests.delete(url, headers=headers,
                        params={"day": "lt." + (now.date() - timedelta(days=29)).isoformat()},
                        timeout=4)
    r.raise_for_status()


def choose(email):
    """Explicit, optional choice; never infer consent from sign-in."""
    key = "_identified_usage_choice"
    choice = st.session_state.get(key)
    if isinstance(choice, dict) and choice.get("email") == email:
        with st.sidebar:
            st.caption("이용 통계: " + ("이메일별 집계 동의" if choice["allowed"] else "익명 집계만"))
            if st.button("이용 통계 설정 변경", key="_identified_usage_change"):
                st.session_state.pop(key, None)
                st.rerun()
        return choice["allowed"]
    st.subheader("이용 통계 안내")
    st.write(NOTICE)
    a, b = st.columns(2)
    if a.button("동의하고 계속", key="_identified_usage_yes"):
        st.session_state[key] = {"email": email, "allowed": True}
        st.rerun()
    if b.button("익명으로 계속", key="_identified_usage_no"):
        st.session_state[key] = {"email": email, "allowed": False}
        st.rerun()
    st.stop()


def record(email, secret):
    """One row per consenting verified email/browser session/KST day.
    Last seen is a real app rerun, sampled at most every five minutes."""
    choice = st.session_state.get("_identified_usage_choice", {})
    if not enabled(secret) or choice.get("email") != email or not choice.get("allowed"):
        return
    now = _now()
    day = now.date().isoformat()
    key = "_identified_usage_record"
    row = st.session_state.get(key, {})
    if row.get("day") != day or row.get("email") != email:
        row = {"day": day, "email": email, "session_id": str(uuid4()),
               "first_seen": now.isoformat(), "last_attempt": -1e12, "saved": False}
        st.session_state[key] = row
    interval = 300 if row["saved"] else 60
    if time.monotonic() - row["last_attempt"] < interval:
        return
    row["last_attempt"] = time.monotonic()
    try:
        url, headers = _config(secret)
        # No raw session tokens, IPs, stock codes or menu history are stored.
        payload = {k: row[k] for k in ("day", "email", "session_id", "first_seen")}
        payload["last_seen"] = now.isoformat()
        r = requests.post(url, headers={**headers, "Prefer": "resolution=merge-duplicates,return=minimal"},
                          params={"on_conflict": "day,session_id"}, json=payload, timeout=4)
        r.raise_for_status()
        row["saved"] = True
        _purge(url, headers, now)
    except Exception:
        # Analytics must never block market data or expose credentials.
        pass


def render(secret, verified_email, days):
    """Called only after the existing admin-password challenge."""
    st.subheader("이메일별 접속 현황")
    if not enabled(secret):
        st.info("이메일별 집계는 아직 활성화되지 않았습니다. USER_USAGE_ENABLED 및 이메일 인증 설정을 확인하세요.")
        return
    admin = secret("USAGE_ADMIN_EMAIL").strip().casefold()
    if not admin or verified_email != admin:
        st.info("이메일별 기록은 지정된 관리자 이메일로 인증한 경우에만 열람할 수 있습니다.")
        return
    st.caption("동의한 인증 사용자만 표시 · 날짜별 세션 기준 · 최근 이용 시각은 최대 5분 간격으로 갱신")
    now = _now()
    cutoff = (now.date() - timedelta(days=days-1)).isoformat()
    records = []
    try:
        url, headers = _config(secret)
        _purge(url, headers, now)
        for offset in range(0, 10000, 500):
            r = requests.get(url, headers=headers,
                             params={"select": "email,day,first_seen,last_seen",
                                     "day": "gte." + cutoff,
                                     "order": "day.desc,session_id.asc",
                                     "limit": 500, "offset": offset}, timeout=6)
            r.raise_for_status()
            batch = r.json()
            if not isinstance(batch, list):
                raise ValueError("Invalid response")
            records.extend(batch)
            if len(batch) < 500:
                break
        else:
            st.warning("조회 한도에 도달하여 일부 기록이 누락될 수 있습니다.")
    except Exception:
        st.warning("이메일 기록 저장소에 연결하지 못했습니다. Supabase 테이블·권한·Secrets를 확인하세요.")
        return
    if not records:
        st.info("선택한 기간에 동의한 인증 사용자의 접속 기록이 없습니다.")
        return
    df = pd.DataFrame(records)
    for c in ("first_seen", "last_seen"):
        df[c] = pd.to_datetime(df[c], utc=True).dt.tz_convert("Asia/Seoul")
    summary = df.groupby("email").agg(접속_세션=("day", "size"),
        최초_접속=("first_seen", "min"), 최근_접속=("last_seen", "max")).reset_index()
    today = df[df["day"] == now.date().isoformat()].groupby("email").size()
    summary["오늘 접속"] = summary["email"].map(today).fillna(0).astype(int)
    summary = summary.sort_values("최근_접속", ascending=False)
    a, b = st.columns(2)
    a.metric("오늘 확인된 이메일", int(today.size))
    b.metric(f"최근 {days}일 확인된 이메일", len(summary))
    for c in ("최초_접속", "최근_접속"):
        summary[c] = summary[c].dt.strftime("%Y-%m-%d %H:%M:%S")
    summary = summary.rename(columns={"email": "이메일", "접속_세션": "기간 내 세션",
        "최초_접속": "기간 내 최초 접속", "최근_접속": "최근 이용 시각"})
    st.dataframe(summary[["이메일", "최근 이용 시각", "오늘 접속", "기간 내 세션", "기간 내 최초 접속"]],
                 hide_index=True, use_container_width=True)
