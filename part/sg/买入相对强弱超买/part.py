#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"


def norm_band_ind(n: int, band_n: int, ref_stk: str):
    """相对强弱比在滚动 band_n 窗口内归一化到 [0,1]。

    RS = SMA(close_stock / close_benchmark, n)；
    RS_norm = (RS − LLV(RS, band_n)) / (HHV(RS, band_n) − LLV(RS, band_n))。
    基准指数 ref_stk 经 CONTEXT 锁到独立 context，再随标的 KData 轴对齐
    （指数停市/标的停牌处按前值填充）。HHV/LLV 逐根滚动，全程 indicator 表达，
    不在 Python 侧循环。返回归一化相对强弱 indicator（尚未绑 KData）。
    """
    ratio = CLOSE() / CONTEXT(CLOSE(), sm[ref_stk])
    rs = MA(ratio, n)
    lo = LLV(rs, band_n)
    hi = HHV(rs, band_n)
    return (rs - lo) / (hi - lo)


def part(n: int = 10, band_n: int = 250, buy_pct: float = 0.9,
         ref_stk: str = "sh000001"):
    """
    比较相对强度策略——入场信号（仅买入）。

    个股相对基准指数的强弱比 RS = SMA(close_stock / close_benchmark, n)，在滚动
    band_n 窗口内归一化到 [0,1]；归一化值上穿超买阈值 buy_pct 时买入（相对强弱
    进入高位区间）。基准指数通过 `ref_stk` 指定（默认 sh000001 上证指数）。

    归一化 band 相对原策略的固定阈值（BuyBand=0.9988，BTC 期货对设计）作了 A 股
    重标定：固定阈值在个股/指数比值（通常 0.001~0.66）下永不触发，归一化到窗口
    区间后阈值与量纲无关、全标的可比。

    全程用 indicator 表达，单边信号（仅买入），与出场 SG 在系统内 `alternate` 配对。

    :param n: 相对强弱比平滑 MA 周期（原 len 默认 10）
    :param band_n: 归一化窗口（HHV/LLV 回看根数）
    :param buy_pct: 超买阈值（归一化值 0~1，默认 0.9）
    :param ref_stk: 基准指数代码
    :return: part instance
    """
    nb = norm_band_ind(n, band_n, ref_stk)
    ret = SG_OneSide(nb > buy_pct, True)
    ret.name = "买入相对强弱超买"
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
