"""Fixed rate US Treasury Notes. Contract dates, Actual/Actual, prices per $100."""
from calendar import monthrange
from datetime import date
from math import floor

# CUSIP, annual coupon percent, maturity.
NOTES = [
    ("912828ZE3", .625, date(2027,3,31)),
    ("91282CAL5", .375, date(2027,9,30)),
    ("91282CBB6", .625, date(2027,12,31)),
    ("91282CBJ9", .75, date(2028,1,31)),
    ("91282CCR0", 1., date(2028,7,31)),
    ("912828YB0", 1.625, date(2029,8,15)),
    ("912828ZQ6", .625, date(2030,5,15)),
    ("91282CAE1", .625, date(2030,8,15)),
]


def previous(d):
    y, m = d.year - (d.month <= 6), (d.month-7)%12 + 1
    return date(y, m, 15 if d.day == 15 else monthrange(y,m)[1])


def annual_return(cost, payments):
    # Effective annual IRR for a single outflow and positive subsequent cash flows.
    lo, hi = -0.999999, 1.
    def pv(r):
        return sum(value/(1+r)**years for years, value in payments)
    if pv(lo) < cost or pv(hi) > cost:
        return None
    for _ in range(75):
        mid = (lo+hi)/2
        if pv(mid) > cost:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def quote(note, settlement, customer_yield):
    _, rate, maturity = note
    if settlement >= maturity or not -100 < customer_yield < 100:
        raise ValueError("금리와 결제일을 확인하세요.")
    d, dates = maturity, []
    while d > settlement:
        dates.append(d)
        d = previous(d)
    dates.reverse()
    remaining = (dates[0]-settlement).days/(dates[0]-d).days
    c = rate/2
    accrued = c*(1-remaining)
    factor = customer_yield/200
    implied = ((100+c)/(1+factor*remaining) if len(dates)==1 else
               sum((c+100*(day==maturity))/(1+factor)**(i+remaining)
                   for i,day in enumerate(dates)))
    return dates, remaining, accrued, implied


def calculate(note, settlement, budget, *, price, customer_yield, lot=1000, tax=.154):
    """Customer price includes accrued interest and fees, per USD 100 or 100,000."""
    if price >= 10000:
        price /= 1000
    if not (1 <= price <= 200 and -10 <= customer_yield <= 50):
        raise ValueError("손님가격과 금리 단위를 확인하세요. 가격은 99.313 또는 99313 형식입니다.")
    _, rate, maturity = note
    if settlement >= maturity or budget <= 0 or lot <= 0:
        raise ValueError("결제일과 매수 조건을 확인하세요.")
    dates, remaining, accrued, implied = quote(note, settlement, customer_yield)
    c = rate/2
    clean = price-accrued
    per_lot = price*lot/100
    face = floor((budget+1e-9)/per_lot)*lot
    minimum = ((30000+lot-1)//lot)*lot
    if face < minimum:
        raise ValueError(f"최소 매수 액면 ${minimum:,} 기준 예산 ${per_lot*minimum/lot:,.2f} 이상이 필요합니다.")
    paid = price*face/100
    coupon = c*face/100
    flows = []
    for i, day in enumerate(dates):
        principal = face if day == maturity else 0
        taxable = coupon*(1 if i else remaining)
        flows.append((day, coupon, taxable, taxable*tax, principal))
    tax_sum = sum(f[3] for f in flows)
    gross = face + coupon*len(dates)-paid
    net = gross-tax_sum
    irr = annual_return(paid, [((day-settlement).days/365, interest+principal-t)
                               for day,interest,_,t,principal in flows])
    return dict(note=note, settlement=settlement, tax_rate=tax, price=price, implied=implied, face=face, paid=paid, cash=max(0,budget-paid), clean=clean,
                accrued=accrued*face/100, flows=flows, gross=gross, net=net,
                tax=tax_sum, irr=irr, gain=face*(1-clean/100))


def simulate_sale(position, sale, *, yield_pct=None, dirty=None):
    """Full sale after any coupon due that day. Prices include accrued interest."""
    start, note = position['settlement'], position['note']
    if not start < sale < note[2]:
        raise ValueError("매도 결제일은 매수 결제일 이후, 만기일 이전이어야 합니다.")
    if (yield_pct is None) == (dirty is None):
        raise ValueError("매도금리 또는 매도가격 중 하나를 선택하세요.")
    _, _, accrued, implied = quote(note, sale, yield_pct if yield_pct is not None else 0.)
    price = implied if dirty is None else dirty / 1000 if dirty >= 10000 else dirty
    if not accrued < price <= 300:
        raise ValueError("경과이자 포함 매도가격을 확인하세요.")
    face, paid = position['face'], position['paid']
    received = [row for row in position['flows'] if row[0] <= sale]
    coupons = sum(row[1] for row in received)
    coupon_tax = sum(row[3] for row in received)
    accrued *= face/100
    stub = max(0., accrued - (0 if received else position['accrued']))
    sale_tax = stub * position['tax_rate']
    proceeds = face*price/100 - sale_tax
    net = proceeds + coupons - coupon_tax - paid
    payments = [((d-start).days/365, c-t) for d,c,_,t,_ in received]
    payments.append(((sale-start).days/365, proceeds))
    return dict(price=price, accrued=accrued, proceeds=proceeds, coupons=coupons,
                coupon_tax=coupon_tax, sale_tax=sale_tax, net=net, count=len(received),
                irr=annual_return(paid,payments), total_return=net/paid)
