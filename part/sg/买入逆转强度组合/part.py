#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"


def jensen_long_ind(length: int, k_smoothing: int, d_length: int, level: float):
    """Ulf Jensen 逆转多头因子（indicator）。

    条件（Pine 原文）：`close[2] < close[1] and close > close[1]`
    （昨日跌、今日涨，V 形反转）**且** vFast > vSlow（9 日 stochastic 快线上穿慢线）
    **且** vFast > Level（快线位于 Level 之上，动能确认）。
    vFast = SMA(stoch_raw, k_smoothing)、vSlow = SMA(vFast, d_length)。
    stoch_raw = (close − LLV(low, n)) / (HHV(high, n) − LLV(low, n)) × 100。
    返回布尔 indicator（1=触发多头逆转，0=否），尚未绑 KData。
    """
    stoch_raw = (CLOSE() - LLV(LOW(), length)) / (HHV(HIGH(), length) - LLV(LOW(), length)) * 100.0
    vfast = SMA(stoch_raw, k_smoothing)
    vslow = SMA(vfast, d_length)
    reversal = (REF(CLOSE(), 1) > REF(CLOSE(), 2)) & (CLOSE() > REF(CLOSE(), 1))
    return reversal & (vfast > vslow) & (vfast > level)


def rs_norm_ind(n: int, band_n: int, ref_stk: str):
    """相对强弱比在滚动 band_n 窗口内归一化到 [0,1]（同 S3-02 sg 部件）。

    RS = SMA(close_stock / close_benchmark, n)；
    RS_norm = (RS − LLV(RS, band_n)) / (HHV(RS, band_n) − LLV(RS, band_n))。
    基准指数 ref_stk 经 CONTEXT 锁独立 context，随标的 KData 轴对齐。
    """
    ratio = CLOSE() / CONTEXT(CLOSE(), sm[ref_stk])
    rs = MA(ratio, n)
    lo = LLV(rs, band_n)
    hi = HHV(rs, band_n)
    return (rs - lo) / (hi - lo)


def part(length: int = 14, k_smoothing: int = 1, d_length: int = 3,
         level: float = 50.0, length_crs: int = 10, band_n: int = 250,
         buy_pct: float = 0.9, ref_stk: str = "sh000001"):
    """
    逆转 + 相对强度组合策略——买入信号（双因子同向确认）。

    Ulf Jensen 逆转因子（V 形反转 + stochastic 快线>慢线且>Level）与相对强弱
    因子（归一化 RS > buy_pct）**同时**给出多头信号时买入，用双因子过滤单一
    因子的噪声信号。归一化 band 见 S3-02 部件说明（原策略固定 band 0.9988 在
    A 股个股/指数比值（0.001~0.66）下永不触发，已重标定）。

    全程 indicator 表达（含 `&` 因子交集），单边信号（仅买入），与出场 SG 在
    系统内 `alternate` 配对。

    :param length: stochastic 回看窗口（原 Length 默认 14）
    :param k_smoothing: K 平滑周期（原 KSmoothing 默认 1）
    :param d_length: D 平滑周期（原 DLength 默认 3）
    :param level: stochastic 动能阈值（原 Level 默认 50）
    :param length_crs: 相对强弱比平滑 MA 周期（原 LengthCRS 默认 10）
    :param band_n: 归一化窗口（HHV/LLV 回看根数，默认 250 约一年）
    :param buy_pct: 超买阈值（归一化值 0~1，默认 0.9）
    :param ref_stk: 基准指数代码
    :return: part instance
    """
    jensen = jensen_long_ind(length, k_smoothing, d_length, level)
    rs_norm = rs_norm_ind(length_crs, band_n, ref_stk)
    ret = SG_OneSide(jensen & (rs_norm > buy_pct), True)
    ret.name = "买入逆转强度组合"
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
