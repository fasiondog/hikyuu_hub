#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"


def kalman_ratio_ind(q: float, r: float, dev: float, dev_n: int, ref_stk: str):
    """卡尔曼滤波价格比 indicator（股票/基准指数）。

    ratio = close_stock / close_benchmark（基准经 CONTEXT 锁独立 context、随标的
    轴对齐）；kfilt = KALMAN(ratio, q, r) 用 hikyuu 内置 Kalman 平滑；带 =
    kfilt[1] ± dev × STDEV(kfilt, dev_n)。全部 indicator 表达，无 Python 循环。
    返回 (kfilt, upper, lower) 三元 indicator（尚未绑 KData）。
    """
    ratio = CLOSE() / CONTEXT(CLOSE(), sm[ref_stk])
    kfilt = KALMAN(ratio, q, r)
    sd = STDEV(kfilt, dev_n)
    upper = REF(kfilt, 1) + dev * sd
    lower = REF(kfilt, 1) - dev * sd
    return kfilt, upper, lower


def part(q: float = 0.01, r: float = 0.1, dev: float = 2.0, dev_n: int = 20,
         vol_n: int = 10, ref_stk: str = "sh000001"):
    """
    卡尔曼滤波均值回归策略——卖出信号（比率高估 + 放量）。

    股票/基准指数价格比经 hikyuu `KALMAN` 平滑，滤波值升破上轨（均值上 dev 倍
    标准差）视为个股被高估，且成交量大于其 EMA（放量确认）时卖出。原策略此处
    做空（strategy.short）；A 股 long-only 映射，本信号承担平多离场角色（与买入
    SG 在系统内 alternate 配对）。

    注：Pine 原文比率用 `roc(stock,1)/|roc(benchmark,1)|`，A 股 indicator 侧难以
    表达该跨品种比值，此处用标准价格比 close_stock / close_benchmark 同族映射。

    全程 indicator 表达，单边信号（仅卖出）。

    :param q: Kalman 过程噪声系数（默认 0.01）
    :param r: Kalman 观测噪声系数（默认 0.1）
    :param dev: 带宽标准差倍数（原策略 2σ，默认 2.0）
    :param dev_n: 带宽标准差窗口（默认 20）
    :param vol_n: 成交量 EMA 周期（默认 10）
    :param ref_stk: 基准指数代码
    :return: part instance
    """
    kfilt, upper, _ = kalman_ratio_ind(q, r, dev, dev_n, ref_stk)
    vol_ok = VOL() > EMA(VOL(), vol_n)
    ret = SG_OneSide((kfilt > upper) & vol_ok, False)
    ret.name = "卖出卡尔曼比率高估"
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
