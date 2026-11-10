#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *
import math

author = "fasiondog"
version = "20261110"


def ci_ema_rsi_calculate(self: SignalBase, k: KData):
    """自适应多状态 EMA-RSI 动量 SG（有状态：出场规则取决于入场时的市场状态）。

    Pine 原文逻辑（S4-02 · Adaptive Multi-State EMA-RSI Momentum with Choppiness
    Index Filter）：
    - 趋势模式（CI < trend_threshold=38.2）：
        入场  fastEMA 上穿 slowEMA 且 RSI < rsi_overbought（70）
        出场  slowEMA 上穿 fastEMA（死叉）
    - 震荡模式（CI > range_threshold=61.8）：
        入场  RSI < rsi_oversold（30）
        出场  RSI > rsi_range_exit（40）
    - 中性区（38.2 ≤ CI ≤ 61.8）：不加仓；已持仓按入场模式（origin）的原规则判断平仓。

    入场时记录 origin（"TREND" 或 "RANGE"），出场时按来源选对应规则（有状态）。
    本函数在 Python 侧逐根扫描 KData，维护 `in_long` / `origin` 局部状态。
    A 股 long-only：原文空头分支不实现。

    Choppiness Index（用 hikyuu 内置 ATR/HHV/LLV/SUM/LOG 表达，无原生 LOG10，
    用 ln(x)/ln(n) 等价 log10(x)/log10(n)）：
        ci = 100 * ln( ΣATR(n) / (HHV(high,n) − LLV(low,n)) ) / ln(n)
    """
    ci_n          = self.get_param("ci_n")
    rsi_n         = self.get_param("rsi_n")
    fast_n        = self.get_param("fast_n")
    slow_n        = self.get_param("slow_n")
    trend_th      = self.get_param("trend_threshold")
    range_th      = self.get_param("range_threshold")
    rsi_overbought = self.get_param("rsi_overbought")
    rsi_oversold  = self.get_param("rsi_oversold")
    rsi_range_exit = self.get_param("rsi_range_exit")

    # --- Choppiness Index ---
    atr = ATR(ci_n)(k)
    hh  = HHV(HIGH(), ci_n)(k)
    ll  = LLV(LOW(),  ci_n)(k)
    rng = hh - ll
    # 防止 rng=0（长期停牌/涨跌停区间）产生除零 → 用 CVAL 兜底，仅在 rng>0 时生效
    safe_rng = IF(rng > 0, rng, CVAL(rng, 1.0e-9))
    sum_atr = SUM(atr, ci_n)(k)
    ln_ratio = LOG(safe_rng)  # ln(ΣATR / rng)（LOG 无底数即 ln）
    ci = 100.0 * ln_ratio / math.log(ci_n)

    # --- RSI / EMA ---
    rsi      = RSI(CLOSE(), rsi_n)(k)
    fast_ema = EMA(CLOSE(), fast_n)(k)
    slow_ema = EMA(CLOSE(), slow_n)(k)

    in_long = False
    origin  = ""   # "TREND" 或 "RANGE"
    prev_fast_above = False   # 上一根 fastEMA 是否在 slowEMA 上方（判金叉用）

    start = max(ci.discard, rsi.discard, fast_ema.discard, slow_ema.discard, 1)
    for i in range(start, len(k)):
        cur_fast_above = fast_ema[i] > slow_ema[i]
        is_trend = ci[i] < trend_th
        is_range = ci[i] > range_th

        if in_long:
            # --- 按入场来源选出场条件 ---
            if origin == "TREND":
                # 趋势模式：EMA 死叉平仓（原文 trend_market 且非金叉即平多）
                exit_cond = not cur_fast_above
            else:  # "RANGE"
                # 震荡模式：RSI 回升至 rsi_range_exit 上方平仓
                exit_cond = rsi[i] > rsi_range_exit
            if exit_cond:
                self._add_sell_signal(k[i].datetime)
                in_long = False
                origin  = ""
        else:
            # --- 买入条件（只在无持仓时） ---
            trend_buy = is_trend and (not prev_fast_above) and cur_fast_above \
                        and rsi[i] < rsi_overbought
            range_buy = is_range and rsi[i] < rsi_oversold
            if trend_buy:
                self._add_buy_signal(k[i].datetime)
                in_long = True
                origin  = "TREND"
            elif range_buy:
                self._add_buy_signal(k[i].datetime)
                in_long = True
                origin  = "RANGE"

        prev_fast_above = cur_fast_above


def part(ci_n: int = 14, rsi_n: int = 14, fast_n: int = 9, slow_n: int = 21,
         trend_threshold: float = 38.2, range_threshold: float = 61.8,
         rsi_overbought: float = 70.0, rsi_oversold: float = 30.0,
         rsi_range_exit: float = 40.0):
    """
    自适应多状态 EMA-RSI 动量 SG（S4-02 · Choppiness Index Filter）。

    双模式单标的策略，Choppiness Index 划分市场状态：
    - **趋势模式**（CI < 38.2）：EMA9 上穿 EMA21 且 RSI<70 买入 → EMA 死叉平仓
    - **震荡模式**（CI > 61.8）：RSI<30 买入 → RSI>40 平仓
    - 中性区（38.2 ≤ CI ≤ 61.8）：不加仓；已持仓按入场模式原规则平仓。

    出场规则取决于入场来源（有状态），用 `crtSG` 函数式实现（而非 Python 类继承，
    避免纯虚函数绑定问题），在 Python 侧逐根扫描 KData、维护 `in_long` / `origin`
    局部状态。原策略 2% 止损 / 4% 止盈通过 `st_p`/`tp_p` 透传到 SYS 层（本 SG 只出
    主信号，SL/TP 由 ST_FixedPercent / TP_MultiFactor 在 SYS 装配时挂）。

    Pine 原文：`trendingMarket = ci < 38.2`；`rangingMarket = ci > 61.8`；
    `bullishSignal = crossover(fastEMA, slowEMA) and rsi < 70`；
    `bearishSignal = crossover(slowEMA, fastEMA) and rsi > 30`（空头，不实现）；
    `close("Long") = rsi > 40`（震荡模式）。

    :param ci_n: Choppiness 指数周期（原默认 14）
    :param rsi_n: RSI 周期（原默认 14）
    :param fast_n: 快速 EMA 周期（原默认 9）
    :param slow_n: 慢速 EMA 周期（原默认 21）
    :param trend_threshold: 趋势模式阈值（CI 低于此值判趋势，原默认 38.2）
    :param range_threshold: 震荡模式阈值（CI 高于此值判震荡，原默认 61.8）
    :param rsi_overbought: 趋势模式 RSI 超买上限（原默认 70，做多过滤）
    :param rsi_oversold: 震荡模式 RSI 超卖阈值（原默认 30，做多入场）
    :param rsi_range_exit: 震荡模式 RSI 平仓阈值（原默认 40）
    :return: part instance（SignalBase）
    """
    return crtSG(ci_ema_rsi_calculate, params={
        "ci_n": ci_n, "rsi_n": rsi_n, "fast_n": fast_n, "slow_n": slow_n,
        "trend_threshold": trend_threshold, "range_threshold": range_threshold,
        "rsi_overbought": rsi_overbought, "rsi_oversold": rsi_oversold,
        "rsi_range_exit": rsi_range_exit,
    })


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
    k = stk.get_kdata(Query(Datetime(20160101)))
    sg.to = k
    print('buy signals:', len(list(sg.get_buy_signal())))
    print('sell signals:', len(list(sg.get_sell_signal())))

    import matplotlib.pyplot as plt
    plt.show()
