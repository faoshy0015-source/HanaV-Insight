"""Public indicative quotes. Never silently substitute a futures contract for XAU."""
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo
import requests
import pandas as pd
from bs4 import BeautifulSoup

KST=ZoneInfo("Asia/Seoul")
KRX="https://jugamap.keywordegg.com/gold/krx"
XAU="https://api.gold-api.com/price/XAU"
FX="https://query1.finance.yahoo.com/v8/finance/chart/KRW=X"
# Offline reference only, dated daily observations, not synchronous quotes.
# KRX via 주가맵, XAU/USD and USD/KRW via Investing.com historical tables.
ARCHIVE={"2026-12-23":[155750,3617.48,1337.85],"2026-12-22":[155900,3597.78,1337.12],"2026-12-21":[157520,3618.02,1333.11],"2026-12-18":[159270,3657.4,1343.52],"2026-12-17":[160000,3695.18,1340.05],"2026-12-16":[160300,3659.05,1354.94],"2026-12-15":[160090,3705.83,1339.84],"2026-12-14":[158230,3665.04,1324.43],"2026-12-11":[156960,3730.74,1325.32],"2026-12-10":[161100,3682.59,1329.08],"2026-12-09":[160090,3835.64,1318.56],"2026-12-08":[161400,3757.45,1318.62],"2026-12-07":[159740,3777.44,1312.31],"2026-12-04":[155090,3790.45,1318.22],"2026-12-03":[155710,3732.56,1317.87],"2026-12-02":[153600,3660.07,1325.55],"2026-12-01":[155060,3606.08,1327.5],"2026-11-30":[156490,3626.54,1324.83],"2026-11-27":[157350,3654.08,1333.47],"2026-11-26":[154490,3566.45,1343.18]}


def fetch(url):
    r=requests.get(url,headers={"User-Agent":"Mozilla/5.0 MarketInsight/1.0"},timeout=(2,4))
    r.raise_for_status()
    return r


def parse_krx(html):
    soup=BeautifulSoup(html,"html.parser")
    rows={}
    for table in soup.find_all("table"):
        if "종가" not in table.get_text() or "날짜" not in table.get_text():
            continue
        for tr in table.find_all("tr"):
            cells=[e.get_text(strip=True) for e in tr.find_all("td")]
            if len(cells)<2 or not re.fullmatch(r"20\d\d[-.]\d\d[-.]\d\d",cells[0]):
                continue
            price=cells[1].replace(",","").replace("원","").strip()
            if price.isdigit() and 10000<int(price)<2000000 and int(price)%10==0:
                rows[cells[0].replace(".","-")]=int(price)
        if rows:
            break
    if not rows:
        raise ValueError("KRX 일별 종가 없음")
    return rows


def international():
    raw=fetch(XAU).json()
    if raw.get("symbol")!="XAU":
        raise ValueError("XAU 코드 확인 필요")
    stamp=pd.Timestamp(raw["updatedAt"]).tz_convert(KST)
    return float(raw["price"]),stamp


def exchange():
    meta=fetch(FX+"?interval=5m&range=5d").json()["chart"]["result"][0]["meta"]
    if meta["symbol"]!="KRW=X":
        raise ValueError("통화 확인 필요")
    return float(meta["regularMarketPrice"]),pd.Timestamp(meta["regularMarketTime"],unit="s",tz="UTC").tz_convert(KST)


def history(url):
    rows={}
    for tr in BeautifulSoup(fetch(url).content,"html.parser").select("table tr"):
        fields=[c.get_text(strip=True) for c in tr.find_all("td")]
        if len(fields)<2:
            continue
        m=re.fullmatch(r"(20\d\d)년\s*(\d+)월\s*(\d+)일",fields[0])
        if m:
            day=datetime(*map(int,m.groups())).date().isoformat()
            value=fields[1].replace(",","")
            if re.fullmatch(r"[0-9]+(\.[0-9]+)?",value) and float(value)>0:
                rows[day]=float(value)
    return rows


def snapshot(current_only=False):
    jobs={"krx":lambda:parse_krx(fetch(KRX).content.decode("utf-8")),
          "gold":international,"fx":exchange,
          "gold_days":lambda:history("https://kr.investing.com/currencies/xau-usd-historical-data"),
          "fx_days":lambda:history("https://kr.investing.com/currencies/usd-krw-historical-data")}
    if current_only:
        jobs={k:jobs[k] for k in ("gold","fx")}
    now=pd.Timestamp.now(tz=KST)
    data={}
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures={k:pool.submit(fn) for k,fn in jobs.items()}
        for k,f in futures.items():
            try:
                result=f.result()
                if k in ("gold","fx"):
                    val,stamp=result
                    if not (0<val<100000 and -300<=(now-stamp).total_seconds()<86400*5):
                        continue
                data[k]=result
            except (ValueError,TypeError,AttributeError,KeyError,IndexError,requests.RequestException,UnicodeError):
                continue
    return data


def daily(data):
    series=[]
    for idx,k in enumerate(("krx","gold_days","fx_days")):
        values={d:r[idx] for d,r in ARCHIVE.items()}
        values.update(data.get(k,{}))
        series.append(pd.Series(values,name=k))
    frame=pd.concat(series,axis=1).sort_index()
    frame.index=pd.to_datetime(frame.index,errors="coerce")
    return frame[frame.index<=pd.Timestamp.now(tz=KST).tz_localize(None)]
