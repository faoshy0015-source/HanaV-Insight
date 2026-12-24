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
    source = "네이버 금융 · 시장별 시총 상위 300개 내 주식"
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


# Display themes by stock code, not official industry classifications.
THEMES = {
    "반도체": "005930 000660 005935 402340 042700 000990 281820 036930 058470 039030 240810 403870 031980 319660 095340 030530 064760 131290 095610 357780 080220 098460 005290 084370 440110 067310 036540 131970 232140 140860 089030 420770 089970 281740 166090 183300 083450 059090 036830 092870 252990 425420 101490 053610 074600 122640 036810 490470 102710 253590 064290 089890 219130 045100 144960 399720 094170 033640 104830 101160 093520 170920 388210 079370 077360 159010 078350 039440 080580 098120 200470 033160",
    "전기전자": "009150 066570 011070 007660 353200 034220 489790 007810 066575 222800 178320 323280 043260 204270 356860 065350 171090 031330 327260 161580 290550 046890 236200 213420 036710 060720 332570 092190 089010 069510 049070 441270 190510 272290",
    "자동차": "005380 012330 000270 161390 005387 018880 005385 007340 005850 000240 204320 011210 073240 437730 125490 015750 354320",
    "금융": "032830 105560 055550 086790 000810 316140 138040 024110 006800 005830 323410 005940 071050 016360 039490 029780 377300 175330 138930 001450 088350 085620 031210 139130 003690 001720 279570 000815 00680K 003540 030190 100790 052400 060250 211050 027360 034950 204620 025770 036800 294570 041190 234340 064260 078020 035600",
    "바이오·헬스케어": "207940 068270 0126Z0 326030 128940 000100 008930 009420 302440 006280 069620 196170 000250 310210 028300 298380 226950 141080 145020 214450 087010 140410 347850 068760 237690 214150 214370 328130 950260 007390 039200 096530 195940 0009K0 290650 086450 491000 115180 468530 456160 476830 950160 458870 445680 085660 041960 358570 048410 041830 476060 086900 052020 024850 174900 475960 397030 340570 187660 078160 376900 475830 082270 494120 372320 394800 099190 336570 054950 047920 389470 340450 206650 199800 489460 215600 309710",
    "배터리": "373220 006400 003670 066970 457190 020150 450080 005070 247540 086520 078600 082920 121600 137400 222080 033790 278280 107640 091580 365340",
    "조선·해운": "329180 011200 009540 042660 010140 443060 028670 082740 439260 071970 097230 033500 460930 101930",
    "방산·우주": "012450 272210 047810 079550 064350 347700 099320 295310 368770 073490 214430 067390 488900",
    "전력·에너지": "034020 010120 298040 267260 015760 096770 010950 000500 009830 062040 001440 010060 036460 052690 103590 336260 018670 112610 051600 229640 475150 032820 083650 060370 126340 417200 033100 119850 044490 018000",
    "통신": "017670 030200 032640 010170 218410 032500 189300 050890 037460 069540 046970 138080",
    "인터넷·IT": "035420 018260 035720 307950 064400 022100 181710 023590 053800 032190 0091L0 356680 093320 0158S0 079940 263860 456010 042000 124500 030520 203650 053300 486990 136540 042510 477850 480200 298830",
    "게임·콘텐츠": "259960 352820 036570 251270 030000 462870 192080 041510 263750 035900 293490 035760 122870 253450 112040 376300 225570 101730 067160 069080 078340 095660 0039P0",
    "화장품": "278470 090430 192820 051900 161890 002790 483650 257720 241710 251970 018290 092730 439090",
    "로봇": "454910 277810 108490 058610 319400 160190 090710 466100 388720 090360 348340 056080 117730 455900 389500 0035S0 475400 471800 060280",
    "지주·상사": "028260 034730 003550 267250 000150 047050 006260 078930 000880 001040 004990 004800 005440 001120 006120 001740 003380",
    "건설·인프라": "028050 000720 047040 088980 006360 375500 294870 395400 012630 415640 300720 038500 035890",
    "운송·물류": "086280 180640 003490 020560 000120",
    "철강·소재": "005490 010130 004020 103140 001430 448900 009520",
    "화학": "051910 002380 011790 011780 011170 014680 298020 120110 003240 093370 383310 017890",
    "산업기계": "241560 267270 017800 056190 023160 014620 019210 013030",
    "소비재·유통": "033780 003230 021240 271560 012750 035250 111770 097950 026960 004170 282330 383220 089860 004370 023530 009970 139480 007070 069960 081660 006040 001800 008770 280360 007310 000080 006730 215200 121440 025980 003800 035810 136480 068930",
}
BY_CODE = {code: group for group, codes in THEMES.items() for code in codes.split()}


def won(value):
    if pd.isna(value):
        return "미확인"
    if value < 1e8:
        return f"{value / 1e4:,.0f}만원" if value else "0원"
    jo, eok = divmod(round(value / 1e8), 10000)
    return f"{jo:,}조원" if not eok else (f"{jo:,}조 " if jo else "") + f"{eok:,}억원"


def pct(value):
    return f"{value:+.2f}%" if abs(value) >= .005 else "0.00%"


def heatmap(df, field, balanced, compact):
    from html import escape
    ids, labels, parents, weights, colors, tips = [], [], [], [], [], []
    for group, rows in df.groupby("group", sort=False):
        gid = "group/" + group
        total = rows[field].sum()
        avg = (rows[field] * rows["ChangesRatio"]).sum() / total
        areas = rows[field].pow(.5 if balanced else 1).tolist()
        ids.append(gid)
        labels.append(f"{escape(group)}  {pct(avg)}")
        parents.append("")
        weights.append(sum(areas))
        colors.append(avg)
        unit = "시총" if field == "Marcap" else "거래대금"
        tips.append(f"<b>{escape(group)}</b> · {len(rows)}종목<br>{unit} 가중 등락률 {pct(avg)}<br>{unit} 합계 {won(total)}")
        for r, area in zip(rows.itertuples(), areas):
            name = escape(str(r.Name))
            ids.append("stock/" + r.Code)
            labels.append(f"<b>{name}</b><br>{pct(r.ChangesRatio)}")
            parents.append(gid)
            weights.append(area)
            colors.append(r.ChangesRatio)
            tips.append(f"<b>{name}  {pct(r.ChangesRatio)}</b><br>{r.Market} · {r.Code} · {escape(group)}"
                        f"<br>시가총액  {won(r.Marcap)}<br>거래대금  {won(r.Amount)}")
    scale = ["#0065d1", "#1458a3", "#224979", "#2b405c", "#303846",
             "#5d3541", "#8d303a", "#bc2737", "#e52436"]
    fig = go.Figure(go.Treemap(
        ids=ids, parents=parents, labels=labels, values=weights, branchvalues="total",
        textinfo="label", textposition="middle center", textfont=dict(color="white", size=20),
        customdata=tips, hovertemplate="%{customdata}<extra></extra>",
        marker=dict(colors=colors, colorscale=scale, cmin=-4, cmax=4, showscale=False,
                    line=dict(color="#0e1726", width=1)),
        root=dict(color="#0e1726"), tiling=dict(packing="squarify", pad=1),
        pathbar=dict(visible=True, textfont=dict(size=13, color="white")),
    ))
    fig.update_layout(height=460 if compact else (790 if len(df)>100 else 640),
                      margin=dict(l=0,r=0,t=0,b=0), paper_bgcolor="#0e1726",
                      font=dict(family="Pretendard, Malgun Gothic, Noto Sans CJK KR, sans-serif",color="white"),
                      hoverlabel=dict(bgcolor="#101c2d",font_color="white",font_size=14,align="left"))
    return fig


def render_market_map(prefix="map", compact=False):
    st.subheader("🗺️ Market Map · 종목 히트맵")
    a,b,c = st.columns(3)
    market = a.selectbox("시장", ["전체","KOSPI","KOSDAQ"], key=prefix+"_market")
    size = b.selectbox("면적", ["시가총액","거래대금"], key=prefix+"_size")
    limit = c.selectbox("종목 수", [50,100,200], index=0 if compact else 2, key=prefix+"_limit")
    if not compact:
        from market_brief import render_brief
        refresh, actions = st.columns([1, 2])
        brief_body = st.container()
        with actions:
            render_brief(snapshot, BY_CODE, brief_body)
    else:
        refresh = st
    if refresh.button("시세 새로고침", type="primary", icon=":material/refresh:", key=prefix+"_refresh"):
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
    df["theme"] = df["Code"].map(BY_CODE)
    if "Sector" in df:
        df["theme"] = df["theme"].fillna(df["Sector"])
    df["theme"] = df["theme"].fillna("미분류")
    left, mid, right = st.columns([1, 1.4, 1])
    grouping = left.selectbox("그룹", ["업종·테마", "시장"], key=prefix+"_group")
    focus = mid.selectbox("업종 확대", ["전체"] + sorted(df.theme.unique()), key=prefix+"_focus",
                          help="선택한 상위 종목 안에서 해당 업종만 확대합니다.")
    mode = right.selectbox("면적 비중", ["쏠림 완화", "실제 비중"], key=prefix+"_weight",
                           help="쏠림 완화는 면적 기준값의 제곱근을 사용합니다. 순위와 가중 등락률은 원래 값으로 계산합니다.")
    if focus != "전체" and focus in df.theme.values:
        df = df.loc[df.theme == focus].copy()
    df["group"] = df["theme"] if grouping == "업종·테마" else df["Market"]
    st.caption(f"{source} · {stamp[5:16]} 조회(KST) · {len(df)}종목 · 지연 가능")
    st.markdown(
        '<div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:5px;font-size:13px;margin-bottom:4px">'
        f'<b> <span style="color:#cf2338">▲ 상승 {(df.ChangesRatio>0).sum()}</span>　'
        f'보합 {(df.ChangesRatio==0).sum()}　'
        f'<span style="color:#1168c6">▼ 하락 {(df.ChangesRatio<0).sum()}</span></b>'
        '<span style="display:flex;align-items:center;gap:6px">−4% 이하'
        '<span style="width:130px;height:9px;border-radius:6px;background:linear-gradient(90deg,#0065d1,#303846,#e52436)"></span>+4% 이상</span></div>',
        unsafe_allow_html=True)
    fig = heatmap(df, field, mode == "쏠림 완화", compact)
    event=st.plotly_chart(fig,theme=None,use_container_width=True,key=prefix+"_chart",on_select="rerun",selection_mode="points",config={"displayModeBar":False})
    st.caption(f"표시 종목 기준 · 그룹 등락률은 {size} 가중평균 · 업종·테마는 자체 분류")
    codes=df["Code"].tolist()
    hit=None
    for point in event.selection.points:
        ident=str(point.get("id",""))
        if ident.startswith("stock/") and ident[6:] in codes:
            hit=ident[6:]
    names=dict(zip(df["Code"],df["Name"]))
    chosen=st.selectbox("상세 분석 종목",codes,index=codes.index(hit) if hit else 0,format_func=lambda x:f"{names.get(x, x)} ({x})",key=prefix+"_stock_"+str(hit))
    if chosen not in codes:
        chosen = codes[0]
    row=df[df["Code"]==chosen].iloc[0]
    x,y,z=st.columns(3)
    x.metric("등락률",f'{row["ChangesRatio"]:+.2f}%')
    y.metric("시가총액",won(row["Marcap"]))
    z.metric("거래대금",won(row["Amount"]))
    if st.button("Analyze 상세 분석",key=prefix+"_analyze",use_container_width=True):
        st.session_state["query"]=chosen
        st.session_state.pop("hanav_sidebar_selected_stock",None)
        st.switch_page("stock_analyze.py")

if __name__ == "__main__":
    render_market_map()
