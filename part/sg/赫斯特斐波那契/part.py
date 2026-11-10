#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *
import math
import numpy as np

author = "fasiondog"
version = "20261110"


def hurst_fib_calculate(self: SignalBase, k: KData):
    """多时间周期赫斯特指数+斐波那契回撤动态趋势 SG。

    Pine 原文逻辑（S4-03 · Multi-Timeframe Hurst + Fibonacci Retracement）：
    - **Hurst 指数**（rescaled range 近似）：
        mean  = SMA(close, hurst_len)
        dev   = close − mean
        cum   = Σdev (cumulative)
        R     = max(cum, len) − min(cum, len)
        S     = stdev(close, len)
        hurst = ln(R/S) / ln(len)     # > 0.5 趋势持续，< 0.5 均值回归
    - **斐波那契回撤**（用滚动 fib_n 日窗口高低点模拟更高周期 fibTF）：
        HH = HHV(high, fib_n)；LL = LLV(low, fib_n)
        fib_618 = LL + 0.618 × (HH − LL)     # 黄金分割回撤水平
        fib_382 = LL + 0.382 × (HH − LL)
        说明：原策略用 request.security("D") 取日线高低点（在 1h 图上是**静态水平**、
        可被上穿）。A 股日频下若用当根 H/L，收盘上穿当根区间 61.8% 极罕见、信号归零；
        故改用滚动 fib_n 日窗口高低点（内置 HHV/LLV），使水平相对价格动态变化、可被
        上穿，等价还原「更高时间周期水平」语义。
    - **入场**：
       做多：close 上穿 fib_618 且 hurst > hurst_threshold（0.5，趋势持续）
        做空：close 跌破 fib_382 且 hurst < hurst_threshold（A 股 long-only 不实现）
    - **退出**：原 Pine 无逻辑退出，纯靠 2% 止损 + 4% 止盈（1:2 盈亏比）离场，
      由 SYS 层 st（ST_FixedPercent）/pg（PG_FixedPercent）管理，SG 只发买入信号；
      持仓期间 SYS_Simple 自动忽略重复买入（pyramiding=1）。
    - A 股 long-only：原策略空头分支不实现。

    Hurst 在 Python 侧逐根算（hikyuu 无 CUMSUM，用 numpy 滚动窗口）；
    Fib 水平用滚动窗口 HH/LL（内置 HHV/LLV）。
    """
    hurst_len       = self.get_param("hurst_len")
    fib_n           = self.get_param("fib_n")
    hurst_threshold = self.get_param("hurst_threshold")
    fib_low_ratio   = self.get_param("fib_low_ratio")    # 0.382
    fib_high_ratio  = self.get_param("fib_high_ratio")   # 0.618

    c      = np.array([k[i].close for i in range(len(k))])
    hh_arr = HHV(HIGH(), fib_n)(k)   # 滚动 fib_n 日最高
    ll_arr = LLV(LOW(),  fib_n)(k)   # 滚动 fib_n 日最低

    prev_above_fib618 = False
    start = max(hurst_len, fib_n)
    for i in range(start, len(k)):
        # --- Hurst rescaled range（滚动窗口 hurst_len） ---
        window = c[i - hurst_len + 1: i + 1]
        mean   = window.mean()
        cum    = np.cumsum(window - mean)
        R      = cum.max() - cum.min()
        S      = window.std(ddof=0)   # 总体标准差（与 Pine ta.stdev 对齐）
        if S == 0 or np.isnan(S):
            hurst = float('nan')
        else:
            hurst = math.log(R / S) / math.log(hurst_len)

        # --- 斐波那契回撤（滚动 fib_n 日窗口高低点，模拟更高周期水平） ---
        HH  = hh_arr[i]
        LL  = ll_arr[i]
        rng = HH - LL
        cur_above_fib618 = c[i] > LL + fib_high_ratio * rng
        if rng > 0:
            # 做多入场：上穿 61.8% 且 Hurst > 阈值（趋势持续）
            # 原策略无逻辑退出（纯靠 2% 止损 + 4% 止盈离场），SG 只发买入信号。
            fib_618 = LL + fib_high_ratio * rng
            if (not prev_above_fib618) and cur_above_fib618 \
                    and not math.isnan(hurst) and hurst > hurst_threshold:
                self._add_buy_signal(k[i].datetime)
        prev_above_fib618 = cur_above_fib618


def part(hurst_len: int = 50, fib_n: int = 20, hurst_threshold: float = 0.5,
         fib_low_ratio: float = 0.382, fib_high_ratio: float = 0.618):
    """
    多时间周期赫斯特指数+斐波那契回撤动态趋势 SG（S4-03 · Multi-Timeframe Hurst +
    Fibonacci Retracement）。

    入场逻辑：
    - **做多**：close 上穿滚动 fib_n 日窗口的 61.8% 水平 且 Hurst > 0.5（趋势持续）
    - **做空**：close 跌破 38.2% 水平 且 Hurst < 0.5（A 股 long-only 不实现）
    - **退出**：原 Pine 无逻辑退出，纯靠 2% 止损 + 4% 止盈（1:2 盈亏比）离场（SYS 层 st/pg）

    Hurst 用 rescaled range 近似（滚动 hurst_len 窗口，Python 逐根算 numpy）；
    Fib 水平用滚动 fib_n 日窗口高低点（内置 HHV/LLV，模拟原策略 request.security("D")
    的更高周期水平）。止损止盈由 SYS 层 `ST_FixedPercent(0.02)` + `PG_FixedPercent(0.04)`
    管理（1:2 盈亏比）。持仓期间 SYS_Simple 自动忽略重复买入（pyramiding=1）。

    Pine 原文：`longCond = crossover(close, fib_618) and dailyHurst > 0.5`；
    `shortCond = crossunder(close, fib_382) and dailyHurst < 0.5`；
    `longStop = entry*(1−0.02), longTarget = entry*(1+0.04)`。

    :param hurst_len: Hurst 指数回溯周期（原默认 50）
    :param fib_n: 斐波那契高低点回溯窗口（模拟更高周期，默认 20）
    :param hurst_threshold: Hurst 趋势阈值（原默认 0.5）
    :param fib_low_ratio: 斐波那契低水位比率（原默认 0.382）
    :param fib_high_ratio: 斐波那契高水位比率（原默认 0.618）
    :return: part instance（SignalBase）
    """
    return crtSG(hurst_fib_calculate, params={
        "hurst_len": hurst_len, "fib_n": fib_n, "hurst_threshold": hurst_threshold,
        "fib_low_ratio": fib_low_ratio, "fib_high_ratio": fib_high_ratio,
        "alternate": False,  # 只发买入信号，退出靠 SYS 层 st/pg（非 SG 逻辑卖出）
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
