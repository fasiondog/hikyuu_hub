#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"


def part(sma_n: int = 5, run_n: int = 8):
    """
    八日反转动量策略——卖出信号（8 日上跑后首根跌破 SMA）。

    价格连续 `run_n`(8) 日收于 `sma_n`(5) 日 SMA 上方后，首根收盘价跌破 SMA
    （下穿）时卖出。 Linda Bradford Raschke 8D Run 的空头腿。

    Pine 原文此处 `strategy.entry("ES", strategy.short)` 做空（TriggerSell[1] and
    TrendUp）；A 股 long-only 映射，本信号承担平多离场角色（与买入 SG 在系统内
    `alternate` 配对）——8 日上跑后动能耗尽、跌破 SMA 即了结多头。

    注：Pine 原文做空腿的止损是 `close < SMA`（收盘回到 SMA 下方平空）；A 股
    只做多、不做空，故本 SG 直接用"跌破 SMA"作为多头离场条件。

    全程 indicator 表达，单边信号（仅卖出）。

    :param sma_n: 趋势均线周期（原 SMA 默认 5）
    :param run_n: 连续上跑天数阈值（原 8 日，默认 8）
    :return: part instance
    """
    sma = SMA(CLOSE(), sma_n)
    run_above = BARSLASTCOUNT(CLOSE() > sma)          # 连续收于 SMA 上方的根数
    trigger_prev = REF(run_above >= run_n, 1)         # 前一根处于"run_n 日上跑"状态
    break_down = CLOSE() < sma                        # 当前收盘跌破 SMA
    ret = SG_OneSide(trigger_prev & break_down, False)
    ret.name = "卖出八日反转"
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
    print('sell signals:', len(list(sg.get_sell_signal())))

    import matplotlib.pyplot as plt
    plt.show()
