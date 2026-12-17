#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"


def mr_tf_mix_calculate(self: SignalBase, k: KData):
    """均值回归 + 趋势跟踪混合 SG（有状态：出场规则取决于入场模式）。

    Pine 原文逻辑（I11L · Mean Reversion & Trendfollowing）：
    - 均值回归模式（close < sma200）：RSI2 < 20 买入 → RSI2 > 80 平仓
    - 趋势跟踪模式（close > sma200）：收盘上穿 sma200 买入 → 跌破 0.95×sma200 平仓
    入场时记录 tradeOrigin（"RSI" 或 "SMA"），出场时按来源选对应规则。
    本函数在 Python 侧逐根扫描 KData，维护 `in_long`/`origin` 局部状态。
    """
    sma_n     = self.get_param("sma_n")
    rsi_n     = self.get_param("rsi_n")
    rsi_buy   = self.get_param("rsi_buy")
    rsi_close = self.get_param("rsi_close")

    sma = SMA(CLOSE(), sma_n)(k)
    rsi = RSI(CLOSE(), rsi_n)(k)
    c   = k.close

    in_long       = False
    origin        = ""   # "RSI" 或 "SMA"
    prev_above_sma = False   # 上一根是否收于 SMA 上方（判上穿上穿用）

    start = max(sma.discard, rsi.discard, 1)
    for i in range(start, len(c)):
        cur_above = c[i] >= sma[i]
        close_val = c[i]

        if in_long:
            # --- 按入场来源选出场条件 ---
            if origin == "RSI":
                exit_cond = rsi[i] > rsi_close
            else:  # "SMA"
                exit_cond = close_val < sma[i] * 0.95
            if exit_cond:
                self._add_sell_signal(k[i].datetime)
                in_long = False
                origin  = ""
        else:
            # --- 买入条件（只在无持仓时） ---
            mr_mode  = not cur_above          # 均值回归模式（收盘 < SMA）
            tf_mode  = cur_above              # 趋势跟踪模式（收盘 ≥ SMA）
            rsi_buy_sig   = mr_mode and rsi[i] < rsi_buy
            sma_cross_sig = tf_mode and (not prev_above_sma)  # 首根上穿
            if rsi_buy_sig:
                self._add_buy_signal(k[i].datetime)
                in_long = True
                origin  = "RSI"
            elif sma_cross_sig:
                self._add_buy_signal(k[i].datetime)
                in_long = True
                origin  = "SMA"

        prev_above_sma = cur_above


def part(sma_n: int = 200, rsi_n: int = 2, rsi_buy: float = 20.0,
         rsi_close: float = 80.0, mr_factor: float = 0.5, tf_factor: float = 1.0):
    """
    均值回归 + 趋势跟踪混合 SG（I11L · Mean Reversion & Trendfollowing）。

    双模式单标的策略：
    - **均值回归模式**（收盘 < 200SMA）：RSI2 < 20 买入 → RSI2 > 80 平仓
    - **趋势跟踪模式**（收盘 > 200SMA）：收盘上穿 SMA 买入 → 跌破 0.95×SMA 平仓

    出场规则取决于入场来源（有状态），用 `crtSG` 函数式实现（而非 Python 类继承，
    避免纯虚函数绑定问题），在 Python 侧逐根扫描 KData、维护 `_in_long` / `_origin`
    局部状态。仓位因子 `mr_factor`/`tf_factor` 透传但不影响信号时序（A 股 long-only
    单标的 MM_Nothing 等仓）。

    Pine 原文：`isMeanReversionMode = close < sma200`；`isTrendfollowingMode = close > sma200`；
    `isRsiBuy = rsi2 < 20`；`isRsiClose = rsi2 > 80`；`isSmaBuy = close > sma200`（上穿）；
    `isSmaClose = close < sma200 * 0.95`。原策略 `pyramiding=1`（不重复加仓），此处仅单仓。

    :param sma_n: 趋势均线周期（原 sma200 默认 200）
    :param rsi_n: RSI 周期（原 rsi2 默认 2）
    :param rsi_buy: RSI 均值回归买入阈值（原默认 20）
    :param rsi_close: RSI 均值回归平仓阈值（原默认 80）
    :param mr_factor: 均值回归模式仓位因子（透传，不影响信号时序）
    :param tf_factor: 趋势跟踪模式仓位因子（透传）
    :return: part instance（SignalBase）
    """
    return crtSG(mr_tf_mix_calculate, params={
        "sma_n": sma_n, "rsi_n": rsi_n, "rsi_buy": rsi_buy,
        "rsi_close": rsi_close, "mr_factor": mr_factor, "tf_factor": tf_factor,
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
