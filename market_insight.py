"""HanaV market insight: observed ETF changes, sample breadth, and fresh headlines."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from html import escape
from threading import RLock
from zoneinfo import ZoneInfo
from xml.etree import ElementTree as ET
import math
import re

import pandas as pd
import requests
import streamlit as st
from sector_pulse import get_domestic_sector_pulse

KST = ZoneInfo("Asia/Seoul")
MIN_MOVE = 0.35  # percentage points, not relative return
MAX_HISTORY = 40


@st.cache_resource
def _history():
    # Public market snapshots shared across sessions, no personal information.
    return RLock(), []


def _observations(pulse):
    rows = pulse.get("instruments")
    if rows is None or rows.empty or not {"업종","티커","등락률(%)"}.issubset(rows):
        return {}
    data = rows.dropna(subset=["등락률(%)"]).drop_duplicates(["업종","티커"])
    result = {}
    for theme, group in data.groupby("업종"):
        values = {str(t): float(v) for t,v in zip(group["티커"],group["등락률(%)"])
                  if math.isfinite(float(v))}
        if values:
            result[str(theme)] = values
    return result


def _mean(values):
    return round(sum(values.values()) / len(values), 2)


def compare_snapshots(previous, current):
    """Compare identical ETF constituents; no artificial moves from missing quotes."""
    changes = []
    common = sorted(k for k in current.keys() & previous.keys()
                    if current[k].keys() == previous[k].keys())
    old_ranks = {k:i+1 for i,k in enumerate(sorted(common,key=lambda k:(-_mean(previous[k]),k)))}
    new_ranks = {k:i+1 for i,k in enumerate(sorted(common,key=lambda k:(-_mean(current[k]),k)))}
    for k in common:
        a,b = _mean(previous[k]),_mean(current[k])
        delta = round(b-a,2)
        rank_up = old_ranks[k]-new_ranks[k]
        if a <= -0.10 and b >= 0.10:
            label = "상승 전환"
        elif a >= 0.10 and b <= -0.10:
            label = "하락 전환"
        elif delta >= MIN_MOVE and new_ranks[k] <= 5 and old_ranks[k] > 5:
            label = "강세 상위권 진입"
        elif delta >= MIN_MOVE:
            label = "상승 탄력 확대" if b > 0 else "낙폭 축소"
        elif delta <= -MIN_MOVE:
            label = "상승 탄력 둔화" if b > 0 else "약세 확대"
        else:
            continue
        changes.append({"theme":k,"before":a,"after":b,"delta":delta,
                        "label":label,"old_rank":old_ranks[k],"rank":new_ranks[k],
                        "rank_up":rank_up})
    return sorted(changes,key=lambda x:(-abs(x["delta"]),x["theme"]))


def _capture(pulse, now):
    try:
        stamp = datetime.fromisoformat(pulse.get("retrieved_at","")).astimezone(KST)
    except (ValueError,TypeError,AttributeError):
        return None,None,[],0
    data = _observations(pulse)
    # Outside ordinary session hours, never treat old closes as new intraday moves.
    if (not data or stamp.date()!=now.date() or now.weekday()>=5
            or not (540 <= now.hour*60+now.minute < 930)
            or not (540 <= stamp.hour*60+stamp.minute < 930)):
        return stamp,None,[],0
    lock, history = _history()
    with lock:
        history[:] = [(t,d) for t,d in history if t.date()==stamp.date()
                     and t >= stamp-timedelta(minutes=40)]
        if not any(t==stamp for t,_ in history):
            history.append((stamp,data))
            history.sort(key=lambda row:row[0])
            del history[:-MAX_HISTORY]
        candidates = [(t,d) for t,d in history
                      if timedelta(minutes=2) <= stamp-t <= timedelta(minutes=30)]
        if not candidates:
            return stamp,None,[],0
        old_stamp,old = candidates[-1]
        comparable = sum(1 for k in old.keys() & data.keys()
                         if old[k].keys()==data[k].keys())
        return stamp,old_stamp,compare_snapshots(old,data),comparable


def _canonical(title):
    return re.sub(r"[\W_]+","",title).casefold()


def _read_news(query, now):
    try:
        r=requests.get("https://news.google.com/rss/search",
            params={"q":query,"hl":"ko","gl":"KR","ceid":"KR:ko"},
            headers={"User-Agent":"Mozilla/5.0"},timeout=(3,6))
        r.raise_for_status()
        root=ET.fromstring(r.content[:700000])
        rows=[]
        for item in root.findall(".//channel/item")[:25]:
            title=(item.findtext("title") or "").strip()
            link=(item.findtext("link") or "").strip()
            source=(item.findtext("source") or "").strip()
            if source and title.endswith(" - "+source):
                title=title[:-(len(source)+3)]
            try:
                stamp=parsedate_to_datetime(item.findtext("pubDate") or "")
                if stamp.tzinfo is None:
                    continue
                stamp=stamp.astimezone(KST)
            except (ValueError,TypeError,OverflowError):
                continue
            if (not title or not link.startswith("https://")
                    or stamp>now or stamp.date()!=now.date()
                    or now-stamp>timedelta(hours=2)):
                continue
            rows.append({"title":title,"link":link,"source":source,"stamp":stamp})
        return rows
    except (requests.RequestException,ET.ParseError,ValueError,TypeError):
        return []


@st.cache_data(ttl=180,show_spinner=False,max_entries=24)
def fresh_news(themes):
    now=datetime.now(KST)
    queries=["코스피 코스닥 장중 증시 when:1d",
             "국내 증시 특징주 업종 when:1d"]
    # Dynamic searches for currently strong or changing themes, never a fixed company.
    for theme in themes[:3]:
        term=theme.replace("·"," OR ")
        queries.append(f"({term}) 주식 증시 when:1d")
    with ThreadPoolExecutor(max_workers=5) as pool:
        batches=list(pool.map(lambda q:_read_news(q,now),queries))
    def unique(rows):
        seen=set()
        result=[]
        for row in sorted(rows,key=lambda x:x["stamp"],reverse=True):
            key=_canonical(row["title"])
            if key and key not in seen:
                result.append(row)
                seen.add(key)
        return result
    broad=unique([x for batch in batches[:2] for x in batch
                 if any(k in x["title"] for k in ("코스피","코스닥","증시","주식시장","특징주"))])
    related=unique([x for batch in batches[2:] for x in batch
                   if any(t in x["title"] for name in themes for t in name.split("·") if len(t)>=2)])
    # Limit topical items to avoid the former single-company dominance.
    chosen=unique(broad[:3]+related[:2])
    return chosen[:5]


def _rank_html(frame, positive):
    chosen=frame[frame["등락률(%)"].gt(0) if positive else frame["등락률(%)"].lt(0)]
    chosen=chosen.sort_values("등락률(%)",ascending=not positive).head(3)
    if chosen.empty:
        return '<div style="color:#6b8078;font-size:13px">해당 업종 없음</div>'
    color="#c93440" if positive else "#2463b8"
    return "".join(
        '<div style="display:flex;justify-content:space-between;gap:8px;padding:3px 0">'
        +'<span>'+escape(str(r["업종"]))+'</span>'
        +f'<b style="color:{color}">{float(r["등락률(%)"]):+.2f}%</b></div>'
        for _,r in chosen.iterrows())


@st.fragment(run_every=180)
def render_market_insight(scope, quote_loader):
    """Refresh just this card every three minutes while the page is connected."""
    now=datetime.now(KST)
    try:
        pulse=get_domestic_sector_pulse()
        frame=pulse["summary"].dropna(subset=["등락률(%)"])
        frame=frame[frame["시세확인 ETF"].gt(0)]
    except Exception:
        st.warning("시장 인사이트: ETF 시세를 조회하지 못했습니다.")
        return
    stamp, previous, changes, comparable = _capture(pulse,now)
    with st.container(border=True):
        st.markdown("#### 📊 실시간 시장 인사이트")
        st.caption("3분 자동 갱신 · 이 카드만 자동 갱신 · 시세 제공 지연 가능")
        try:
            quotes, fetched=quote_loader()
            if scope!="전체":
                quotes=quotes[quotes["시장"].eq(scope)]
            count=len(quotes)
            if count:
                up=int(quotes["등락률(%)"].gt(0).sum())
                down=int(quotes["등락률(%)"].lt(0).sum())
                a,b,c=st.columns(3)
                a.metric("상승 종목",f"{up}/{count}")
                b.metric("하락 종목",f"{down}/{count}")
                c.metric("보합 종목",f"{count-up-down}/{count}")
                st.caption(f"{scope} 대표주 표본 · 조회 {fetched} · 전체 시장 등락 종목 수 아님")
        except Exception:
            st.caption("대표주 표본 시세 미확인")
        st.markdown("**ETF 기준 강세·약세 업종**")
        if frame.empty:
            st.info("확인 가능한 ETF 업종 시세가 없습니다.")
        else:
            a,b=st.columns(2)
            for col,positive in ((a,True),(b,False)):
                with col:
                    st.markdown(('<b style="color:#c93440">▲ 강세 TOP 3</b>' if positive else
                        '<b style="color:#2463b8">▼ 약세 TOP 3</b>')+_rank_html(frame,positive),
                        unsafe_allow_html=True)
            st.caption(f"국내 ETF 등록 분류 중 {len(frame)}개 확인 · "
                       +("조회 "+stamp.strftime("%H:%M:%S KST") if stamp else "조회 시각 미확인")
                       +" · 시장 선택과 무관한 국내 전체 ETF 분류")
        st.divider()
        st.markdown("**장중 변화 감지**")
        if previous is None:
            st.caption("비교 가능한 당일 시세가 아직 없습니다. 장중 첫 조회 후 다음 갱신부터 비교하며 장외에는 표시하지 않습니다.")
        elif not comparable:
            st.caption("동일 ETF 구성으로 비교할 수 있는 업종이 없습니다.")
        else:
            st.caption(f"{previous:%H:%M:%S} → {stamp:%H:%M:%S} · 동일 구성 {comparable}개 분류 · 기준 ±{MIN_MOVE:.2f}%p 또는 상승/하락 전환")
            if not changes:
                st.caption("비교 시점 대비 기준을 충족한 변화가 없습니다.")
            for row in changes[:5]:
                color="#c93440" if row["delta"]>0 else "#2463b8"
                ranks=(f" · 비교군 순위 {row['old_rank']}→{row['rank']}"
                       if abs(row["rank_up"])>=2 else "")
                st.markdown(f'<div style="margin:5px 0"><b style="color:{color}">'
                    +escape(row["theme"]+" "+row["label"])+'</b>'
                    +f'　{row["before"]:+.2f}% → {row["after"]:+.2f}% '
                    +f'(<b style="color:{color}">{row["delta"]:+.2f}%p</b>)'
                    +escape(ranks)+'</div>',unsafe_allow_html=True)
        st.divider()
        st.markdown("**최근 시장 뉴스 · 2시간 이내**")
        leaders=frame[frame["등락률(%)"].gt(0)].sort_values("등락률(%)",ascending=False)["업종"].tolist()
        themes=tuple(dict.fromkeys([r["theme"] for r in changes[:2]]+leaders[:3]))[:3]
        articles=fresh_news(themes)
        # Cached articles may have just passed the age limit.
        articles=[r for r in articles if r["stamp"].date()==now.date()
                  and timedelta(0)<=now-r["stamp"]<=timedelta(hours=2)]
        if not articles:
            st.caption("최근 2시간 이내 관련 뉴스가 확인되지 않았습니다.")
        for article in articles:
            st.markdown(f'<div style="margin:5px 0"><span style="color:#6b8078;font-size:12px">'
                +article["stamp"].strftime("%H:%M")+'</span>　<a href="'
                +escape(article["link"],quote=True)+'" target="_blank" rel="noopener noreferrer">'
                +escape(article["title"])+'</a> <span style="font-size:11px;color:#6b8078">'
                +escape(article["source"])+'</span></div>',unsafe_allow_html=True)
        st.caption("ETF 평균 등락률 변화는 가격 모멘텀이며 자금 유입·외국인 순매매가 아닙니다. 뉴스는 관련 보도 제목으로 상승 원인을 확정하지 않습니다. 데이터가 부족하면 추정하지 않습니다.")
