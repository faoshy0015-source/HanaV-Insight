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


def calculate(note, settlement, budget, *, price, customer_yield, lot=1000, tax=.154):
    """Customer price includes accrued interest and fees, per USD 100 or 100,000."""
    if price >= 10000:
        price /= 1000
    if not (1 <= price <= 200 and -10 <= customer_yield <= 50):
        raise ValueError("손님가격과 금리 단위를 확인하세요. 가격은 99.313 또는 99313 형식입니다.")
    _, rate, maturity = note
    if settlement >= maturity or budget <= 0 or lot <= 0:
        raise ValueError("결제일과 매수 조건을 확인하세요.")
    d, dates = maturity, []
    while d > settlement:
        dates.append(d)
        d = previous(d)
    dates.reverse()
    remaining = (dates[0]-settlement).days/(dates[0]-d).days
    c = rate/2
    accrued = c*(1-remaining)
    # Independently reconcile the supplied yield. Never reprice the customer trade.
    factor = customer_yield/200
    implied = ((100+c)/(1+factor*remaining) if len(dates)==1 else
               sum((c+100*(day==maturity))/(1+factor)**(i+remaining)
                   for i,day in enumerate(dates)))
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
    return dict(price=price, implied=implied, face=face, paid=paid, cash=max(0,budget-paid), clean=clean,
                accrued=accrued*face/100, flows=flows, gross=gross, net=net,
                tax=tax_sum, irr=irr, gain=face*(1-clean/100))
