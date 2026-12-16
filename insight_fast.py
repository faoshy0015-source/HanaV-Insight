"""Cache only public daily data. No Streamlit calls on worker threads."""
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
from functools import lru_cache

import pandas as pd
from full_flow_scan import (MARKETS, ScanDataError, _krx_retry_call,
                            assemble_daily_snapshot, discover_sessions)

FLOWS = {"외국인": "foreign", "기관합계": "institution"}
_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="insight-krx")
_gate = Lock()
_last = 0.0


def paced(fn):
    global _last
    with _gate:
        wait = _last + 0.2 - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _last = time.monotonic()
    return fn()


@lru_cache(maxsize=96)
def snapshot(stock, day, market, epoch):
    stamp = day.strftime("%Y%m%d")

    def request(label, fn):
        return _krx_retry_call(lambda: paced(fn), market=market, day=day, dataset=label)

    prices = request("시세", lambda: stock.get_market_ohlcv_by_ticker(stamp, market=market))
    flows = {
        who: request(who, lambda who=who: stock.get_market_net_purchases_of_equities(
            stamp, stamp, market, who))
        for who in FLOWS
    }
    panel, audit = assemble_daily_snapshot(day, market, prices, flows, investors=FLOWS)
    if not audit["aligned_tickers"]:
        raise ScanDataError("유효한 수급 자료 없음")
    return panel


def history(stock, day, progress=None):
    dates = discover_sessions(stock, day, history_sessions=21)
    # Revalidate weekly, staggered by trading date to avoid a full cache flush.
    epoch = int((time.time() - 9 * 3600) // 86400)
    jobs = {}
    panels = {}
    def submit(d, market):
        jobs[_pool.submit(snapshot, stock, d, market, (epoch - d.toordinal()) // 7)] = (d,market)
    todo = iter((d,m) for d in reversed(dates) for m in MARKETS)
    for _ in range(2):
        submit(*next(todo))
    total = len(dates)*len(MARKETS)
    try:
        while jobs:
            job = next(as_completed(jobs))
            key = jobs.pop(job)
            panels[key] = job.result()
            if progress:
                progress(len(panels), total, f"{key[0]:%m/%d} {key[1]}")
            item = next(todo, None)
            if item:
                submit(*item)
    finally:
        for job in jobs:
            job.cancel()
    return pd.concat([panels[k] for k in sorted(panels)], ignore_index=True)


_results = {}
_collect_lock = Lock()


def cached_panel(stock, day, progress, enrich):
    # Keep UI calls outside Streamlit cache replay. Coalesce concurrent sessions.
    with _collect_lock:
        key = (stock, day)
        if key in _results:
            created, result = _results[key]
            if time.monotonic() - created < 21600:
                return result
        panel = history(stock, day, progress)
        progress(42, 42, "업종·PER·시가총액 확인")
        result = enrich(day, panel=panel)
        if len(_results) >= 3:
            _results.pop(next(iter(_results)))
        _results[key] = (time.monotonic(), result)
        return result
