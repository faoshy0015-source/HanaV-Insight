"""KRX spot gold. KRW per gram, FX in KRW per USD, XAU in USD per troy oz."""
from math import ceil
from decimal import Decimal

OZ = 31.1034768


def reference(spot, fx):
    return spot * fx / OZ


def premium(local, spot, fx):
    return (local/reference(spot,fx)-1)*100


def target(spot, fx, spread):
    return reference(spot,fx)*(1+spread/100)


def buy(budget, price, buy_fee, sell_fee):
    unit = Decimal(str(price))*(1+Decimal(str(buy_fee))/100)
    grams = int(Decimal(str(budget))//unit)
    cost = float(unit*grams)
    exit_factor = 1-sell_fee/100
    return dict(grams=grams, cost=cost, cash=budget-cost, fee=cost-price*grams,
                factor=exit_factor, breakeven=ceil(float(unit)/exit_factor/10-1e-10)*10)


def sale(pos, price):
    if not pos['grams']:
        raise ValueError("최소 1g을 살 수 있는 금액이 필요합니다.")
    gross=pos['grams']*price
    net=gross*pos['factor']
    return net, net-pos['cost'], 100*(net/pos['cost']-1)
