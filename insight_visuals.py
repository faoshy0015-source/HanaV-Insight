"""Compact, responsive summaries derived from the visible market data."""
from html import escape
import pandas as pd
import streamlit as st

STYLE = """<style>
.mi62{container-type:inline-size;font-variant-numeric:tabular-nums;line-height:1.45}
.mi62 .tiles{display:grid;grid-template-columns:repeat(var(--n,4),minmax(0,1fr));gap:9px}
.mi62 .box{padding:14px;border-radius:14px;background:var(--bg,#f5f8fb);color:var(--ink,#172f48);min-width:0;overflow-wrap:anywhere}
.mi62 .big{display:block;font-size:21px;font-weight:780;letter-spacing:-.5px;margin:4px 0}
.mi62 .sub{font-size:12px;font-weight:550}
.mi62 .line{display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap}
.mi62 .track{height:9px;border-radius:9px;display:flex;overflow:hidden;background:#dfe7ec;margin:9px 0}
.mi62 .pill{background:#fff;padding:3px 8px;border-radius:8px;color:#203a53;font-size:12px;font-weight:700}
.mi62 .strip{border:1px solid #dee8ed;border-radius:14px;padding:14px 16px;background:#fff;color:#17364b;margin-top:9px}
.mi62 .ticker{font-weight:750;font-size:16px;line-height:1.35}
.mi62 .dial{display:grid;place-items:center;border-radius:50%;width:84px;height:84px}
.mi62 .dial b{display:grid;place-items:center;border-radius:50%;background:white;width:68px;height:68px;font-size:22px}
@container(max-width:650px){.mi62 .tiles{grid-template-columns:repeat(2,minmax(0,1fr))}.mi62 .stocks{grid-template-columns:1fr}.mi62 .box{padding:11px}.mi62 .big{font-size:18px}}
</style>"""


def render(body):
    st.markdown('<div class="mi62">'+body+'</div>', unsafe_allow_html=True)


def color(v):
    if v > 0:
        return '#056744' if v >= 3 else '#11805b' if v >= 1 else '#197659'
    if v < 0:
        return '#a12b40' if v <= -3 else '#be3b50' if v <= -1 else '#b43f55'
    return '#566c74'


def summary(y, sector):
    up, down = int((y.day > 0).sum()), int((y.day < 0).sum())
    n = len(y)
    leader = sector.iloc[0] if len(sector) else None
    cards = [
        ('상승 비율',f'{up/n:.1%}','당일 등락 기준','#dff6ec','#065e43'),
        ('동반 순매수',f'{y.dual.sum():,}개','외국인 + 기관 · 당일','#e5f1ff','#184c83'),
        ('매집 후보',f'{(y.signal=="매집 후보").sum():,}개','5일 주가 ±3% 이내','#f0eafe','#583f92'),
        ('5일 순매수 1위',escape(str(sector.index[0])) if leader is not None else '미수신',
         f'{leader.순매수억:+,.1f}억원' if leader is not None else '업종 자료 없음','#fff1d9','#87500d')]
    body = '<div class="tiles">'+''.join(
        f'<div class="box sub" style="--bg:{bg};--ink:{ink}">{title}<span class="big">{value}</span>{note}</div>'
        for title,value,note,bg,ink in cards)+'</div>'
    groups = [('▲ 상승',up,'#11805b'),('― 보합',n-up-down,'#657985'),('▼ 하락',down,'#be3b50')]
    bar = ''.join(f'<i style="background:{c};width:{k/n*100}%"></i>' for _,k,c in groups)
    legend = ''.join(f'<span style="color:{c}">{t} {k:,}</span>' for t,k,c in groups)
    render(body+f'<div class="strip"><div class="line sub">{legend}</div><div class="track">{bar}</div></div>')


def sectors(frame):
    if frame.empty:
        return
    st.caption('당일 등락률 상위·하위 업종  |  색이 진할수록 변동폭이 큽니다. 금액은 5일 합산 순매수입니다.')
    ordered = frame.sort_values('당일',ascending=False)
    shown = pd.concat([ordered.head(4),ordered.tail(4)])
    shown = shown[~shown.index.duplicated()]
    tiles = []
    for name,r in shown.iterrows():
        tiles.append(f'<div class="box sub" style="--bg:{color(r.당일)};--ink:white">{escape(str(name))}'
                     f'<span class="big">{r.당일:+.2f}%</span>{r.순매수억:+,.1f}억 · {int(r.종목수)}종목</div>')
    render('<div class="tiles">'+''.join(tiles)+'</div>')


def stocks(rows, title):
    if rows.empty:
        return
    st.caption(title+' · 5일 누적 순매수(억원)')
    cards=[]
    for code,r in rows.head(3).iterrows():
        value = r.get("수익률%",r.day)
        label = '보유 수익률' if '수익률%' in r else '당일'
        cards.append(f'<div class="box"><div class="line sub">{escape(str(code))}<span class="pill">{escape(str(r.signal))}</span></div>'
            f'<div class="ticker">{escape(str(r["name"]))}</div>'
            f'<div class="line sub"><span style="color:{color(value)}">{label} {value:+.2f}%</span><b>{r.score:.1f}점</b></div>'
            f'<div class="track"><i style="width:{r.score}%;background:#218c98"></i></div>'
            f'<div class="line sub"><span style="color:{color(r.F)}">외인 {r.F:+,.1f}</span>'
            f'<span style="color:{color(r.I)}">기관 {r.I:+,.1f}</span></div></div>')
    render('<div class="tiles stocks" style="--n:3">'+''.join(cards)+'</div>')


def risk_meter(value):
    ink = '#11805b' if value < 40 else '#b57016' if value < 70 else '#be3b50'
    render(f'<div class="strip line"><div><b>시장 위험도</b><div class="sub">100에 가까울수록 경계 · 실험 지표</div></div>'
           f'<div class="dial" style="background:conic-gradient({ink} {value}%,#e6edf2 0)"><b>{value}</b></div></div>')


def performance(raw):
    cards=[]
    for days in (1,5,20):
        x=raw.loc[raw.거래일==days,"수익률"].dropna()
        value=f'{x.mean():+.2f}%' if len(x) else '집계 대기'
        cards.append(f'<div class="box sub">{days}거래일 평균<span class="big" style="color:{color(x.mean() if len(x) else 0)}">{value}</span>관측 {len(x):,}건</div>')
    render('<div class="tiles" style="--n:3">'+''.join(cards)+'</div>')


def intro():
    guides = [
        ('01', '시장 흐름', '상승·보합·하락 비중과 업종별 강약', '#dff6ec', '#065e43'),
        ('02', '종목 발굴', '종합점수와 외국인·기관 순매수', '#e5f1ff', '#184c83'),
        ('03', '보유 점검', '보유 수익률과 주요 공시, 상담 자료', '#f0eafe', '#583f92')]
    render('<div class="tiles stocks" style="--n:3">'+''.join(
        f'<div class="box sub" style="--bg:{bg};--ink:{ink}"><span class="pill">{num}</span>'
        f'<span class="big">{title}</span>{desc}</div>'
        for num,title,desc,bg,ink in guides)+'</div>')
