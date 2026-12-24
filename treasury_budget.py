"""Shared formatted purchase budget for the two Treasury pages."""
import re
import streamlit as st


def parse_amount(raw):
    text = raw.strip()
    if not re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)", text):
        return None
    digits = text.replace(",", "")
    if len(digits) > 16:
        return None
    value = int(digits)
    return value if 1 <= value <= 2**53-1 else None


def _format_amount(key, change=0):
    value = parse_amount(st.session_state[key])
    if value is not None:
        st.session_state[key] = f"{max(1, min(2**53-1, value+change)):,}"


def budget_input(column, currency, prefix):
    key = f"{prefix}_formatted_{currency}"
    default, step = (100_000_000, 1_000_000) if currency == "KRW" else (100_000, 1_000)
    if key not in st.session_state:
        st.session_state[key] = f"{default:,}"
    with column.container(key="bond_budget_controls"):
        st.markdown("""<style>
        .st-key-bond_budget_controls [data-testid="stHorizontalBlock"] {
            flex-wrap:nowrap!important;gap:4px!important;align-items:flex-end!important}
        .st-key-bond_budget_controls [data-testid="stColumn"] {
            min-width:0!important;flex:1 1 auto!important}
        .st-key-bond_budget_controls [data-testid="stColumn"]:not(:first-child) {
            flex:0 0 34px!important;width:34px!important}
        .st-key-bond_budget_controls button {padding:0!important;min-width:0!important}
        </style>""", unsafe_allow_html=True)
        field, minus, plus = st.columns([6,1,1],vertical_alignment="bottom")
        raw = field.text_input(f"매수 예산 ({currency})",key=key,
                               on_change=_format_amount,args=(key,))
        value = parse_amount(raw)
        for col, sign, delta in [(minus,"−",-step),(plus,"+",step)]:
            col.button(sign,key=key+sign,help=f"{sign}{step:,} {currency}",
                       on_click=_format_amount,args=(key,delta),
                       disabled=value is None,use_container_width=True)
    if value is None:
        column.error("1 이상의 정수를 입력하세요. 예: 100,000")
        st.stop()
    return value
