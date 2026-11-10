#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *
from hikyuu import StoplossBase

author = "fasiondog"
version = "20261110"


class TP_FixedPercent(StoplossBase):
    """固定百分比止盈组件（Take Profit · Fixed Percent）。

    hikyuu 内置 `ST_FixedPercent` 只做止损（价格跌破买入价 ×(1−p)），没有对应的
    固定百分比**止盈**组件。本类按 hikyuu 的独立止盈插槽（SYS 的 `tp` 参数，接受
    `StoplossBase`）实现：当价格涨到买入价 ×(1+p) 时止盈离场。

    `_get_price(datetime, price)` 返回**计划买入价上方的止盈触发价**；系统在建仓时
    调用该 hook 计算止盈价位，持仓期间价格触及该价位即触发卖出。空头方向
    `_get_short_price` 对称返回买入价下方止盈价位（A 股 long-only 不触发）。

    :param float p: 止盈百分比 (0,1]，默认 0.04=4%
    """

    def __init__(self, p: float = 0.04):
        super().__init__("TP_FixedPercent")
        self.set_param("p", p)

    def _clone(self):
        return TP_FixedPercent(self.get_param("p"))

    def _get_price(self, datetime, price):
        # 多头止盈：计划买入价上方 p 处触发
        return price * (1 + self.get_param("p"))

    def _get_short_price(self, datetime, price):
        # 空头止盈：计划卖出价下方 p 处触发
        return price * (1 - self.get_param("p"))


def part(p: float = 0.04):
    """
    固定百分比止盈组件。

    :param p: 止盈百分比 (0,1]，默认 0.04=4%
    :return: StoplossBase instance（挂到 SYS 的 tp 插槽）
    """
    return TP_FixedPercent(p)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        print("ignore test")
        exit(0)

    options = {
        "stock_list": ["sz000001"],
        "ktype_list": ["day"],
        "load_history_finance": False,
        "load_weight": False,
        "start_spot": False,
    }
    load_hikyuu(**options)

    tp = part(0.04)
    print(tp)
    print("买入价 100 对应止盈价:", tp.get_price(Datetime(20200101), 100.0))
