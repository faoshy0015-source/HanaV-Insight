"""Read-only compatibility check. KIS documents these routes for stocks."""
import re
from datetime import datetime
import requests
import streamlit as st
from futures_radar_engine import get_json, KST
from kis_session import access_token, setting

PATH = "/uapi/domestic-stock/v1/quotations/"
CODES = ("04020000", "M04020000")
ISIN = "KRD040200002"


def credentials():
    return setting("KIS_APP_KEY"), setting("KIS_APP_SECRET")


def identity(row):
    code = str(row.get("stck_shrn_iscd") or row.get("iscd") or "").strip()
    name = re.sub(r"[\s_()]", "", str(row.get("hts_kor_isnm") or "")).lower()
    if code and code not in (*CODES, ISIN):
        return False
    if name and not re.fullmatch(r"(?:krx)?금(?:현물)?99\.99%?1kg", name):
        return False
    return bool(code or name)


def price(value):
    raw = str(value).strip()
    return int(raw) if raw.isdigit() and 10000 < int(raw) < 2000000 and int(raw)%10 == 0 else None


def minute(data, now):
    rows = data.get("output2") or []
    ticks = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        stamp = str(row.get("stck_bsop_date","")) + str(row.get("stck_cntg_hour",""))
        if not re.fullmatch(r"[0-9]{14}", stamp):
            continue
        try:
            when = datetime.strptime(stamp,"%Y%m%d%H%M%S").replace(tzinfo=KST)
            val = price(row.get("stck_prpr"))
            if (val and int(row.get("cntg_vol",0)) > 0 and when.date()==now.date()
                    and 900 <= when.hour*100+when.minute <= 1530 and when<=now):
                ticks.append((float(val),when))
        except (TypeError, ValueError):
            continue
    return max(ticks,key=lambda x:x[1],default=None)


def query(key, secret, access, code, now):
    params = dict(FID_COND_MRKT_DIV_CODE="J",FID_INPUT_ISCD=code)
    out = get_json(key,secret,access,PATH+"inquire-price","FHKST01010100",params).get("output") or {}
    if not isinstance(out,dict) or not price(out.get("stck_prpr")):
        return None, "현재가 미수신"
    if not identity(out):
        return None, "금 99.99 1kg 종목 확인 실패"
    chart = get_json(key,secret,access,PATH+"inquire-time-itemchartprice","FHKST03010200",
                     dict(params,FID_INPUT_HOUR_1=now.strftime("%H%M%S"),
                          FID_PW_DATA_INCU_YN="N",FID_ETC_CLS_CODE=""))
    meta = chart.get("output1") or {}
    if not isinstance(meta,dict) or (any(meta.get(k) for k in ("hts_kor_isnm","stck_shrn_iscd","iscd")) and not identity(meta)):
        return None, "분봉 종목 불일치"
    tick = minute(chart,now)
    return tick, "" if tick else "종목 확인 · 당일 거래량 있는 분봉 미수신"


@st.cache_data(ttl=12,show_spinner=False,max_entries=4)
def quote(key,secret):
    try:
        access = access_token(key,secret)
    except (ValueError,requests.RequestException):
        return None, "한투 인증 실패 · 기존 KIS 설정을 확인하세요."
    reasons=[]
    for code in CODES:
        try:
            tick,reason=query(key,secret,access,code,datetime.now(KST))
            if tick:
                return tick,""
        except requests.RequestException:
            return None,"한투 시세 통신 오류"
        except (ValueError,TypeError,AttributeError) as exc:
            match=re.fullmatch(r"KIS 조회 실패 \(([A-Z0-9]{4,15})\)",str(exc))
            reason=match[1] if match else "응답 형식 확인 필요"
            if reason=="EGW00123":
                access_token.clear(key,secret)
                return None,"한투 토큰 만료 · 다음 조회 시 재인증합니다."
            if reason=="EGW00201":
                return None,"한투 요청 한도 도달 · 잠시 후 재조회하세요."
        reasons.append(f"{code} {reason}")
    return None,"한투 금 현물 확인 불가 · "+" / ".join(reasons)
