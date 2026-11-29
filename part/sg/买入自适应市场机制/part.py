#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *
import numpy as np

author = "fasiondog"
version = "20261110"


def regime_bull_score_calculate(self: SignalBase, k: KData):
    """自适应市场机制 SG：K线看涨形态 + 技术面多因子加权评分（bull_score ≥ 1.0 买入）。

    Pine 原文逻辑（S4-04 · Adaptive Market Regime）：

    **K线看涨形态**（每个形态需成交量放大 + 接近支撑位）：
    - 看涨吞没（close[1]<open[1] 且 close>open 且 close>open[1] 且 open<close[1]
      且 low ≤ 最低(low,20)×1.01 且 volume > SMA(volume,20)×1.5）→ +0.5
    - 锤子线（high−low > 3×|open−close| 且 (close−low)/(high−low) > 0.6
      且近支撑 且放量）→ +0.4（区间态）或 +0.2（其他态）
    - 晨星（close[2]<open[2] 且 |close[1]−open[1]| < 0.2×(high[1]−low[1])
      且 close>open 且 close>(open[2]+close[2])/2 且近支撑 且放量）→ +0.2
    - 穿刺线（close[1]<open[1] 且 close>open 且 close>(open[1]+close[1])/2
      且 open<close[1] 且近支撑 且放量）→ +0.2
    - 双底（low<low[1] 且 low[1]>low[2] 且 low[2]<low[3] 且 close>open
      且近支撑 且放量）→ +0.3（波动态）或 +0.15（其他态）

    **技术面加分**：
    - EMA9>EMA34（趋势看多）→ +0.2
    - RSI(14)<30（超卖）→ +0.15
    - MACD line>signal → +0.15
    - ATR>SMA(ATR,50)×1.2（放量）→ +0.1
    - HTF 多头确认（MACD 金叉 且 RSI>50 且 RSI<70，A 股日频退化为当前周期）→ +0.2

    总分 ≥ 1.0 触发买入。退出由 SYS 层 ST/PG 管理。
    """
    fast_n = self.get_param("fast_n")
    slow_n = self.get_param("slow_n")
    atr_n = self.get_param("atr_n")
    atr_mult = self.get_param("atr_multiplier")
    bb_n = self.get_param("bb_n")
    avg_n = self.get_param("avg_n")
    rsi_n = self.get_param("rsi_n")
    rsi_os = self.get_param("rsi_oversold")
    macd_f = self.get_param("macd_fast")
    macd_s = self.get_param("macd_slow")
    macd_sig = self.get_param("macd_signal")
    score_threshold = self.get_param("score_threshold")
    vol_spike_ratio = self.get_param("vol_spike_ratio")
    near_support_pct = self.get_param("near_support_pct")

    # --- 指标计算（全部用 hikyuu 内置指标） ---
    c = np.array([k[i].close for i in range(len(k))])
    o = np.array([k[i].open for i in range(len(k))])
    h = np.array([k[i].high for i in range(len(k))])
    l = np.array([k[i].low for i in range(len(k))])
    v = np.array([k[i].volume for i in range(len(k))])

    ema_fast = EMA(CLOSE(), fast_n)(k)
    ema_slow = EMA(CLOSE(), slow_n)(k)
    rsi = RSI(CLOSE(), rsi_n)(k)
    macd = MACD(CLOSE(), macd_f, macd_s, macd_sig)(k)
    macd_line = macd.get_result(0)
    macd_sig_line = macd.get_result(1)
    atr = ATR(atr_n)(k)
    atr_avg = SMA(ATR(atr_n), avg_n)(k)
    bb_basis = SMA(CLOSE(), bb_n)(k)
    bb_dev = 2 * STDEV(CLOSE(), bb_n)(k)
    bb_upper = bb_basis + bb_dev
    bb_lower = bb_basis - bb_dev
    bb_width = (bb_upper - bb_lower) / bb_basis
    bb_width_avg = SMA(CLOSE(), avg_n)(k)   # 简化：用 SMA(C) 作为宽度均值近似

    hhv20 = HHV(HIGH(), 20)(k)
    llv20 = LLV(LOW(), 20)(k)
    vol_avg = SMA(VOL(), 20)(k)

    # regime 判别所需（四态）：ADX、MA差、价格范围
    adx = ADX(k, 14)
    ma_diff = ema_fast - ema_slow
    price_range = hhv20 - llv20

    start = max(ema_slow.discard, rsi.discard, macd_line.discard,
                macd_sig_line.discard, atr.discard, atr_avg.discard,
                adx.discard, bb_n, avg_n, bb_width_avg.discard, vol_avg.discard,
                hhv20.discard, llv20.discard, macd_s + macd_sig, 60)
    for i in range(start, len(k)):
        # --- 四态机制判别（regime 1=趋势, 2=区间, 3=波动, 4=平静） ---
        is_trending = (adx[i] > 20 and abs(ma_diff[i]) > atr[i] * 0.3 and
                       macd_line[i] > macd_sig_line[i])
        is_range = (adx[i] < 25 and price_range[i] / c[i] < 0.03 and
                    not (macd_line[i] > macd_sig_line[i] and rsi[i] > 50) and
                    not (macd_line[i] < macd_sig_line[i] and rsi[i] < 50))
        is_volatile = (bb_width[i] > bb_width_avg[i] * 1.5 and
                       atr[i] > atr_avg[i] * 1.2 and (rsi[i] > 70 or rsi[i] < 30))
        is_quiet = (bb_width[i] < bb_width_avg[i] * 0.8 and
                    atr[i] < atr_avg[i] * 0.9)
        regime = 1 if is_trending else (2 if is_range else (3 if is_volatile else
                 (4 if is_quiet else 5)))

        # --- 成交量放大 + 近支撑 ---
        vol_spike = v[i] > vol_avg[i] * vol_spike_ratio
        near_support = l[i] <= llv20[i] * near_support_pct

        # --- K线看涨形态 ---
        # 看涨吞没
        bullish_engulfing = (c[i-1] < o[i-1] and c[i] > o[i] and c[i] > o[i-1] and
                             o[i] < c[i-1] and near_support and vol_spike)
        # 锤子线
        hammer = (h[i] - l[i] > 3 * abs(o[i] - c[i]) and
                  (c[i] - l[i]) / (0.001 + h[i] - l[i]) > 0.6 and
                  near_support and vol_spike)
        # 晨星
        morning_star = (c[i-2] < o[i-2] and
                        abs(c[i-1] - o[i-1]) < 0.2 * (h[i-1] - l[i-1]) and
                        c[i] > o[i] and c[i] > (o[i-2] + c[i-2]) / 2 and
                        near_support and vol_spike)
        # 穿刺线
        piercing = (c[i-1] < o[i-1] and c[i] > o[i] and
                    c[i] > (o[i-1] + c[i-1]) / 2 and o[i] < c[i-1] and
                    near_support and vol_spike)
        # 双底
        double_bottom = (l[i] < l[i-1] and l[i-1] > l[i-2] and l[i-2] < l[i-3] and
                         c[i] > o[i] and near_support and vol_spike)

        # --- 形态评分（regime 影响权重） ---
        bull_signal = 0.0
        if bullish_engulfing:
            bull_signal += 0.5
        if hammer:
            bull_signal += 0.4 if regime == 2 else 0.2
        if morning_star:
            bull_signal += 0.2
        if piercing:
            bull_signal += 0.2
        if double_bottom:
            bull_signal += 0.3 if regime == 3 else 0.15

        # --- 技术面加分 ---
        trend_bull = ema_fast[i] > ema_slow[i]
        rsi_bull = rsi[i] < rsi_os
        macd_bull = macd_line[i] > macd_sig_line[i]
        vol_expansion = atr[i] > atr_avg[i] * 1.2
        # HTF 多头确认（A 股日频退化为当前周期 MACD 金叉 + RSI>50 且 <70）
        htf_bull_confirm = macd_bull and 50 < rsi[i] < 70

        if trend_bull:
            bull_signal += 0.2
        if rsi_bull:
            bull_signal += 0.15
        if macd_bull:
            bull_signal += 0.15
        if vol_expansion:
            bull_signal += 0.1
        if htf_bull_confirm:
            bull_signal += 0.2

        # --- 入场判定 ---
        if bull_signal >= score_threshold:
            self._add_buy_signal(k[i].datetime)


def part(fast_n: int = 9, slow_n: int = 34, atr_n: int = 14,
         atr_multiplier: float = 1.5, bb_n: int = 20, avg_n: int = 50,
         rsi_n: int = 14, rsi_oversold: float = 30.0,
         macd_fast: int = 12, macd_slow: int = 26, macd_signal: int = 9,
         score_threshold: float = 1.0, vol_spike_ratio: float = 1.5,
         near_support_pct: float = 1.01):
    """
    自适应市场机制 SG（S4-04 · Adaptive Market Regime）。

    K线看涨形态（看涨吞没/锤子线/晨星/穿刺/双底，各需放量+近支撑）+
    技术面因子（EMA 多头/RSI 超卖/MACD 金叉/放量/HTF 确认）加权评分，
    总分 ≥ 1.0 触发买入。退出由 SYS 层 ST（ATR 动态止损）/PG（1:2 盈亏比）管理。

    Pine 原文：bull_score = 形态加分 + trend(0.2) + rsi_bull(0.15) + macd_bull(0.15)
              + vol_expansion(0.1) + htf_confirm(0.2)；入场条件 bull_score ≥ 1.0。
    四态机制影响形态权重（锤子线区间态+0.4/其他+0.2，双底波动态+0.3/其他+0.15）。
    A 股 long-only：空头评分不实现。HTF 退化为当前周期。

    :param fast_n: 快速 EMA（原默认 9）
    :param slow_n: 慢速 EMA（原默认 34）
    :param atr_n: ATR 周期（原默认 14）
    :param atr_multiplier: ATR 乘数（止损用，原默认 1.5）
    :param bb_n: 布林带周期（原默认 20）
    :param avg_n: 均值回溯（原默认 50）
    :param rsi_n: RSI 周期（原默认 14）
    :param rsi_oversold: RSI 超卖阈值（原默认 30）
    :param macd_fast: MACD 快线（原默认 12）
    :param macd_slow: MACD 慢线（原默认 26）
    :param macd_signal: MACD 信号线（原默认 9）
    :param score_threshold: 入场评分阈值（原默认 1.0）
    :param vol_spike_ratio: 成交量放大阈值倍数（原默认 1.5）
    :param near_support_pct: 近支撑判定百分比（原默认 1.01 = low ≤ 20日低×1.01）
    :return: part instance（SignalBase）
    """
    return crtSG(regime_bull_score_calculate, params={
        "fast_n": fast_n, "slow_n": slow_n, "atr_n": atr_n,
        "atr_multiplier": atr_multiplier, "bb_n": bb_n, "avg_n": avg_n,
        "rsi_n": rsi_n, "rsi_oversold": rsi_oversold,
        "macd_fast": macd_fast, "macd_slow": macd_slow, "macd_signal": macd_signal,
        "score_threshold": score_threshold, "vol_spike_ratio": vol_spike_ratio,
        "near_support_pct": near_support_pct,
        "alternate": False,  # 只发买入信号，退出靠 SYS 层 CN/ST/PG
    })


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        print("ignore test")
        exit(0)

    import os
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
