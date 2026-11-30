"""Anonymous aggregate usage counters. No personal identifiers or activity logs."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, date
from threading import RLock
from urllib.parse import urlsplit, quote
from uuid import uuid4
import hmac
import re
import time

import pandas as pd
import requests
import streamlit as st
from zoneinfo import ZoneInfo

PREFIX = "usage-analytics-v1"
PAGES = ("시장 대시보드", "실시간 뉴스센터", "ETF Finder", "Analyze",
         "전종목 수급 레이더", "수급전환 검색", "선물 시그널 레이더")


@st.cache_resource
def _state():
    # Random server-instance ID, never a visitor ID. A new process writes its own
    # snapshots, avoiding lost updates across concurrent server instances.
    return {"instance": uuid4().hex, "lock": RLock(), "days": {},
            "dirty": set(), "last_error": False, "retry_at": 0.0}


def _today():
    return datetime.now(ZoneInfo("Asia/Seoul")).date().isoformat()


@st.cache_data(ttl=300, show_spinner=False)
def _private_bucket(url, bucket, _key):
    r = requests.get(url + "/storage/v1/bucket/" + quote(bucket, safe=""),
                     headers={"apikey": _key, "Authorization": "Bearer " + _key},
                     timeout=3)
    r.raise_for_status()
    return r.json().get("public") is False


def _config(secret):
    url = secret("SUPABASE_URL").rstrip("/")
    key = secret("SUPABASE_SERVICE_ROLE_KEY")
    bucket = secret("SUPABASE_BUCKET") or "hanav-finder-db"
    u = urlsplit(url)
    if (not key or u.scheme != "https" or not u.hostname
            or not u.hostname.endswith(".supabase.co") or u.username or u.password
            or u.path or u.query or u.fragment or u.port is not None
            or not re.fullmatch(r"[A-Za-z0-9_.-]+", bucket) or ".." in bucket):
        return None
    if not _private_bucket(url, bucket, key):
        return None
    return url + "/storage/v1/object/", quote(bucket, safe=""), {
        "apikey": key, "Authorization": "Bearer " + key}


def _name(day, instance):
    return day + "_" + instance + ".json"


def _snapshot(row):
    return {"sessions": int(row["sessions"]),
            "pages": {p: int(row["pages"][p]) for p in PAGES}}


def _flush(state, secret):
    if not state["dirty"] or time.monotonic() < state["retry_at"]:
        return
    try:
        cfg = _config(secret)
        if cfg is None:
            raise RuntimeError("private storage unavailable")
        base, bucket, headers = cfg
        for day in sorted(state["dirty"]):
            path = PREFIX + "/" + _name(day, state["instance"])
            r = requests.post(base + bucket + "/" + path,
                              headers={**headers, "x-upsert": "true",
                                       "Content-Type": "application/json"},
                              json=_snapshot(state["days"][day]), timeout=3)
            r.raise_for_status()
            state["dirty"].discard(day)
        state["last_error"] = False
    except Exception:
        # A telemetry outage must never stop the investment app.
        state["last_error"] = True
        state["retry_at"] = time.monotonic() + 60


def record_usage(page_title, secret):
    """Count a session once per KST day, and a page once per navigation."""
    if page_title not in PAGES:
        return
    day = _today()
    new_session = st.session_state.get("_usage_count_day") != day
    new_page = new_session or st.session_state.get("_usage_last_page") != page_title
    if not new_page:
        return
    state = _state()
    with state["lock"]:
        row = state["days"].setdefault(day, {"sessions": 0, "pages": Counter()})
        if new_session:
            row["sessions"] += 1
        row["pages"][page_title] += 1
        state["dirty"].add(day)
        st.session_state["_usage_count_day"] = day
        st.session_state["_usage_last_page"] = page_title
        _flush(state, secret)


def _download(cfg, name):
    base, bucket, headers = cfg
    r = requests.get(base + "authenticated/" + bucket + "/" + PREFIX + "/" + name,
                     headers=headers, timeout=4)
    r.raise_for_status()
    data = r.json()
    if not isinstance(data, dict) or not isinstance(data.get("pages"), dict):
        raise ValueError("invalid snapshot")
    vals = {"sessions": data.get("sessions", 0),
            "pages": {p: data["pages"].get(p, 0) for p in PAGES}}
    if any(type(v) is not int or v < 0 for v in
           [vals["sessions"], *vals["pages"].values()]):
        raise ValueError("invalid counters")
    return vals


def _read_totals(secret, days):
    cutoff = (date.fromisoformat(_today()) - timedelta(days=days-1)).isoformat()
    state = _state()
    snapshots = {}
    cloud_ok = True
    try:
        cfg = _config(secret)
        if cfg is None:
            raise RuntimeError("private storage unavailable")
        base, bucket, headers = cfg
        offset = 0
        names = []
        while True:
            r = requests.post(base + "list/" + bucket, headers=headers,
                              json={"prefix": PREFIX, "limit": 100,
                                    "offset": offset,
                                    "sortBy": {"column": "name", "order": "desc"}},
                              timeout=5)
            r.raise_for_status()
            batch = r.json()
            if not isinstance(batch, list):
                raise ValueError("invalid object list")
            names.extend(n for item in batch if isinstance(item, dict)
                         for n in [item.get("name", "")]
                         if isinstance(n, str)
                         and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}_[a-f0-9]{32}[.]json", n)
                         and cutoff <= n[:10] <= _today())
            if len(batch) < 100:
                break
            offset += len(batch)
            if offset >= 10000:
                cloud_ok = False
                break
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = {n: pool.submit(_download, cfg, n) for n in set(names)}
            for name, future in results.items():
                try:
                    snapshots[name] = future.result()
                except Exception:
                    cloud_ok = False
    except Exception:
        cloud_ok = False
    # Prefer the current process's latest snapshot, including pending writes.
    with state["lock"]:
        for day, row in state["days"].items():
            if day >= cutoff:
                snapshots[_name(day, state["instance"])] = _snapshot(row)
        pending = bool(state["dirty"])
    totals = { (date.fromisoformat(cutoff) + timedelta(days=i)).isoformat():
              {"sessions": 0, "pages": Counter()} for i in range(days)}
    for name, row in snapshots.items():
        day = name[:10]
        if day in totals:
            totals[day]["sessions"] += row["sessions"]
            totals[day]["pages"].update(row["pages"])
    return totals, cloud_ok, pending


def render_admin(secret, verified_email=None):
    """Server-side authorization. URL alone grants no access."""
    st.title("관리자 · 익명 이용 통계")
    admin = secret("ADMIN_PASSWORD")
    shared = secret("APP_PASSWORD")
    if not admin or hmac.compare_digest(admin.encode(), shared.encode()):
        st.warning("별도의 ADMIN_PASSWORD 설정이 필요합니다.")
        return
    until = st.session_state.get("_usage_admin_until", 0.0)
    if time.monotonic() >= until:
        with st.form("_usage_admin_form", clear_on_submit=True):
            attempt = st.text_input("관리자 비밀번호", type="password")
            submitted = st.form_submit_button("관리자 인증")
        if submitted:
            if hmac.compare_digest(attempt.encode(), admin.encode()):
                st.session_state["_usage_admin_until"] = time.monotonic() + 600
                st.rerun()
            else:
                st.error("관리자 인증에 실패했습니다.")
        return
    st.caption("한국시간 기준 · 익명 메뉴 집계 및 동의 기반 이메일별 접속 현황 · IP·검색어 미수집")
    if st.button("관리자 로그아웃"):
        st.session_state.pop("_usage_admin_until", None)
        st.query_params.pop("usage_admin", None)
        st.rerun()
    days = st.radio("조회 기간", [7, 30], horizontal=True, format_func=lambda n: f"최근 {n}일")
    from user_usage import render as render_identified
    render_identified(secret, verified_email, days)
    st.divider()
    totals, cloud_ok, pending = _read_totals(secret, days)
    if not cloud_ok or pending:
        st.warning("영구 저장 또는 일부 조회가 완료되지 않았습니다. 현재 표시 수치는 일부 누락될 수 있습니다.")
    today = totals[_today()]
    a, b, c = st.columns(3)
    a.metric("오늘 접속 세션", today["sessions"])
    b.metric("오늘 메뉴 진입", sum(today["pages"].values()))
    c.metric(f"최근 {days}일 접속 세션", sum(r["sessions"] for r in totals.values()))
    st.caption("세션 수는 실제 이용자 수가 아닙니다. 재접속 또는 다른 기기는 별도 세션으로 집계될 수 있습니다.")
    daily = pd.DataFrame([{"날짜": d, "접속 세션": r["sessions"],
                           "메뉴 진입": sum(r["pages"].values())}
                          for d, r in totals.items()]).set_index("날짜")
    st.subheader("일별 이용 추이")
    st.line_chart(daily)
    aggregate = Counter()
    for row in totals.values():
        aggregate.update(row["pages"])
    st.subheader("메뉴별 이용 횟수")
    counts = pd.DataFrame([{"메뉴": p, "진입 횟수": aggregate[p]} for p in PAGES])
    counts = counts.sort_values("진입 횟수", ascending=False).set_index("메뉴")
    st.bar_chart(counts)
    st.dataframe(counts, use_container_width=True)
    st.dataframe(daily.sort_index(ascending=False), use_container_width=True)
