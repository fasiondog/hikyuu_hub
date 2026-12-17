#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *
import numpy as np

author = "fasiondog"
version = "20261110"


def _atr_stop_calculate(self):
    """初始化：预计算 ATR / swing_low 序列并缓存，供 get_price 按时间定位。

    在系统绑定 KData 后调用一次（self.to 已可用），把按 datetime 查询所需的
    ATR、近 5 日最低价预计算好存到 self._cache，避免每次 get_price 重算。
    """
    k = self.to
    atr_n = self.get_param("atr_n")
    atr_mult = self.get_param("atr_multiplier")
    swing_n = self.get_param("swing_n")

    atr = ATR(atr_n)(k)
    swing_low = LLV(LOW(), swing_n)(k)

    # 建立 datetime -> index 映射，get_price 里 O(1) 定位
    dt_idx = {k[i].datetime: i for i in range(len(k))}
    self._cache = {
        "dt_idx": dt_idx,
        "atr": atr,
        "swing_low": swing_low,
        "atr_mult": atr_mult,
    }


def _atr_stop_get_price(self, datetime, price):
    """多头止损价 = 近 swing_n 日最低价 − ATR × atr_multiplier。

    距离随波动放大/收缩（ATR 高时止损更宽），符合原策略 ATR 动态止损意图。
    """
    cache = self._cache
    i = cache["dt_idx"].get(datetime)
    if i is None:
        return 0.0  # 找不到则不设止损
    atr_i = float(cache["atr"][i])
    swing = float(cache["swing_low"][i])
    stop = swing - atr_i * cache["atr_mult"]
    # 止损价必须低于计划买入价，否则无效（返回 0 视为不设止损）
    if stop >= price:
        return 0.0
    return stop


def part(atr_n: int = 14, atr_multiplier: float = 1.5, swing_n: int = 5):
    """
    ATR 动态止损 ST 部件（S4-04 · Adaptive Market Regime）。

    多头止损价 = 近 swing_n(5) 日最低价 − ATR(atr_n) × atr_multiplier。

    这是独立于 SG 的止损部件（挂 SYS 的 st 插槽）：SG 只发买入信号，止损离场由本
    部件按波动率动态计算——ATR 高（波动大）时止损距离更宽、ATR 低时更窄，符合原策略
    "止损随波动自适应"的设计。用 `crtST` 函数式实现（而非类继承），与 hikyuu 组件化
    风格一致。

    Pine 原文：`intended_stop = swing_low − atr_multiplier × atr_val`；
    `strategy.exit(stop=intended_stop)`。

    :param atr_n: ATR 周期（原默认 14）
    :param atr_multiplier: ATR 止损乘数（原默认 1.5）
    :param swing_n: 近期最低价回溯窗口（原 swing_low=lowest(low,5)）
    :return: StoplossBase instance（挂 SYS 的 st 插槽）
    """
    return crtST(get_price=_atr_stop_get_price, calculate=_atr_stop_calculate,
                 params={"atr_n": atr_n, "atr_multiplier": atr_multiplier,
                         "swing_n": swing_n},
                 name="ATR动态止损")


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

    st = part()
    print(st)

    stk = sm['sz000001']
    k = stk.get_kdata(Query(Datetime(20160101)))
    st.to = k
    # 抽查某根的止损价（假设计划买入价 = 当根收盘）
    for i in [100, 500, 1000]:
        dt = k[i].datetime
        price = k[i].close
        print(f"{dt} 收盘={price:.2f} → ATR止损价={st.get_price(dt, price):.2f}")
