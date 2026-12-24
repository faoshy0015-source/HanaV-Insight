"""Local market commentary with an hourly shared snapshot."""
import json
import math
import sqlite3
from contextlib import closing
from pathlib import Path
import time
from datetime import datetime
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor

import requests
import streamlit as st
from letter_context import context, backdrop, calendar_text

KST=ZoneInfo("Asia/Seoul")
FIELDS=("오늘의 제목","시장 흐름","시장 배경과 영향","관전 포인트")
LIMITS=(32,125,155,85)


DB=Path.home()/".market-insight"/"brief-v1.sqlite"
INTERVAL=3600


def connect():
    DB.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    db=sqlite3.connect(DB,timeout=4)
    db.execute("CREATE TABLE IF NOT EXISTS brief(id INTEGER PRIMARY KEY, created REAL, payload TEXT)")
    return db


def latest(db):
    return db.execute("SELECT created,payload FROM brief WHERE id=1").fetchone()


def shared_brief(build):
    """One writer across sessions. Rollback leaves the old issue intact."""
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row=latest(db)
        if row and time.time()<row[0]+INTERVAL:
            return row
        payload=json.dumps(build(),ensure_ascii=False,allow_nan=False)
        row=(time.time(),payload)
        db.execute("INSERT OR REPLACE INTO brief VALUES(1,?,?)",row)
        return row


def read_index(code, stamp):
    try:
        r=requests.get("https://m.stock.naver.com/api/index/"+code+"/basic",
                       headers={"User-Agent":"Mozilla/5.0"},timeout=(2,4))
        r.raise_for_status()
        d=r.json()
        when=datetime.fromisoformat(d["localTradedAt"])
        if when.tzinfo:
            when=when.astimezone(KST)
        if when.date().isoformat()!=stamp[:10] or d.get("indexCode",code)!=code:
            return None
        point=float(str(d["closePrice"]).replace(",",""))
        change=float(str(d["fluctuationsRatio"]).rstrip("%"))
        if math.isfinite(point) and point>0 and abs(change)<35:
            return [code,f"{point:,.2f} pt",change,when.strftime("%H:%M")]
    except (requests.RequestException,ValueError,TypeError,KeyError,AttributeError):
        pass
    return None


def sector_moves(df,mapping):
    """Use liquid groups, then select the turnover leader moving with each group."""
    rows=df.assign(theme=df.Code.map(mapping)).dropna(subset=["theme","ChangesRatio"])
    rows=rows.loc[rows.Amount>0].drop_duplicates("Code")
    groups=rows.groupby("theme").agg(volume=("Amount","sum"),
                                    median=("ChangesRatio","median"),n=("Code","size"))
    top=groups[groups.n>=3].nlargest(8,"volume")
    moves=[]
    for sign in (1,-1):
        ranked=top.assign(score=top["median"]*sign).sort_values("score",ascending=False,kind="stable")
        for name,row in ranked.loc[ranked.score.round(2)>0].head(2).iterrows():
            candidates=rows.loc[(rows.theme==name)&(rows.ChangesRatio.round(2)*sign>0)]
            if candidates.empty:
                continue
            stock=candidates.nlargest(1,"Amount").iloc[0]
            moves.append([str(name),round(float(row["median"]),2),str(stock.Name),
                          round(float(stock.ChangesRatio),2)])
    return moves


def sector_text(moves):
    lines=[]
    for tag,sign in [("강세",1),("약세",-1)]:
        items=[f"{name} {v:+.2f}% ({stock} {pct:+.2f}%)"
               for name,v,stock,pct in moves if v*sign>0]
        if items:
            lines.append(tag+"  "+" · ".join(items))
    if lines:
        lines.append("섹터는 등락률 중앙값, 종목은 같은 방향으로 움직인 거래대금 1위 기준입니다.")
    return "\n".join(lines)


def facts(df,stamp,source,mapping):
    with ThreadPoolExecutor(2) as pool:
        idx=list(pool.map(lambda c:read_index(c,stamp),("KOSPI","KOSDAQ")))
    if not all(idx):
        idx=[]
        for m in ("KOSPI","KOSDAQ"):
            values=df.loc[df.Market==m,"ChangesRatio"]
            if len(values):
                idx.append([m+" 표본",f"{len(values):,}종목",round(float(values.median()),2),"중앙값"])
    r=df.ChangesRatio
    concentration=""
    if len(df)>=30:
        ranked=df.sort_values("Marcap",ascending=False).ChangesRatio
        large,rest=ranked.iloc[:10].mean(),ranked.iloc[10:].mean()
        concentration=f"시총 상위 10종목 평균은 {large:+.2f}%, 나머지 종목은 {rest:+.2f}%였습니다."
    return dict(stamp=stamp[:16],source=source,indices=idx,
        breadth=[int((r>0).sum()),int((r==0).sum()),int((r<0).sum())],
        sectors=sector_moves(df,mapping),concentration=concentration)


def direction(value):
    return "상승" if value>0 else "하락" if value<0 else "보합"


def move(value):
    return f"{abs(value):.2f}% {direction(value)}" if value else "보합"


def draft(d):
    """Separate observations from possible economic transmission channels."""
    up,flat,down=d["breadth"]
    n=up+flat+down
    diff=up-down
    title="상승·하락 종목 수 같아"
    breadth="상승과 하락 종목 수가 같았습니다."
    if diff:
        side="상승" if diff>0 else "하락"
        title=f"{side} 종목이 {abs(diff):,}개 더 많아"
        breadth=f"{side} 종목이 {abs(diff):,}개 더 많았습니다."
    if flat==n:
        title="조회 종목 모두 보합"
        breadth="모두 보합입니다. 거래 시각을 확인해 주세요."
    flow=f"조회한 {n:,}종목 가운데 "+breadth
    watch="다음 시세에서 상승 종목 비중이 어떻게 달라지는지 확인할 필요가 있습니다."
    idx=d["indices"]
    if len(idx)==2 and all(row[-1]!="중앙값" for row in idx):
        a,b=[v[2] for v in idx]
        flow=f"코스피는 {move(a)}, 코스닥은 {move(b)}입니다. "+flow
        if a*b<0:
            title=f"코스피 {direction(a)} · 코스닥 {direction(b)}"
            watch=f"두 지수의 등락률 차이는 {abs(a-b):.2f}%포인트입니다. {'코스닥이' if b<0 else '코스피가'} 낙폭을 줄이면서 격차가 좁혀지는지 살펴볼 만합니다."
        elif a*b>0:
            title=f"양대 지수 동반 {direction(a)}"
            if a*diff<0:
                title+="에도 "+("하락" if diff<0 else "상승")+" 종목 우세"
        else:
            title=f"코스피 {direction(a)} · 코스닥 {direction(b)}"
    elif len(idx)==2:
        flow+=f" 종목별 등락률 중앙값은 코스피 {idx[0][2]:+.2f}%, 코스닥 {idx[1][2]:+.2f}%입니다."
    if n and not (len(idx)==2 and idx[0][-1]!="중앙값" and idx[0][2]*idx[1][2]<0):
        watch=f"조회 종목 중 상승 비중은 {100*up/n:.1f}%입니다. "+(
            "상승세가 절반 이상의 종목으로 확산되는지가 관건입니다." if up*2<n else
            "다음 조회에서도 절반 이상이 상승세를 유지하는지 살펴볼 만합니다.")
    if len(idx)==2 and all(row[-1]!="중앙값" for row in idx):
        if a>0 and diff<0:
            flow+=" 코스피 상승세가 시장 전반으로 확산되지는 않았습니다."
        elif a<0 and diff>0:
            flow+=" 코스피가 내렸지만 개별 종목은 상승한 곳이 더 많았습니다."
        elif a*b>0 and a*diff>0:
            flow+=" 두 시장의 방향과 종목별 등락 분포가 일치했습니다."
    events=d.get("events",[])
    if events:
        if any("휴장" in v[1] for v in events):
            watch="휴장 전후로 거래량이 줄면 가격 변동이 커질 수 있습니다. 재개장 전 환율과 해외 증시 변화를 함께 살펴보세요."
        else:
            watch="주요 일정 전후로 원·달러 환율과 국채금리가 같은 방향으로 움직이는지, 국내 증시로 그 영향이 이어지는지 살펴보세요."
    return [title,flow,backdrop(d),watch]


def clear_brief():
    for k in list(st.session_state.keys()):
        if k.startswith("_brief_"):
            del st.session_state[k]


def render_brief(snapshot,mapping,body):
    if not st.session_state.get("_etf_authenticated"):
        clear_brief()
        return

    def build():
        snapshot.clear()
        df,stamp,source=snapshot()
        if set(df.Market)!={"KOSPI","KOSDAQ"}:
            raise ValueError
        with ThreadPoolExecutor(2) as pool:
            extra=pool.submit(context,stamp)
            d=facts(df,stamp,source,mapping)
            d.update(extra.result())
        if d["indices"] and d["indices"][0][-1]!="중앙값":
            d["source"]+=" · 지수 네이버 금융"
        lines=draft(d)
        from brief_page import render
        render(d,lines)
        return d,lines

    try:
        with closing(connect()) as db:
            row=latest(db)
    except (OSError,sqlite3.Error):
        st.warning("시황 저장소에 연결할 수 없습니다. 잠시 후 다시 시도하세요.")
        return
    reuse=row and time.time()<row[0]+INTERVAL
    def remember_mode(mode):
        st.session_state["_brief_mode"]=mode

    st.markdown("""<style>
    .stApp .st-key-letter_action button {
        background:#FF9A45 !important;
        border:1px solid #DC650C !important;
        color:#441C04 !important;
        font-weight:750 !important;
    }
    .stApp .st-key-letter_action button :is(p,span,svg) {
        color:#441C04 !important;
        font-weight:700 !important;
    }
    .stApp .st-key-letter_action button:hover {
        background:#FF8124 !important;
        border-color:#B84800 !important;
    }
    .stApp .st-key-letter_action button:focus-visible {
        outline:3px solid #A6440D !important;
        outline-offset:2px;
    }
    </style>""",unsafe_allow_html=True)
    with st.container(key="letter_action"):
        open_brief=st.button("Market Letter 열기" if reuse else "Market Letter 생성",
                             icon=":material/description:",type="primary",key="map_brief",
                             on_click=remember_mode,args=(bool(reuse),),use_container_width=True)
    previous=bool(row and not reuse and st.button("직전 Market Letter 열기",key="map_previous"))
    if open_brief and st.session_state.pop("_brief_mode",False) and row:
        previous=True
    if open_brief or previous:
        try:
            if not previous:
                with st.spinner("공유 시황을 확인하고 있습니다…"):
                    row=shared_brief(build)
            if row[0]!=st.session_state.get("_brief_id"):
                clear_brief()
                st.session_state["_brief_id"]=row[0]
                st.session_state["_brief_local"]=json.loads(row[1])
            st.session_state["_brief_open"]=True
        except sqlite3.OperationalError:
            st.info("다른 사용자가 생성 중이거나 저장소가 사용 중입니다. 잠시 후 다시 열어 주세요.")
        except Exception:
            st.warning("새 시황을 만들지 못했습니다. 양 시장 시세와 저장소를 확인하세요.")
        else:
            st.rerun()
    if row:
        created=datetime.fromtimestamp(row[0],KST)
        next_time=datetime.fromtimestamp(row[0]+INTERVAL,KST)
        status=f"다음 생성 {next_time:%m/%d %H:%M:%S}" if reuse else "새 시황 생성 가능"
        st.caption(f"사용자 공통 · {created:%m/%d %H:%M} 생성 · {status} (KST)")
    else:
        st.caption("사용자 공통 · 1시간에 한 번 생성 · 열람과 저장은 제한 없음")
    if st.session_state.get("_brief_open") and "_brief_local" in st.session_state:
        with body:
            if st.button("Market Letter 닫기",key="map_close"):
                clear_brief()
                st.rerun()
            if row and row[0]!=st.session_state.get("_brief_id"):
                st.info("더 최근에 생성된 시황이 있습니다. 위 버튼으로 최신 자료를 열 수 있습니다.")
            show_result()


def show_result():
    from brief_page import render
    d,lines=st.session_state["_brief_local"]
    if "sectors" not in d:
        st.info("이전 양식의 자료입니다. 다음 생성부터 강세·약세 섹터와 대표 종목이 반영됩니다.")
    if d.get("missing"):
        st.caption("일정 조회 불가 · "+", ".join(d["missing"])+" · 확인한 일정만 표시합니다.")
    st.subheader("Market Letter"+" · "+d["stamp"]+" 조회")
    st.caption(d["source"]+" · 두 시장 기준 · 필터 미적용 · 편집은 내 화면에만 반영됩니다. 고객 전달 전 기준일과 문구를 확인하세요.")
    with st.expander("제목과 코멘트 편집"):
        edited=[]
        for i,(field,s) in enumerate(zip(FIELDS,lines)):
            widget=st.text_input if not i else st.text_area
            edited.append(" ".join(widget(field,value=s,key=f"_brief_line{i}").split()))
    if not all(edited) or any(len(v)>n for v,n in zip(edited,LIMITS)):
        st.warning("모든 항목을 입력하고 제목 32자, 시장 흐름 125자, 배경 155자, 관전 포인트 85자 이내로 줄여 주세요.")
        return
    try:
        png,pdf=render(d,edited)
    except (OSError,ValueError):
        st.error("한글 폰트 설치 상태 또는 문장 길이를 확인하세요.")
        return
    file="Market_Letter_"+datetime.strptime(d["stamp"],"%Y-%m-%d %H:%M").strftime("%Y%m%d_%H%M")
    a,b=st.columns(2)
    a.download_button("PDF 저장",pdf,file+".pdf","application/pdf",use_container_width=True)
    b.download_button("이미지 저장",png,file+".png","image/png",use_container_width=True)
    st.image(png,use_container_width=True)
    with st.expander("문자용 코멘트 복사"):
        sections=["Market Letter · "+d["stamp"]+" 조회",*edited[:3]]
        sectors=sector_text(d.get("sectors",[]))
        if sectors:
            sections.append(sectors)
        if d.get("events"):
            sections.append("주요 일정 (한국시간)\n"+calendar_text(d["events"]))
        sections.extend([edited[3],"자료 · "+d["source"]+(" · Yahoo Finance" if d.get("macro") else "")])
        st.code("\n\n".join(sections),language=None)
    st.divider()
