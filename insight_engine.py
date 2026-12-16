"""Daily cross-sectional research. No account or customer data stored."""

import sqlite3
import pandas as pd
import numpy as np


def build(panel):
    x = panel.copy()
    x["date"] = pd.to_datetime(x.date)
    dates = sorted(x.date.unique())
    if len(dates) < 21:
        raise ValueError("21거래일 이상 필요")
    x = x[x.date.isin(dates[-21:])]
    if x.duplicated(["date", "code"]).any():
        raise ValueError("종목·거래일 중복")
    fields = ["close", "turnover", "foreign_krw", "institution_krw"]

    def wide(k):
        return (
            x.pivot(index="code", columns="date", values=k)
            .sort_index(axis=1)
            .astype(float)
        )

    p, t, f, i = map(wide, fields)
    valid = (p.gt(0) & t.gt(0) & f.notna() & i.notna()).all(axis=1)
    y = x[x.date.eq(dates[-1])].set_index("code").loc[valid[valid].index].copy()
    if y.empty:
        raise ValueError("완전한 시세·수급 21일치가 없습니다.")
    p, t, f, i = [z.loc[y.index] for z in (p, t, f, i)]
    y["sector"] = y.get("sector", pd.Series(index=y.index, dtype=str)).fillna("미분류")
    y["name"] = y["name"].fillna(y.index.to_series()) if "name" in y else y.index
    y["day"] = (p.iloc[:, -1] / p.iloc[:, -2] - 1) * 100
    y["week"] = (p.iloc[:, -1] / p.iloc[:, -6] - 1) * 100
    y["ma"] = (p.iloc[:, -1] / p.iloc[:, -20:].mean(axis=1) - 1) * 100
    y["volume_ratio"] = t.iloc[:, -1] / t.iloc[:, :-1].mean(axis=1)
    for key, z in [("F", f), ("I", i)]:
        y[key] = z.iloc[:, -5:].sum(axis=1) / 1e8
        y[key + "days"] = z.iloc[:, ::-1].gt(0).cumprod(axis=1).sum(axis=1)
    y["net"] = y.F + y.I
    y["ratio"] = y.net * 1e10 / t.iloc[:, -5:].sum(axis=1)
    y["dual"] = (y.Fdays > 0) & (y.Idays > 0)
    y["signal"] = np.select(
        [
            y.week.abs().le(3) & (y.F > 0) & (y.I > 0),
            (y.week > 0) & (y.F < 0) & (y.I < 0),
            y.dual,
        ],
        ["매집 후보", "수급 이탈", "동반 매수"],
        "관찰",
    )
    y["strength"] = (
        y.groupby("sector").week.transform("mean").where(y.sector != "미분류")
    )

    def rank(z):
        return ((z.rank() - 1) / max(z.count() - 1, 1)).where(
            z.notna() & (z.count() > 1), 0.5
        )

    value = pd.to_numeric(
        y.get("per", pd.Series(index=y.index, dtype=float)), errors="coerce"
    )
    y["score"] = (
        25 * rank(y.ratio)
        + 20 * rank(y.volume_ratio)
        + 10 * rank(y.ma)
        + 10 * rank(y.week)
        + 15 * rank(y.strength)
        + 10 * rank(-value.where(value > 0))
        + 10 * ((y.Fdays + y.Idays) / 10).clip(upper=1)
    ).round(1)
    if "cap" in y:
        y["cap_pct"] = y.net * 1e10 / y.cap.where(y.cap > 0)
    return y.sort_values("score", ascending=False)


def archive(panel, scores, path="insight26.sqlite3"):
    # Freeze first observation. Store public quotes and research only.
    rows = panel.loc[panel.close > 0, ["date", "code", "close", "market"]].copy()
    rows["date"] = pd.to_datetime(rows.date).dt.strftime("%Y-%m-%d")
    day = str(scores.date.max().date())
    with sqlite3.connect(path, timeout=15) as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS prices(d TEXT,c TEXT,p REAL,m TEXT,PRIMARY KEY(d,c))"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS picks(d TEXT,c TEXT,s REAL,tag TEXT,PRIMARY KEY(d,c))"
        )
        db.executemany(
            "INSERT OR IGNORE INTO prices VALUES(?,?,?,?)",
            rows.itertuples(index=False, name=None),
        )
        if not db.execute("SELECT 1 FROM picks WHERE d=?", (day,)).fetchone():
            db.executemany(
                "INSERT INTO picks VALUES(?,?,?,?)",
                [(day, c, float(r.score), r.signal) for c, r in scores.iterrows()],
            )


def measure(path="insight26.sqlite3", threshold=75):
    with sqlite3.connect(path) as db:
        px = pd.read_sql("SELECT * FROM prices ORDER BY d", db)
        picks = pd.read_sql("SELECT * FROM picks WHERE s>=?", db, params=(threshold,))
    out = []
    for d, g in picks.groupby("d"):
        dates = px.loc[px.d >= d, "d"].unique()
        for h in [1, 5, 20]:
            if (
                len(dates) <= h
                or pd.Series(pd.to_datetime(dates[: h + 1])).diff().dt.days.gt(8).any()
            ):
                continue
            window = px[px.d.isin(dates[: h + 1])]
            a = window.pivot(index="c", columns="d", values="p").dropna()
            ret = (a.iloc[:, -1] / a.iloc[:, 0] - 1) * 100
            dd = (a / a.cummax(axis=1) - 1).min(axis=1) * 100
            bench = ret.groupby(window.drop_duplicates("c").set_index("c").m).transform(
                "mean"
            )
            for c, tag in zip(g.c, g.tag):
                out.append(
                    [
                        d,
                        c,
                        tag,
                        h,
                        ret.get(c),
                        ret.get(c, np.nan) - bench.get(c, np.nan),
                        dd.get(c),
                    ]
                )
    return pd.DataFrame(
        out, columns=["기준일", "코드", "유형", "거래일", "수익률", "초과", "MDD"]
    )
