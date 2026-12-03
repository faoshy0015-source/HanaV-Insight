"""Responsive sector cards and mobile summaries; existing calculations remain authoritative."""
import html
import pandas as pd
import streamlit as st


def _sector_cards(frame, title, limit, mode):
    colors = ["#dc163b", "#d95613", "#a66b00", "#43852e", "#008878", "#6753a3"]
    icons = {"게임":"🎮", "미디어·엔터":"🎬", "전력기기":"⚡", "화장품":"💄", "통신":"📡", "반도체":"💾", "로봇":"⚙", "조선":"⚓", "바이오":"✚", "2차전지":"🔋", "지주·복합":"🏢", "자동차":"🚗", "방산":"🛡️", "은행":"🏦", "보험":"☂️", "증권":"📈", "철강":"🏭", "건설":"🏗️", "음식료":"🍽️", "인터넷":"🌐", "제약":"💊", "유통":"🛒", "화학":"🧪", "원전·에너지":"⚛️"}
    blocks = []
    for rank, (_, row) in enumerate(frame.head(limit).iterrows(), 1):
        name = str(row["업종"])
        rate = row["평균등락률"]
        count = row["종목수"]
        accent = colors[(rank-1) % len(colors)]
        sign_color = "#c8102e" if pd.notna(rate) and rate > 0 else "#1759b5" if pd.notna(rate) and rate < 0 else "#52616b"
        rate_text = f"{float(rate):+.2f}%" if pd.notna(rate) else "미확인"
        count_text = f"{int(count)}개" if pd.notna(count) else "미확인"
        icon = icons.get(name, "▥")
        blocks.append(f'<article class="hv-sector-card" style="--accent:{accent};--rate:{sign_color}"><header><span class="hv-sector-rank">{rank}</span><span>{icon}</span><b>{html.escape(name)}</b></header><div class="hv-sector-body"><small>평균 등락률</small><strong>{rate_text}</strong><div class="hv-sector-count">확인 종목 수 <b>{count_text}</b></div></div></article>')
    css = """
    .hv-sector-grid {display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:8px;margin:10px 0}
    .hv-sector-card {min-width:0;overflow:hidden;border:1px solid var(--accent);border-radius:14px;background:#fff;box-shadow:0 3px 9px #12332b12}
    .hv-sector-card header {display:flex;align-items:center;gap:6px;padding:8px 7px;background:var(--accent);color:#fff;font-size:14px;line-height:1.25}
    .hv-sector-card header b {overflow-wrap:anywhere;min-width:0}
    .hv-sector-rank {flex:none;border-radius:50%;background:#fff;color:var(--accent);width:23px;height:23px;display:grid;place-items:center;font-weight:800}
    .hv-sector-body {padding:7px 8px;text-align:center;background:linear-gradient(180deg,color-mix(in srgb,var(--accent) 8%,white),white);color:#172c38}
    .hv-sector-body small {font-size:11px;color:#52616b}
    .hv-sector-body strong {display:block;color:var(--rate);font-size:clamp(22px,6vw,34px);font-weight:850;line-height:1.4;font-variant-numeric:tabular-nums}
    .hv-sector-count {border-top:1px solid #e4e9eb;padding-top:7px;font-size:12px;color:#52616b}
    .hv-sector-count b {color:#172c38;margin-left:4px}
    .hv-sector-summary h3 {font-size:17px;color:#008878;margin-bottom:4px}
    """
    if mode != "모바일 보기":
        css += """
        .hv-sector-summary {container:hv-sector / inline-size}
        @container hv-sector (min-width:780px) {
            .hv-sector-grid {grid-template-columns:repeat(3,minmax(0,1fr))!important;gap:12px}
        }
        """
    st.markdown(f'<style>{css}</style><section class="hv-sector-summary"><h3>{html.escape(title)}</h3><div class="hv-sector-grid">{"".join(blocks)}</div><small>대표주 표본 단순평균 · 공식 업종지수 아님 · {min(limit,len(frame))}/{len(frame)}개 업종</small></section>', unsafe_allow_html=True)


def cards(frame, title, name, fields, limit=6):
    mode = st.session_state.get("_hv_view_mode", "자동 전환")
    if frame is None or frame.empty:
        return
    if name == "업종" and {"업종", "평균등락률", "종목수"}.issubset(frame.columns):
        _sector_cards(frame, title, limit, mode)
        return
    if mode == "PC 버전 보기":
        return
    def esc(value):
        return html.escape(str(value), quote=True)
    def fmt(value):
        if pd.isna(value):
            return "미확인"
        if isinstance(value, (int, float)):
            return f"{value:,.2f}".rstrip("0").rstrip(".") if isinstance(value,float) else f"{value:,}"
        return str(value)
    blocks = []
    for _, row in frame.head(limit).iterrows():
        details = "".join(
            f'<div><small>{esc(label)}</small><strong>{esc(fmt(row.get(col)))}</strong></div>'
            for col, label in fields if col in frame.columns
        )
        blocks.append(f'<article><b>{esc(row.get(name,""))}</b><div class="hv-card-fields">{details}</div></article>')
    css = """
    .hv-quick {margin:8px 0 16px}
    .hv-quick h3 {color:#008878;font-size:17px}
    .hv-quick article {border:1px solid #b8d9d1;border-radius:12px;padding:12px;margin:8px 0;background:rgba(0,136,120,.035)}
    .hv-card-fields {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:8px}
    .hv-card-fields small,.hv-card-fields strong {display:block;overflow-wrap:anywhere}
    .hv-card-fields small {opacity:.75;font-size:11px}
    .hv-card-fields strong {font-size:15px}
    """
    if mode == "자동 전환":
        css += "@media(min-width:761px){.hv-quick{display:none!important}.stElementContainer:has(.hv-quick){display:none!important}}"
    st.markdown(f'<style>{css}</style><section class="hv-quick"><h3>{esc(title)}</h3>{"".join(blocks)}<small>요약 {min(limit,len(frame))} / {len(frame)}건 · 전체 정보는 기존 상세 화면에서 확인</small></section>', unsafe_allow_html=True)
