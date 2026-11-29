#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *
import numpy as np

author = "fasiondog"
version = "20261110"


def _atr_goal_calculate(self):
    """初始化：预计算 ATR / swing_low 序列，供 get_goal 按时间定位。

    目标价依赖入场时的止损距离（stop_distance = price − swing_low − ATR×mult），
    故需预计算与 ST 相同的序列。
    """
    k = self.to
    atr_n = self.get_param("atr_n")
    atr_mult = self.get_param("atr_multiplier")
    swing_n = self.get_param("swing_n")
    rr_ratio = self.get_param("rr_ratio")

    atr = ATR(atr_n)(k)
    swing_low = LLV(LOW(), swing_n)(k)

    dt_idx = {k[i].datetime: i for i in range(len(k))}
    self._cache = {
        "dt_idx": dt_idx,
        "atr": atr,
        "swing_low": swing_low,
        "atr_mult": atr_mult,
        "rr_ratio": rr_ratio,
    }


def _atr_goal_get_goal(self, datetime, price):
    """多头目标价 = 当前价 + rr_ratio × 止损距离。

    stop_distance = price − (swing_low − ATR×mult)
    target = price + rr_ratio × stop_distance（默认 rr_ratio=2.0，1:2 盈亏比）
    """
    cache = self._cache
    i = cache["dt_idx"].get(datetime)
    if i is None:
        return float("nan")  # 找不到则不设目标

    atr_i = float(cache["atr"][i])
    swing = float(cache["swing_low"][i])
    stop = swing - atr_i * cache["atr_mult"]
    stop_distance = price - stop
    if stop_distance <= 0:
        return float("nan")  # 止损距离无效则不设目标

    target = price + cache["rr_ratio"] * stop_distance
    return target


def part(atr_n: int = 14, atr_multiplier: float = 1.5, swing_n: int = 5,
         rr_ratio: float = 2.0):
    """
    ATR 动态盈亏比目标 PG 部件（S4-04 · Adaptive Market Regime）。

    多头目标价 = 入场价 + rr_ratio × 止损距离，
    其中止损距离 = 入场价 − (近 swing_n 日最低价 − ATR × atr_multiplier)。

    目标价随入场时的波动率自适应：ATR 高时止损距离宽 → 目标价也更远，与止损形成
    固定盈亏比（默认 1:2）。独立于 SG 的止盈部件（挂 SYS 的 pg 插槽），与 ST_AtrDynamic
    配对使用，用 `crtPG` 函数式实现。

    Pine 原文：`stop_distance = close − intended_stop`；
    `long_limit = close + stop_distance × 2`（rrRatio=2，1:2 盈亏比）。

    :param atr_n: ATR 周期（原默认 14）
    :param atr_multiplier: ATR 止损乘数（原默认 1.5）
    :param swing_n: 近期最低价回溯窗口（原 swing_low=lowest(low,5)）
    :param rr_ratio: 盈亏比目标倍数（原 rrRatio=2.0）
    :return: ProfitGoalBase instance（挂 SYS 的 pg 插槽）
    """
    return crtPG(get_goal=_atr_goal_get_goal, calculate=_atr_goal_calculate,
                 params={"atr_n": atr_n, "atr_multiplier": atr_multiplier,
                         "swing_n": swing_n, "rr_ratio": rr_ratio},
                 name="ATR动态盈亏比目标")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        print("ignore test")
        exit(0)

    options = {
        "stock_list": ["sz000001"],
        "ktype_list": ["day"],
        "load_history_finance": False,
        "load_weight": False,
        "start_spot": False,
    }
    load_hikyuu(**options)

    pg = part()
    print(pg)

    stk = sm['sz000001']
    k = stk.get_kdata(Query(Datetime(20160101)))
    pg.to = k
    # 抽查某根的目标价（假设入场价 = 当根收盘）
    for i in [100, 500, 1000]:
        dt = k[i].datetime
        price = k[i].close
        print(f"{dt} 收盘={price:.2f} → ATR盈亏比目标价={pg.get_goal(dt, price):.2f}")
