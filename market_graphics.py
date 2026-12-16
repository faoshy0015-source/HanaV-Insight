"""Small presentation-only panels. No remote requests or session state."""
from html import escape
from math import isfinite

import streamlit as st

CSS = """<style>
.mg264{margin:6px 0 10px;container-type:inline-size;font-variant-numeric:tabular-nums;color:#19334b;line-height:1.45}
.mg264 .mg-grid{display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));gap:9px}
.mg264 .mg-card{display:flex;justify-content:space-between;align-items:center;gap:5px;padding:14px;border-radius:14px;background:var(--bg);color:var(--fg);overflow-wrap:anywhere}
.mg264 .mg-label{font-size:12px;font-weight:650}
.mg264 .mg-num{font-size:22px;letter-spacing:-.45px;font-weight:780;margin-top:4px}
.mg264 .mg-ring{background:conic-gradient(var(--fg) var(--pct),#fff9 0);width:38px;height:38px;flex:none;border-radius:50%;display:grid;place-items:center}
.mg264 .mg-ring:after{content:"";width:28px;height:28px;background:var(--bg);border-radius:50%}
.mg264 .mg-panel{padding:14px 16px;border:1px solid #dce7ec;background:#fff;border-radius:14px}
.mg264 .mg-title{font-size:14px;font-weight:750;margin-bottom:10px}
.mg264 .mg-row{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,2fr) minmax(84px,auto);gap:10px;align-items:center;font-size:13px;margin-top:8px}
.mg264 .mg-name{overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.mg264 .mg-bar{height:10px;border-radius:6px;background:#edf2f6;overflow:hidden}
.mg264 .mg-fill{display:block;height:100%;border-radius:6px}
.mg264 .mg-value{text-align:right;font-weight:750}
.mg264 .mg-matrix{display:grid;grid-template-columns:minmax(0,1.6fr) repeat(3,minmax(0,1fr));gap:5px;align-items:center;font-size:13px;text-align:center}
.mg264 .mg-cell{padding:8px 1px;border-radius:8px;font-weight:700}
.mg264 .mg-contract{text-align:left;overflow-wrap:anywhere}
@container(max-width:650px){
.mg264 .mg-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
.mg264 .mg-card{padding:11px}
.mg264 .mg-num{font-size:19px}
.mg264 .mg-grid>.mg-card:last-child:nth-child(odd){grid-column:1/-1}
.mg264 .mg-row{grid-template-columns:minmax(0,1.6fr) minmax(0,1fr) auto;gap:6px;font-size:12px}
.mg264 .mg-panel{padding:12px 10px}
.mg264 .mg-matrix{font-size:11px;gap:3px}
}
</style>"""
COLORS = [('#e1f5ed','#086249'),('#e5f1ff','#174d8b'),
          ('#f0eafe','#60409c'),('#fff1d9','#87500d')]
BARS = ['#108467','#3075bd','#8562bf','#c68b2f','#59748f']


def number(v):
    try:
        n = float(v)
        return n if isfinite(n) else None
    except (TypeError, ValueError):
        return None


def draw(body):
    st.markdown(CSS + '<div class="mg264">' + body + '</div>', unsafe_allow_html=True)


def cards(*items):
    out = []
    for i, (label, value, *ratio) in enumerate(items):
        bg, fg = COLORS[i % len(COLORS)]
        pct = number(ratio[0]) if ratio else None
        ring = '' if pct is None else (
            f'<span aria-hidden="true" class="mg-ring" style="--pct:{min(100,max(0,pct)):.2f}%"></span>')
        out.append(f'<div class="mg-card" style="--bg:{bg};--fg:{fg}">'
                   f'<div><div class="mg-label">{escape(str(label))}</div>'
                   f'<div class="mg-num">{escape(str(value))}</div></div>{ring}</div>')
    draw(f'<div class="mg-grid" style="--n:{len(items)}">'+''.join(out)+'</div>')


def ranking(title, pairs, unit='', digits=1, limit=5, ceiling=None):
    data = [(str(k),number(v)) for k,v in pairs]
    data = sorted([(k,v) for k,v in data if v is not None and v >= 0],
                  key=lambda x:x[1], reverse=True)[:limit]
    if not data or data[0][1] == 0:
        return
    scale = ceiling or data[0][1]
    out = []
    for i, (name,v) in enumerate(data):
        label = escape(name)
        out.append(f'<div class="mg-row"><div class="mg-name" title="{label}">{i+1}. {label}</div>'
                   f'<div class="mg-bar"><i class="mg-fill" style="width:{min(100,v/scale*100):.3f}%;background:{BARS[i%5]}"></i></div>'
                   f'<div class="mg-value">{v:,.{digits}f}{escape(unit)}</div></div>')
    draw('<div class="mg-panel"><div class="mg-title">'+escape(title)+'</div>'+''.join(out)+'</div>')


def heat(v):
    n = number(v)
    if n is None:
        return '<div class="mg-cell" style="background:#edf1f4;color:#566674">—</div>'
    bg = ('#096748' if n>=1 else '#147859' if n>0 else
          '#a12b40' if n<=-1 else '#bf4056' if n<0 else '#657581')
    return f'<div class="mg-cell" style="background:{bg};color:white">{n:+.2f}%</div>'


def futures(rows):
    cells = ['<div class="mg-contract">감시 월물</div>','<div>1분</div>','<div>3분</div>','<div>5분</div>']
    for row in rows:
        live = row['상태']=='감시 중'
        name = escape(str(row['선물 월물'])) + ('' if live else ' · 대기')
        cells.append(f'<div class="mg-contract">{name}</div>')
        cells.extend(heat(row.get(f'{m}분(%)') if live else None) for m in [1,3,5])
    draw('<div class="mg-panel"><div class="mg-title">구간별 등락률 · 미확인 구간은 — 표시</div>'
         '<div class="mg-matrix">'+''.join(cells)+'</div></div>')


def scorecard(scores):
    def score(x, suffix):
        n = number(x)
        return ('미산출',None) if n is None else (f'{n:.1f}{suffix}',n)
    cards(('잠정 점수' if scores['partial'] else '종합 점수', *score(scores['total'],'점')),
          ('평가 데이터 충족률', *score(scores['coverage'],'%')))


def net_flows(frame):
    cells = ['<div class="mg-contract">최근 거래일</div>','<div>외국인</div>','<div>기관</div>','<div>합산</div>']
    for days in (5,20,60):
        if len(frame)<days:
            continue
        cells.append(f'<div class="mg-contract">{days}일</div>')
        values = [number(frame[k].tail(days).sum(min_count=days)) for k in ('외국인','기관')]
        values.append(sum(values) if None not in values else None)
        for n in values:
            bg,fg = ('#edf1f4','#536677') if n is None or n==0 else (
                ('#dcf5ea','#086249') if n>0 else ('#fce5e9','#9d293d'))
            label = '—' if n is None else f'{n:+,.1f}'
            cells.append(f'<div class="mg-cell" style="background:{bg};color:{fg};overflow-wrap:anywhere">{label}</div>')
    if len(cells)>4:
        draw('<div class="mg-panel"><div class="mg-title">기간별 순매수 · 억원</div>'
             '<div class="mg-matrix">'+''.join(cells)+'</div></div>')
