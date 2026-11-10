#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"


def base_wma_ind(support_n: int, ref_stk: str):
    """基准指数 WMA 择时线 indicator（随标的交易日轴对齐）。

    supportLine = WMA(close_benchmark, support_n)，基准经 CONTEXT 锁独立 context、
    随标的 KData 轴对齐（停市/停牌处填前值）。返回择时线 indicator（尚未绑 KData）。
    """
    return WMA(CONTEXT(CLOSE(), sm[ref_stk]), support_n)


def part(support_n: int = 200, trend_n: int = 5, ref_stk: str = "sh000001"):
    """
    基准动量择时策略——卖出信号（基准 WMA 连续下行）。

    基准指数 200 期 WMA 连续 `trend_n` 期下跌（基准趋势转弱）时卖出目标标的。
    Pine 原文此处做空（strategy.short）；A 股 long-only 映射，本信号承担平多离场
    角色（与买入 SG 在系统内 alternate 配对）——基准趋势向下即不持有、回避下行。

    Pine 原文用 `ta.falling(supportLine, 5)`；hikyuu 无 RISING/FALLING，用
    `DOWNNDAY(line, trend_n) > 0`（连续 trend_n 期下跌）等价表达。

    注：Pine 原文价源默认 hlc3，A 股取 close 简化。

    全程 indicator 表达，单边信号（仅卖出）。

    :param support_n: 基准择时 WMA 周期（原 Support Length 默认 200）
    :param trend_n: 连续下跌期数阈值（原 falling 周期默认 5）
    :param ref_stk: 基准指数代码
    :return: part instance
    """
    line = base_wma_ind(support_n, ref_stk)
    ret = SG_OneSide(DOWNNDAY(line, trend_n) > 0, False)
    ret.name = "卖出基准动量跌"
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
        "stock_list": ["sz000001", "sh000001"],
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
