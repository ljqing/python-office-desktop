# -*- coding: utf-8 -*-
"""金融计算后端（1 项）。"""
from __future__ import annotations


def t0(buy_price, sale_price, shares, w_rate=0.00025, min_rate=5.0, stamp_tax=0.001):
    """计算做 T 收益。"""
    buy_price = float(buy_price)
    sale_price = float(sale_price)
    shares = int(shares)
    w_rate = float(w_rate)
    min_rate = float(min_rate)
    stamp_tax = float(stamp_tax)

    buy_amount = buy_price * shares
    sale_amount = sale_price * shares
    buy_commission = max(buy_amount * w_rate, min_rate)
    sale_commission = max(sale_amount * w_rate, min_rate)
    stamp = sale_amount * stamp_tax
    profit = sale_amount - buy_amount - buy_commission - sale_commission - stamp

    result = (
        f"买入金额: {buy_amount:.2f} 元\n"
        f"卖出金额: {sale_amount:.2f} 元\n"
        f"买入佣金: {buy_commission:.2f} 元\n"
        f"卖出佣金: {sale_commission:.2f} 元\n"
        f"印花税:   {stamp:.2f} 元\n"
        f"------------------------\n"
        f"做T净收益: {profit:.2f} 元\n"
        f"收益率:    {profit / buy_amount * 100:.3f}%"
    )
    print(result)
    return result
