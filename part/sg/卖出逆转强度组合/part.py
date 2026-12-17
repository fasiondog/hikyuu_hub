#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"


def jensen_short_ind(length: int, k_smoothing: int, d_length: int, level: float):
    """Ulf Jensen 逆转空头因子（indicator）。

    条件（Pine 原文）：`close[2] > close[1] and close < close[1]`
    （昨日涨、今日跌，倒 V 反转）**且** vFast < vSlow（stochastic 快线下穿慢线）
    **且** vFast < Level（快线位于 Level 之下，动能转弱确认）。
    vFast = SMA(stoch_raw, k_smoothing)、vSlow = SMA(vFast, d_length)。
    返回布尔 indicator（1=触发空头逆转，0=否），尚未绑 KData。
    """
    stoch_raw = (CLOSE() - LLV(LOW(), length)) / (HHV(HIGH(), length) - LLV(LOW(), length)) * 100.0
    vfast = SMA(stoch_raw, k_smoothing)
    vslow = SMA(vfast, d_length)
    reversal = (REF(CLOSE(), 1) < REF(CLOSE(), 2)) & (CLOSE() < REF(CLOSE(), 1))
    return reversal & (vfast < vslow) & (vfast < level)


def rs_norm_ind(n: int, band_n: int, ref_stk: str):
    """相对强弱比在滚动 band_n 窗口内归一化到 [0,1]（同 S3-02 sg 部件）。"""
    ratio = CLOSE() / CONTEXT(CLOSE(), sm[ref_stk])
    rs = MA(ratio, n)
    lo = LLV(rs, band_n)
    hi = HHV(rs, band_n)
    return (rs - lo) / (hi - lo)


def part(length: int = 14, k_smoothing: int = 1, d_length: int = 3,
         level: float = 50.0, length_crs: int = 10, band_n: int = 250,
         sell_pct: float = 0.3, ref_stk: str = "sh000001"):
    """
    逆转 + 相对强度组合策略——卖出信号（双因子同向确认）。

    Ulf Jensen 逆转空头因子（倒 V 反转 + stochastic 快线<慢线且<Level）与相对
    强弱因子（归一化 RS < sell_pct）**同时**给出空头信号时卖出。原策略此处做
    空（strategy.short）；A 股映射只做多，故本卖出信号承担"离场/平多"角色
    （与买入 SG 在系统内 alternate 配对，先买入后本信号才生效）。

    全程 indicator 表达（含 `&` 因子交集），单边信号（仅卖出）。

    :param length: stochastic 回看窗口（原 Length 默认 14）
    :param k_smoothing: K 平滑周期（原 KSmoothing 默认 1）
    :param d_length: D 平滑周期（原 DLength 默认 3）
    :param level: stochastic 动能阈值（原 Level 默认 50）
    :param length_crs: 相对强弱比平滑 MA 周期（原 LengthCRS 默认 10）
    :param band_n: 归一化窗口（HHV/LLV 回看根数）
    :param sell_pct: 超卖阈值（归一化值 0~1，默认 0.3）
    :param ref_stk: 基准指数代码
    :return: part instance
    """
    jensen = jensen_short_ind(length, k_smoothing, d_length, level)
    rs_norm = rs_norm_ind(length_crs, band_n, ref_stk)
    ret = SG_OneSide(jensen & (rs_norm < sell_pct), False)
    ret.name = "卖出逆转强度组合"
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
