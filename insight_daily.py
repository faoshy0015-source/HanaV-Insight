"""Run once after the KRX close, on the same persistent volume as Streamlit."""

from datetime import datetime
from zoneinfo import ZoneInfo
import os
import pandas as pd
from insight_engine import build, archive


def collect_daily(day, panel=None):
    from full_flow_scan import fetch_market_panels

    if panel is None:
        panel, _, _ = fetch_market_panels(day, lookback=20)
    if pd.Timestamp(panel.date.max()).date() != day:
        raise ValueError("거래일 확인 필요")
    notes = []
    try:
        import FinanceDataReader as fdr

        meta = fdr.StockListing("KRX-DESC").set_index("Code")
        panel["sector"] = panel.code.map(meta.Sector)
    except Exception:
        notes.append("업종 미수신")
    from pykrx import stock

    for key, func, col in [
        ("per", "get_market_fundamental_by_ticker", "PER"),
        ("cap", "get_market_cap_by_ticker", "시가총액"),
    ]:
        try:
            frame = getattr(stock, func)(day.strftime("%Y%m%d"), market="ALL")
            panel[key] = panel.code.map(frame[col])
        except Exception:
            notes.append(col + " 미수신")
    try:
        pensions = []
        for market in ("KOSPI", "KOSDAQ"):
            w = stock.get_market_net_purchases_of_equities(
                day.strftime("%Y%m%d"), day.strftime("%Y%m%d"), market, "연기금"
            )
            pensions.append(w["순매수거래대금"])
        panel["pension"] = panel.code.map(pd.concat(pensions)) / 1e8
    except Exception:
        notes.append("연기금 미수신")
    return panel, notes


def main():
    now = datetime.now(ZoneInfo("Asia/Seoul"))
    if now.weekday() > 4 or now.hour < 19:
        return
    panel, notes = collect_daily(now.date())
    scores = build(panel)
    archive(panel, scores, os.getenv("INSIGHT_DB", "insight26.sqlite3"))
    print(now.date(), len(scores), notes)


if __name__ == "__main__":
    main()
