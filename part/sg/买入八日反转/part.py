#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"


def _run_above_ind(sma_n: int):
    """价格连续收于 SMA 上方的根数（Pine `barssince(close < SMA)` 的连续段计数）。

    run_above = BARSLASTCOUNT(CLOSE >= SMA)：连续收于 SMA 之上的根数，跌回 SMA
    下方即归 0。TriggerBuy = run_above >= run_n。
    """
    sma = SMA(CLOSE(), sma_n)
    return BARSLASTCOUNT(CLOSE() >= sma)


def part(sma_n: int = 5, run_n: int = 8):
    """
    八日反转动量策略——买入信号（8 日下跑后首根收复 SMA）。

    价格连续 `run_n`(8) 日收于 `sma_n`(5) 日 SMA 下方后，首根收盘价收复 SMA
    （上穿）时买入，赌短期动能从下跑耗尽、向上反转。 Linda Bradford Raschke
    8D Run 的多头腿。

    Pine 原文：`TriggerBuy = barssince(close<SMA) >= 8`，`Buy = TriggerBuy[1] and
    TrendDown`（前一根处于"8 日下跑末端"、当前收盘上穿 SMA）。此处用
    `BARSLASTCOUNT(CLOSE<SMA)` 计连续下跑根数、`REF(..,1)` 取前一根状态、当前
    `CLOSE > SMA` 收复，全程 indicator 表达、无 Python 循环。

    A 股只做多，做多腿即买入入场；出场见卖出 SG（收盘跌破 SMA 平仓）。

    :param sma_n: 趋势均线周期（原 SMA 默认 5）
    :param run_n: 连续下跑天数阈值（原 8 日，默认 8）
    :return: part instance
    """
    sma = SMA(CLOSE(), sma_n)
    run_below = BARSLASTCOUNT(CLOSE() < sma)          # 连续收于 SMA 下方的根数
    trigger_prev = REF(run_below >= run_n, 1)         # 前一根处于"run_n 日下跑"状态
    reclaim = CLOSE() > sma                           # 当前收盘收复 SMA
    ret = SG_OneSide(trigger_prev & reclaim, True)
    ret.name = "买入八日反转"
    return ret


if __name__ == "__main__":
    # 执行 testall 命令时，会多传入一个参数，防止测试时间过长
    if len(sys.argv) > 1:
        print("ignore test")
        exit(0)

    import os
    import sys
    if sys.platform == 'win32':
        os.system('chcp 65001')

    options = {
        "stock_list": ["sz000001"],
        "ktype_list": ["day"],
        "load_history_finance": False,
        "load_weight": False,
        "start_spot": False,
    }
    load_hikyuu(**options)

    sg = part()
    print(sg)

    stk = sm['sz000001']
    k = stk.get_kdata(Query(Datetime(20180101)))
    sg.to = k
    print('buy signals:', len(list(sg.get_buy_signal())))

    import matplotlib.pyplot as plt
    plt.show()
