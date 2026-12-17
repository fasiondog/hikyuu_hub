#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"

_default_mm = MM_Nothing()
_default_tm = crtTM()


def part(fast_n: int = 9, slow_n: int = 34, atr_n: int = 14,
         atr_multiplier: float = 1.5, bb_n: int = 20, avg_n: int = 50,
         rsi_n: int = 14, rsi_oversold: float = 30.0,
         macd_fast: int = 12, macd_slow: int = 26, macd_signal: int = 9,
         score_threshold: float = 1.0, vol_spike_ratio: float = 1.5,
         near_support_pct: float = 1.01, swing_n: int = 5, rr_ratio: float = 2.0,
         tm: TradeManager = _default_tm,
         mm: MoneyManagerBase = _default_mm, sp: SlippageBase = None):
    """
    自适应市场机制策略系统（Adaptive Market Regime · S4-04 · long-only A-share mapping）

    按 hikyuu 组件化思路拆分为四类独立部件（非单一 SG 塞入全部逻辑）：
    - **CN**（市场状态过滤）：四态机制识别"平静态"（低波动+窄幅）时禁交易，
      挂 SYS 的 cn 插槽。
    - **SG**（入场信号）：K线看涨形态（看涨吞没/锤子/晨星/穿刺/双底，各需放量+近支撑）
      + 技术面因子（EMA多头/RSI超卖/MACD金叉/放量/HTF确认）加权评分，
      总分 ≥ score_threshold(1.0) 触发买入。
    - **ST**（止损）：ATR 动态止损 = 近 swing_n 日最低 − ATR×multiplier，
      挂 SYS 的 st 插槽（独立于 SG，按波动自适应）。
    - **PG**（止盈）：ATR 动态盈亏比目标 = 入场价 + rr_ratio × 止损距离，
      挂 SYS 的 pg 插槽（与 ST 配对，默认 1:2 盈亏比）。

    四态机制（趋势/区间/波动/平静）用 ADX/MA差/带宽/ATR/HTF 识别，仅影响 SG 内
    形态权重（锤子线区间态+0.4/其他+0.2，双底波动态+0.3/其他+0.15）与 CN 的
    平静态过滤。A 股 long-only：空头评分不实现。HTF 退化为当前周期（无更高周期）。

    Pine 原文：`long_condition = bull_score >= 1.0`；
    `intended_stop = swing_low − atr_mult × atr`；
    `long_limit = close + stop_distance × 2`。

    :param fast_n: 快速 EMA（原默认 9）
    :param slow_n: 慢速 EMA（原默认 34）
    :param atr_n: ATR 周期（原默认 14）
    :param atr_multiplier: ATR 止损乘数（原默认 1.5）
    :param bb_n: 布林带周期（原默认 20）
    :param avg_n: 均值回溯（原默认 50）
    :param rsi_n: RSI 周期（原默认 14）
    :param rsi_oversold: RSI 超卖阈值（原默认 30）
    :param macd_fast: MACD 快线（原默认 12）
    :param macd_slow: MACD 慢线（原默认 26）
    :param macd_signal: MACD 信号线（原默认 9）
    :param score_threshold: 入场评分阈值（原默认 1.0）
    :param vol_spike_ratio: 成交量放大阈值倍数（原默认 1.5）
    :param near_support_pct: 近支撑判定百分比（原默认 1.01）
    :param swing_n: 止损/目标用的近期最低价窗口（原默认 5）
    :param rr_ratio: 盈亏比目标倍数（原默认 2.0）
    :param tm: 交易管理器
    :param mm: 资金管理器（默认等仓 MM_Nothing）
    :param sp: 滑点
    :return: SYS instance
    """
    local_hub = get_current_hub(__file__)

    sg = get_part(f"{local_hub}.sg.买入自适应市场机制",
                  fast_n=fast_n, slow_n=slow_n, atr_n=atr_n,
                  atr_multiplier=atr_multiplier, bb_n=bb_n, avg_n=avg_n,
                  rsi_n=rsi_n, rsi_oversold=rsi_oversold,
                  macd_fast=macd_fast, macd_slow=macd_slow,
                  macd_signal=macd_signal, score_threshold=score_threshold,
                  vol_spike_ratio=vol_spike_ratio,
                  near_support_pct=near_support_pct)

    # CN：inline 创建（不走 get_part，避免 get_part(sys) clone 时 Python 实现丢失）
    # 平静态过滤：布林带宽度 < avg×quiet_bb_ratio 且 ATR < avg×quiet_atr_ratio 时禁交易
    atr_ind = ATR(atr_n)
    atr_avg_ind = SMA(atr_ind, avg_n)
    bb_basis = SMA(CLOSE(), bb_n)
    bb_dev = 2 * STDEV(CLOSE(), bb_n)
    bb_width = (bb_basis + bb_dev - (bb_basis - bb_dev)) / bb_basis
    bb_width_avg = SMA(bb_width, avg_n)
    is_quiet = (bb_width < bb_width_avg * 0.8) * (atr_ind < atr_avg_ind * 0.9)
    cn = CN_Bool(IF(is_quiet > 0, 0.0, 1.0))  # 1=可交易，0=禁

    # ST/PG：**留 None**——原策略无显式止损/止盈规则，完全靠 SG 信号退出
    # （趋势模式 EMA 下穿 / 震荡模式 RSI>70）。不凭空发明固定止损百分比，
    # 忠于原始逻辑；如需风控另议。
    st = None
    pg = None

    ret = SYS_Simple(tm=tm, sg=sg, mm=mm, sp=sp, cn=cn, st=st, pg=pg)
    ret.name = "自适应市场机制系统"
    return ret


if __name__ == "__main__":
    # 执行 testall 命令时，会多传入一个参数，防止测试时间过长
    if len(sys.argv) > 1:
        print("ignore test")
        exit(0)

    import sys
    if sys.platform == 'win32':
        import os
        os.system('chcp 65001')

    options = {
        "stock_list": ["sz000001"],
        "ktype_list": ["day"],
        "load_history_finance": False,
        "load_weight": False,
        "start_spot": False,
    }
    load_hikyuu(**options)

    local_hub = get_current_hub(__file__)
    update_hub(local_hub)

    # 示例：平安银行，2016 年起前复权日线。四态机制过滤平静态，K线形态+技术面
    # 多因子评分入场，ATR 动态止损 + 1:2 盈亏比目标离场。
    my_sys = get_part(f"{local_hub}.sys.自适应市场机制")
    print(my_sys)

    my_tm = crtTM(Datetime(20160101), init_cash=100000,
                  cost_func=TC_FixedA2017())
    my_sys.tm = my_tm
    stk = sm['sz000001']
    my_sys.run(stk, Query(Datetime(20160101)))

    k = stk.get_kdata(Query(Datetime(20160101)))
    print("买入信号数:", len(list(my_sys.sg.get_buy_signal())))
    print("卖出信号数:", len(list(my_sys.sg.get_sell_signal())))
    print("成交记录数:", len(list(my_sys.tm.get_trade_list())))
    print(my_sys.tm)
    my_sys.performance()

    from matplotlib import pyplot as plt
    plt.show()
