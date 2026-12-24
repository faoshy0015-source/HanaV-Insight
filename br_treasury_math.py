"""Brazil NTN-F | dirty BRL price per R$1,000. ANBIMA calendar approximation."""
from datetime import date,timedelta
from functools import lru_cache
from math import floor
from dateutil.easter import easter
from treasury_math import annual_return

YEARS=(2027,2029,2033,2035,2037)
COUPON=round(1000*(1.1**0.5-1),6)
DAY=timedelta(days=1)

@lru_cache(None)
def holidays(year):
    return {date(year,m,d) for m,d in [(1,1),(4,21),(5,1),(9,7),(10,12),
               (11,2),(11,15),(11,20),(12,25)]} | {
               easter(year)+i*DAY for i in (-48,-47,-2,60)}

def business(d):
    return d.weekday()<5 and d not in holidays(d.year)

def following(d):
    while not business(d):
        d+=DAY
    return d

@lru_cache(128)
def schedule(year,start):
    if year not in YEARS or start>=date(year,1,1):
        raise ValueError("만기 이전 결제일을 선택하세요.")
    flows=[]
    day=start
    count=0
    for y in range(start.year,year+1):
        for m in (1,7):
            due=date(y,m,1)
            if due<=start or due>date(year,1,1):
                continue
            pay=following(due)
            while day<pay:
                count+=int(business(day))
                day+=DAY
            flows.append((due,pay,count,1000 if y==year else 0))
    return tuple(flows)

def quote(year,start,rate):
    if not -10<=rate<=60:
        raise ValueError("연 금리(%)를 확인하세요.")
    return sum((COUPON+principal)/(1+rate/100)**(days/252)
               for _,_,days,principal in schedule(year,start))

def purchase(year,start,budget,price,rate,step=1000):
    if not business(start):
        raise ValueError(f"브라질 휴장일입니다. 다음 예상 영업일은 {following(start)}입니다.")
    if price<=0 or step<1000 or step%1000:
        raise ValueError("가격과 액면 거래 단위를 확인하세요.")
    units=floor((budget+1e-8)/(price*(step//1000)))*(step//1000)
    if units<10:
        raise ValueError(f"최소 액면 R$10,000입니다. 매수 예산과 거래 단위를 확인하세요. 10단위 가격 R${10*price:,.2f}")
    flows=[(due,pay,COUPON*units,principal*units)
           for due,pay,_,principal in schedule(year,start)]
    return dict(year=year,start=start,units=units,paid=units*price,price=price,
                implied=quote(year,start,rate),flows=flows)

def outcome(pos,buy_fx,coupon_fx,end_fx,*,sale=None,price=None,rate=None):
    start,units,paid=pos['start'],pos['units'],pos['paid']
    if sale is None:
        end=pos['flows'][-1][1]
        price=1000.
    else:
        if not start<sale<date(pos['year'],1,1) or not business(sale):
            raise ValueError("매수 이후, 만기 전 브라질 영업일을 선택하세요.")
        end=sale
        if (price is None)==(rate is None):
            raise ValueError("매도금리 또는 최종 매도가격을 입력하세요.")
        if price is None:
            price=quote(pos['year'],sale,rate)
    if price<=0:
        raise ValueError("매도가격을 확인하세요.")
    received=[(pay,interest) for _,pay,interest,_ in pos['flows'] if pay<=end]
    interest=sum(x[1] for x in received)
    redemption=units*price
    total=redemption+interest
    cost=paid*buy_fx
    proceeds=redemption*end_fx+interest*coupon_fx
    payments=[((d-start).days/365,v) for d,v in received+[(end,redemption)]]
    return dict(price=price,end=end,count=len(received),interest=interest,
                redemption=redemption,net=total-paid,net_krw=proceeds-cost,
                ret=total/paid-1,ret_krw=proceeds/cost-1,irr=annual_return(paid,payments),
                breakeven=(cost-interest*coupon_fx)/redemption)
