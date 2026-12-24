"""Public macro quotes and scheduled events. All display dates are Korean."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from math import isfinite
from urllib.parse import quote
from zoneinfo import ZoneInfo

import requests

KST=ZoneInfo("Asia/Seoul")
ET=ZoneInfo("America/New_York")
SERIES={"fx":("KRW=X","원·달러"),"rate":("^TNX","미 10년물"),
        "us":("^GSPC","S&P 500"),"oil":("CL=F","WTI 선물")}
FEEDS={"BLS":"https://www.bls.gov/schedule/news_release/bls.ics",
       "BEA":"https://www.bea.gov/news/schedule/ics/online-calendar-subscription.ics"}
RELEASES=[
    ("consumer price index","미국 소비자물가","근원물가와 미국 국채금리 반응"),
    ("producer price index","미국 생산자물가","기업의 원가 부담과 물가 압력"),
    ("employment situation","미국 고용보고서","비농업 고용과 실업률, 임금 상승률"),
    ("job openings and labor turnover","미국 구인·이직 보고서","구인 건수와 노동 수요 변화"),
    ("personal income and outlays","미국 개인소비지출·PCE 물가","근원 PCE와 소비 증가율"),
    ("gross domestic product","미국 GDP","성장률과 민간소비 기여도"),
]


def fetch(url):
    r=requests.get(url,timeout=(2,4),headers={"User-Agent":"Mozilla/5.0 MarketInsight/1.0"})
    r.raise_for_status()
    return r.content


def events_from_ics(raw,source):
    from icalendar import Calendar
    cal=Calendar.from_ical(raw)
    rows=[]
    for item in cal.walk("VEVENT"):
        if str(item.get("STATUS","")).upper()=="CANCELLED" or "DTSTART" not in item:
            continue
        when=item.decoded("DTSTART")
        if not isinstance(when,datetime):
            continue
        if not when.tzinfo:
            when=when.replace(tzinfo=ET)
        name=str(item.get("SUMMARY","")).lower()
        for match,label,watch in RELEASES:
            if match in name and "by state" not in name and "by metropolitan" not in name:
                rows.append((when.astimezone(KST),label,watch,source))
                break
    return rows


def published():
    # BOK press release 2026-10-29, FOMC tentative calendar 2025-09-05.
    # Dates without a published clock time are displayed as dates only.
    for md in "0114 0225 0409 0527 0715 0826 1015 1125".split():
        yield ("2027-"+md[:2]+"-"+md[2:],"한국은행 기준금리 결정","통화정책방향 문구와 향후 금리 경로","한국은행")
    for md in "0127 0317 0428 0609 0728 0915 1027 1208".split():
        when=datetime(2027,int(md[:2]),int(md[2:]),14,tzinfo=ET)
        yield (when.astimezone(KST),"미 연준 FOMC 금리 결정","성명과 30분 뒤 기자회견의 금리 전망","Fed")
    # NYSE hours, KRX year-end notice and Korea CPI 2026 release schedule.
    yield (datetime(2026,12,24,13,tzinfo=ET).astimezone(KST),"뉴욕증시 조기 폐장","거래시간 단축에 따른 유동성 변화","NYSE")
    yield ("2026-12-25","한국·미국 증시 성탄절 휴장","연휴 중 해외 재료와 재개장 시 가격 변동","KRX·NYSE")
    yield ("2026-12-31","국내 증시 연말 휴장","연말 해외 시장과 원화 움직임","KRX")
    yield (datetime(2026,12,31,8,tzinfo=KST),"한국 소비자물가","연간·12월 물가와 기준금리 전망","국가데이터처")
    yield ("2027-01-01","한국·미국 증시 신정 휴장","연휴 중 환율과 해외 시장 변화","KRX·NYSE")
    yield (datetime(2027,1,4,10,tzinfo=KST),"국내 증시 연초 개장","평소보다 한 시간 늦은 정규장 개장","KRX")


def schedule(now,events):
    end=now.date()+timedelta(days=1)
    selected={}
    for when,label,watch,source in events:
        if isinstance(when,str):
            date=datetime.fromisoformat(when).date()
            # Do not present an untimed event as upcoming on the event day.
            if date!=end and not (date==now.date() and "휴장" in label):
                continue
            clock="휴장" if "휴장" in label else "시각 미정"
            order="23:59"
        else:
            when=when.astimezone(KST)
            if when<=now or when.date()>end:
                continue
            date=when.date()
            clock=order=when.strftime("%H:%M")
        selected[date.isoformat(),order,label]=[date.strftime("%m/%d")+" "+clock,label,watch,source]
    return [selected[k] for k in sorted(selected)][:3]


def macro_value(key,data,now):
    symbol,name=SERIES[key]
    chart=data["chart"]["result"][0]
    meta=chart["meta"]
    if meta["symbol"]!=symbol:
        return None
    t=datetime.fromtimestamp(meta["regularMarketTime"],KST)
    if not -59<=(now-t).total_seconds()<=(12 if key in ("fx","oil") else 42)*3600:
        return None
    zone=ZoneInfo(meta["exchangeTimezoneName"])
    day=t.astimezone(zone).date()
    prev=[(datetime.fromtimestamp(ts,zone),float(v)) for ts,v in
          zip(chart["timestamp"],chart["indicators"]["quote"][0]["close"])
          if v is not None and datetime.fromtimestamp(ts,zone).date()<day]
    if not prev or (day-prev[-1][0].date()).days>5:
        return None
    base=prev[-1][1]
    value=float(meta["regularMarketPrice"])
    if not (isfinite(value) and isfinite(base) and base>0 and value>0 and .5<value/base<1.5):
        return None
    change=round((value-base)*100 if key=="rate" else (value/base-1)*100,2)
    unit={"fx":"원","rate":"%","oil":"달러","us":"pt"}[key]
    return dict(key=key,name=name,level=f"{value:,.2f}"+unit,change=change,
                delta=f"{change:+.2f}"+("bp" if key=="rate" else "%"),time=t.strftime("%m/%d %H:%M"))


def retrieve(key,now):
    import json
    try:
        if key in FEEDS:
            return events_from_ics(fetch(FEEDS[key]),key) or None
        url="https://query1.finance.yahoo.com/v8/finance/chart/"+quote(SERIES[key][0],safe="")+"?interval=1d&range=1mo"
        return macro_value(key,json.loads(fetch(url)),now)
    except Exception:
        # A single missing quote or malformed external feed must not block the letter.
        return None


def context(stamp):
    now=datetime.strptime(stamp[:16],"%Y-%m-%d %H:%M").replace(tzinfo=KST)
    with ThreadPoolExecutor(6) as pool:
        jobs={k:pool.submit(retrieve,k,now) for k in (*SERIES,*FEEDS)}
        values={k:v.result() for k,v in jobs.items()}
    events=list(published())
    for k in FEEDS:
        events.extend(values[k] or [])
    return dict(macro=[values[k] for k in SERIES if values[k]],events=schedule(now,events),
                missing=[k for k in FEEDS if values[k] is None])


def backdrop(d):
    values={row["key"]:row["change"] for row in d.get("macro",[])}
    idx=d["indices"]
    actual=len(idx)==2 and all(r[-1]!="중앙값" for r in idx)
    parts=[]
    if actual:
        a,b=[r[2] for r in idx]
        if a*b<0:
            parts.append(f"두 지수의 등락률 차이는 {abs(a-b):.2f}%포인트로, 시장별 온도 차가 뚜렷합니다." if abs(a-b)>=1 else
                         f"두 지수의 방향은 달랐지만 등락률 격차는 {abs(a-b):.2f}%포인트입니다.")
        elif a*b>0 and values.get("us",0)!=0:
            together=a*values["us"]>0
            parts.append("국내 두 지수가 미국 S&P 500과 같은 방향으로 움직였습니다." if together else
                         "국내 두 지수는 미국 S&P 500과 반대 방향으로 움직였습니다.")
    rate,fx,oil=values.get("rate",0),values.get("fx",0),values.get("oil",0)
    if fx>=.15 and rate>=2:
        parts.append("미 국채금리와 원·달러 환율이 함께 올라 주식의 할인율 부담과 외국인 투자자의 환차손 위험이 커질 수 있습니다.")
    elif fx<=-.15 and rate<=-2:
        parts.append("미 국채금리 하락과 원화 강세가 겹쳐 주식의 할인율 부담과 외국인 투자자의 환차손 위험이 줄어들 수 있습니다.")
    elif abs(oil)>=2:
        parts.append("국제유가가 올라 수입 물가와 기업 원가에 부담이 될 수 있습니다." if oil>0 else
                     "국제유가가 내려 에너지 수입 비용 부담을 덜 수 있습니다.")
    elif abs(rate)>=2:
        parts.append("미 장기금리 상승은 미래 이익의 현재 가치를 낮춰 성장주에 부담이 될 수 있습니다." if rate>0 else
                     "미 장기금리 하락은 미래 이익에 적용하는 할인율을 낮춰 성장주에 유리할 수 있습니다.")
    elif abs(fx)>=.15:
        parts.append("원화 약세는 외국인 투자자의 달러 환산 수익률과 국내 기업의 수입 비용에 부담을 줄 수 있습니다." if fx>0 else
                     "원화 강세는 수입 비용을 낮추지만 수출 기업의 달러 매출을 원화로 환산할 때는 불리할 수 있습니다.")
    if actual and len(parts)==2 and d.get("concentration") and a*(d["breadth"][0]-d["breadth"][2])<0:
        compare=d["concentration"]
        if len(" ".join(parts+[compare]))<=155:
            parts.append(compare)
    elif len(parts)<2 and d.get("concentration"):
        parts.append(d["concentration"])
    if not parts:
        up,flat,down=d["breadth"]
        parts.append(f"집계 종목 중 {100*up/sum(d['breadth']):.1f}%가 상승했습니다. 시장의 방향을 판단하려면 상승세가 더 많은 종목으로 확산되는지 살펴봐야 합니다.")
    return " ".join(parts)


def calendar_text(events):
    return "\n".join(f"{t}  {name} · {watch} ({source})" for t,name,watch,source in events)
