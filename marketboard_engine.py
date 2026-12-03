"""Read-only KRX market board. No orders, no persistent credentials or ticks."""
from collections import deque
from datetime import datetime, timedelta, timezone
import json
import math
import re
import threading
import time

KST = timezone(timedelta(hours=9))
BASE = "https://openapi.koreainvestment.com:9443"
TR = "H0STCNT0"
MAX_CODES = 20
LEASE = 45
FIELDS = 46

def number(v):
    try:
        n = float(str(v).replace(",", ""))
        return n if math.isfinite(n) else None
    except (ValueError, TypeError):
        return None

def session_open():
    t = datetime.now(KST)
    return t.weekday() < 5 and 900 <= t.hour * 100 + t.minute < 1530

def rank_rows(key, secret, token):
    import requests
    groups, errors = {}, []
    for label, mode in (("거래금액", "3"), ("거래증가율", "1"), ("평균거래량", "0")):
        try:
            p = {"FID_COND_MRKT_DIV_CODE":"J", "FID_COND_SCR_DIV_CODE":"20171",
                 "FID_INPUT_ISCD":"0000", "FID_DIV_CLS_CODE":"1", "FID_BLNG_CLS_CODE":mode,
                 "FID_TRGT_CLS_CODE":"111111111", "FID_TRGT_EXLS_CLS_CODE":"0000000000",
                 "FID_INPUT_PRICE_1":"", "FID_INPUT_PRICE_2":"", "FID_VOL_CNT":"",
                 "FID_INPUT_DATE_1":""}
            r = requests.get(BASE+"/uapi/domestic-stock/v1/quotations/volume-rank",
                headers={"authorization":"Bearer "+token,"appkey":key,"appsecret":secret,
                         "tr_id":"FHPST01710000","custtype":"P"},params=p,timeout=6)
            r.raise_for_status()
            j = r.json()
            if str(j.get("rt_cd")) != "0": raise ValueError("rank rejected")
            rows = []
            for v in j.get("output") or []:
                code = str(v.get("mksc_shrn_iscd","")).strip()
                name = str(v.get("hts_kor_isnm","")).strip()
                if not re.fullmatch(r"\d{6}",code) or not name: continue
                rows.append(dict(code=code,name=name,price=number(v.get("stck_prpr")),
                    pct=number(v.get("prdy_ctrt")),volume=number(v.get("acml_vol")),
                    amount=number(v.get("acml_tr_pbmn")),growth=number(v.get("vol_inrt"))))
            groups[label] = rows[:30]
        except Exception:
            errors.append(label)
    return groups, errors

def candidates(groups, limit=MAX_CODES):
    """Round robin: don't let large caps crowd out growth ranking."""
    ordered = {}
    lists = list(groups.values())
    for i in range(max(map(len, lists), default=0)):
        for rows in lists:
            if i < len(rows):
                row = rows[i]
                ordered.setdefault(row["code"], row)
                if len(ordered) >= limit: return ordered
    return ordered

def parse_ticks(message):
    if not isinstance(message,str): return []
    parts = message.split("|",3)
    if len(parts)!=4 or parts[0]!="0" or parts[1]!=TR: return []
    try: count=int(parts[2])
    except ValueError: return []
    v=parts[3].split("^")
    if count<1 or len(v)!=count*FIELDS: return []
    out=[]
    for i in range(count):
        f=v[i*FIELDS:(i+1)*FIELDS]
        price,vol,cum=number(f[2]),number(f[12]),number(f[13])
        if not re.fullmatch(r"\d{6}",f[0]) or not re.fullmatch(r"\d{6}",f[1]): continue
        if price is None or vol is None or cum is None or min(price,vol,cum)<=0: continue
        out.append(dict(code=f[0],trade_time=f[1],price=price,volume=vol,cumulative=cum,
                        pct=number(f[5]),strength=number(f[18]),date=f[33]))
    return out

def metrics(ticks, now, started, window=10):
    """Compare complete, non-overlapping reception-time windows."""
    recent=[(t,x) for t,x in ticks if now-window<t<=now]
    prior=[x for t,x in ticks if now-window-60<t<=now-window]
    if not recent or now-started<window: return None
    vol=sum(x["volume"] for _,x in recent)
    amount=sum(x["volume"]*x["price"] for _,x in recent)
    baseline=sum(x["volume"] for x in prior)/60*window
    ratio=vol/baseline if now-started>=window+60 and baseline>0 else None
    last=recent[-1][1]
    return dict(price=last["price"],pct=last["pct"],volume=vol,amount=amount,ratio=ratio,
                largest=max(x["volume"]*x["price"] for _,x in recent),
                strength=last["strength"],trade_time=last["trade_time"])

def snapshot_delta(old, new, elapsed):
    if not 3<=elapsed<=60: return None
    a,b=old.get("volume"),new.get("volume")
    c,d=old.get("amount"),new.get("amount")
    if None in (a,b,c,d) or b<a or d<c: return None
    return dict(seconds=elapsed,volume=b-a,amount=d-c)

class Board:
    """One WebSocket per cached API credential pair; idle clients release the socket."""
    def __init__(self,key,secret):
        self.key,self.secret=key,secret
        self.lock=threading.RLock()
        self.thread=None
        self.until=0
        self.desired={}
        self.active=set()
        self.rejected=set()
        self.ticks={}
        self.started={}
        self.last_cum={}
        self.status="대기"
        self.approval=""
        self.approval_at=0
        self.rank_time=0
        self.rank_day=""
        self.rank_previous={}
        self.rank_deltas={}
        self.rank_groups={}
        self.rank_errors=[]
        self.rank_lock=threading.Lock()

    def ranks(self, token):
        with self.rank_lock:
            if time.monotonic()-self.rank_time>=15:
                groups, errors = rank_rows(self.key,self.secret,token)
                stamp=time.monotonic()
                day=datetime.now(KST).strftime("%Y%m%d")
                combined={v["code"]:v for rows in groups.values() for v in rows}
                elapsed=stamp-self.rank_time
                self.rank_deltas={}
                if day==self.rank_day and session_open():
                    for code,row in combined.items():
                        if code in self.rank_previous:
                            d=snapshot_delta(self.rank_previous[code],row,elapsed)
                            if d: self.rank_deltas[code]=d
                self.rank_previous=combined
                self.rank_time,self.rank_day=stamp,day
                self.rank_groups,self.rank_errors=groups,errors
            return self.rank_groups,self.rank_errors,dict(self.rank_deltas)

    def touch(self, desired):
        with self.lock:
            if not session_open() or not desired: return
            self.desired=dict(desired)
            self.until=time.monotonic()+LEASE
            if not self.thread or not self.thread.is_alive():
                self.thread=threading.Thread(target=self.run,daemon=True)
                self.thread.start()

    def snapshot(self,window):
        with self.lock:
            now=time.monotonic()
            rows=[]
            if session_open() and self.status=="연결":
                for code in self.active & self.desired.keys():
                    m=metrics(self.ticks.get(code,()),now,self.started.get(code,now),window)
                    if m: rows.append(dict(code=code,name=self.desired[code]["name"],**m))
            return self.status,len(self.active),rows,len(self.rejected)

    def run(self):
        import requests
        try:
            import websocket
        except ImportError:
            with self.lock: self.status="websocket-client 미설치"
            return
        while session_open() and time.monotonic()<self.until:
            ws=None
            try:
                with self.lock:
                    self.status="연결 시도"
                    self.active.clear(); self.rejected.clear()
                    self.ticks.clear(); self.started.clear(); self.last_cum.clear()
                if not self.approval or time.monotonic()-self.approval_at>72000:
                    r=requests.post(BASE+"/oauth2/Approval",json={"grant_type":"client_credentials",
                                    "appkey":self.key,"secretkey":self.secret},timeout=8)
                    r.raise_for_status()
                    self.approval=r.json()["approval_key"]
                    self.approval_at=time.monotonic()
                ws=websocket.create_connection("ws://ops.koreainvestment.com:21000",
                                               timeout=5,enable_multithread=True)
                ws.settimeout(1)
                subscribed=set()
                last_sync=0
                while session_open() and time.monotonic()<self.until:
                    now=time.monotonic()
                    if now-last_sync>=30 or not subscribed:
                        with self.lock: desired=set(self.desired)
                        for code,typ in [(c,"2") for c in subscribed-desired]+[(c,"1") for c in desired-subscribed]:
                            ws.send(json.dumps({"header":{"approval_key":self.approval,"custtype":"P",
                                "tr_type":typ,"content-type":"utf-8"},"body":{"input":{"tr_id":TR,"tr_key":code}}}))
                            with self.lock:
                                if typ=="2":
                                    self.active.discard(code); self.rejected.discard(code)
                                    self.ticks.pop(code,None); self.started.pop(code,None); self.last_cum.pop(code,None)
                            time.sleep(.08)
                        subscribed=desired
                        last_sync=now
                    try: msg=ws.recv()
                    except websocket.WebSocketTimeoutException: continue
                    if not msg: raise ConnectionError("closed")
                    if msg.startswith("{"):
                        ack=json.loads(msg)
                        header=ack.get("header",{})
                        if header.get("tr_id")=="PINGPONG":
                            ws.pong(msg.encode()); continue
                        body=ack.get("body") or {}
                        code=header.get("tr_key","")
                        if code in subscribed and str(body.get("rt_cd"))!="0":
                            with self.lock:
                                self.rejected.add(code); self.active.discard(code)
                        continue
                    for tick in parse_ticks(msg):
                        code=tick["code"]
                        if code not in subscribed: continue
                        current=datetime.now(KST)
                        if tick["date"]!=current.strftime("%Y%m%d"): continue
                        try:
                            stamp=datetime.strptime(tick["trade_time"],"%H%M%S").time()
                            lag=(current-datetime.combine(current.date(),stamp,KST)).total_seconds()
                        except ValueError: continue
                        if not -3<=lag<=15: continue
                        with self.lock:
                            prev=self.last_cum.get(code)
                            if prev is not None and tick["cumulative"]<=prev: continue
                            self.last_cum[code]=tick["cumulative"]
                            self.active.add(code); self.rejected.discard(code)
                            self.status="연결"
                            t=time.monotonic()
                            self.started.setdefault(code,t)
                            q=self.ticks.setdefault(code,deque())
                            q.append((t,tick))
                            while q and t-q[0][0]>125: q.popleft()
                            while len(q)>100000:
                                dropped=q.popleft()
                                self.started[code]=max(self.started[code],dropped[0])
            except Exception:
                with self.lock: self.status="연결 중단 · 재시도"; self.active.clear()
                time.sleep(8)
            finally:
                if ws:
                    try: ws.close()
                    except Exception: pass
        with self.lock:
            self.status="장외 또는 감시 종료"; self.active.clear()
