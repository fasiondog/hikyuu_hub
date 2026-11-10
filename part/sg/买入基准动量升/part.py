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
    基准动量择时策略——买入信号（基准 WMA 连续上行）。

    基准指数 200 期 WMA 连续 `trend_n` 期上涨（基准趋势向上）时买入目标标的，
    赚基准趋势带动的同向收益（原策略即"基准动量决定目标品种方向"的趋势过滤）。
    基准指数通过 `ref_stk` 指定（默认 sh000001 上证指数）。

    Pine 原文用 `ta.rising(supportLine, 5)`；hikyuu 无 RISING/FALLING，用
    `UPNDAY(line, trend_n) > 0`（连续 trend_n 期上涨）等价表达。

    注：Pine 原文价源默认 hlc3，A 股取 close 简化（对长周期 WMA 趋势方向影响甚微）。

    全程 indicator 表达，单边信号（仅买入），与出场 SG 在系统内 `alternate` 配对。

    :param support_n: 基准择时 WMA 周期（原 Support Length 默认 200）
    :param trend_n: 连续上涨期数阈值（原 rising 周期默认 5）
    :param ref_stk: 基准指数代码
    :return: part instance
    """
    line = base_wma_ind(support_n, ref_stk)
    ret = SG_OneSide(UPNDAY(line, trend_n) > 0, True)
    ret.name = "买入基准动量升"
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
    print('buy signals:', len(list(sg.get_buy_signal())))

    import matplotlib.pyplot as plt
    plt.show()
