"""Mobile-only summaries; existing tables and calculations remain authoritative."""
import html
import pandas as pd
import streamlit as st

def cards(frame, title, name, fields, limit=6):
    mode = st.session_state.get("_hv_view_mode", "자동 전환")
    if mode == "PC 버전 보기" or frame is None or frame.empty:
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
