"""Market Map with a bounded wait for KRX and a market-cap shortlist fallback."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import logging
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

log = logging.getLogger(__name__)


def normalize(frame):
    # Cast away FDR's legacy alias wrapper before checking column membership.
    df = pd.DataFrame(frame).copy()
    if "ChangesRatio" not in df:
        df = df.rename(columns={"ChagesRatio": "ChangesRatio"})
    df = df.dropna(subset=["Code", "Name"])
    df["Code"] = df["Code"].astype(str).str.zfill(6)
    df["Market"] = df["Market"].replace({"KOSDAQ GLOBAL": "KOSDAQ"})
    for col in ("Marcap", "ChangesRatio", "Amount"):
        raw = df[col].astype(str).str.replace(",", "", regex=False).str.rstrip("%")
        df[col] = pd.to_numeric(raw, errors="coerce").astype(float)
    df = df.replace([float("inf"), -float("inf")], float("nan"))
    df = df[df["Market"].isin(["KOSPI", "KOSDAQ"]) & (df["Marcap"] > 0)]
    df = df.dropna(subset=["ChangesRatio"]).drop_duplicates("Code")
    if df.empty:
        raise ValueError("no usable quotes")
    return df


def krx_listing():
    import FinanceDataReader as fdr
    return normalize(fdr.StockListing("KRX"))


@st.cache_resource
def krx_worker():
    return ThreadPoolExecutor(max_workers=1)


def naver_page(market, page):
    response = requests.get(
        f"https://m.stock.naver.com/api/stocks/marketValue/{market}",
        params={"pageSize": 100, "page": page}, timeout=(8, 9),
        headers={"User-Agent": "Mozilla/5.0", "Referer": "https://m.stock.naver.com/"},
    )
    response.raise_for_status()
    rows = response.json()["stocks"]
    return [dict(Code=r["itemCode"], Name=r["stockName"], Market=market,
                 Marcap=r["marketValue"], ChangesRatio=r["fluctuationsRatio"],
                 Amount=r.get("accumulatedTradingValue"))
            for r in rows if r.get("stockEndType") == "stock"]


def naver_listing():
    rows = []
    missing = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        jobs = {(m, p): pool.submit(naver_page, m, p)
                for m in ("KOSPI", "KOSDAQ") for p in range(1, 4)}
        for key, job in jobs.items():
            try:
                rows.extend(job.result())
            except Exception:
                log.exception("Market Map Naver page unavailable %s", key)
                missing.append(key)
    if not rows:
        raise ValueError("No Naver quotes returned")
    df = normalize(pd.DataFrame(rows))
    df["Marcap"] *= 100_000_000
    df["Amount"] *= 1_000_000
    source = "네이버 금융 · 시장별 시총 상위 300개 중 주식만 집계"
    if missing:
        source += " · 일부 시세 누락"
    return df, source


@st.cache_data(ttl=120, show_spinner=False)
def snapshot():
    task = krx_worker().submit(krx_listing)
    try:
        df = task.result(timeout=7)
        source = "FinanceDataReader KRX"
    except Exception:
        task.cancel()
        log.exception("Market Map KRX unavailable, trying Naver")
        df, source = naver_listing()
    return df, datetime.now(ZoneInfo("Asia/Seoul")).strftime("%Y-%m-%d %H:%M:%S"), source


def render_market_map(prefix="map", compact=False):
    st.subheader("🗺️ Market Map · 종목 히트맵")
    a,b,c = st.columns(3)
    market = a.selectbox("시장", ["전체","KOSPI","KOSDAQ"], key=prefix+"_market")
    size = b.selectbox("면적", ["시가총액","거래대금"], key=prefix+"_size")
    limit = c.selectbox("종목 수", [50,100,200], index=0 if compact else 2, key=prefix+"_limit")
    if st.button("시세 새로고침", key=prefix+"_refresh"):
        snapshot.clear()
    try:
        with st.spinner("시장별 시세를 불러오는 중입니다…"):
            df, stamp, source = snapshot()
    except Exception:
        log.exception("Market Map sources unavailable")
        st.warning("KRX와 네이버 금융 시세를 모두 불러오지 못했습니다. 시세 새로고침을 눌러 주세요.")
        return
    if market != "전체":
        df = df[df["Market"] == market]
    field = "Marcap" if size == "시가총액" else "Amount"
    df = df[df[field] > 0].nlargest(limit,field).copy()
    if df.empty:
        st.info("표시 가능한 종목이 없습니다.")
        return
    if source.startswith("네이버"):
        st.warning(f"KRX 조회 지연 또는 오류로 대체 시세를 표시합니다. {source}. 거래대금 순위도 이 범위에 한정됩니다.")
    st.caption(f"{source} · 조회 {stamp} KST · {len(df)}종목 · 2분 캐시 · 체결시각 및 실시간 여부 미확인")
    if "Sector" in df.columns:
        df["group"] = df["Sector"].fillna("미분류").astype(str)
    else:
        df["group"] = df["Market"]
        st.caption("업종 분류 미제공: 시장별 그룹으로 표시합니다.")
    df["group"] = df["Market"] + " · " + df["group"] if "Sector" in df.columns else df["group"]
    ids, labels, parents, values, colors, texts = [], [], [], [], [], []
    for group, rows in df.groupby("group", sort=False):
        gid = "group/" + group
        total = rows[field].sum()
        avg = (rows[field]*rows["ChangesRatio"]).sum()/total
        ids.append(gid); labels.append(group); parents.append(""); values.append(total); colors.append(avg); texts.append(f"{group} {avg:+.2f}%")
        for _, r in rows.iterrows():
            ids.append("stock/"+r["Code"]); labels.append(r["Name"]); parents.append(gid)
            values.append(r[field]); colors.append(r["ChangesRatio"]); texts.append(f'{r["Name"]}<br>{r["ChangesRatio"]:+.2f}%')
    fig = go.Figure(go.Treemap(ids=ids,labels=labels,parents=parents,values=values,branchvalues="total",
        text=texts,textinfo="text",textfont=dict(color="white",size=15),
        marker=dict(colors=colors,colorscale=[[0,"#168bea"],[.33,"#285d91"],[.5,"#343941"],[.67,"#a63d40"],[1,"#ff454d"]],cmin=-3,cmax=3,
                    line=dict(color="#171b24",width=2),showscale=True,colorbar=dict(title="등락률 %",tickvals=[-3,-2,-1,0,1,2,3])),
        tiling=dict(packing="squarify",pad=2),hovertemplate="%{label}<br>%{color:+.2f}%<br>면적 기준 %{value:,.0f}원<extra></extra>"))
    fig.update_layout(height=420 if compact else 650,margin=dict(l=0,r=0,t=5,b=0),paper_bgcolor="#171b24")
    event=st.plotly_chart(fig,use_container_width=True,key=prefix+"_chart",on_select="rerun",selection_mode="points",config={"displayModeBar":False})
    codes=df["Code"].tolist()
    hit=None
    for point in event.selection.points:
        ident=str(point.get("id",""))
        if ident.startswith("stock/") and ident[6:] in codes:
            hit=ident[6:]
    names=dict(zip(df["Code"],df["Name"]))
    chosen=st.selectbox("상세 분석 종목 (타일 클릭 또는 직접 선택)",codes,index=codes.index(hit) if hit else 0,format_func=lambda x:f"{names[x]} ({x})",key=prefix+"_stock_"+str(hit))
    row=df[df["Code"]==chosen].iloc[0]
    x,y,z=st.columns(3)
    x.metric("등락률",f'{row["ChangesRatio"]:+.2f}%')
    y.metric("시가총액",f'{row["Marcap"]/1e8:,.0f}억')
    z.metric("거래대금",f'{row["Amount"]/1e8:,.0f}억' if pd.notna(row["Amount"]) else "미확인")
    if st.button("Analyze 상세 분석",key=prefix+"_analyze",use_container_width=True):
        st.session_state["query"]=chosen
        st.session_state.pop("hanav_sidebar_selected_stock",None)
        st.switch_page("stock_analyze.py")

if __name__ == "__main__":
    render_market_map()

