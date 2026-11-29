#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"


def part(atr_n: int = 14, bb_n: int = 20, avg_n: int = 50,
         quiet_bb_ratio: float = 0.8, quiet_atr_ratio: float = 0.9):
    """
    自适应市场机制 CN（"平静"态禁交易过滤）。

    四态机制（S4-04）识别出平静态（Quiet Regime）时禁交易：
    - 布林带宽度 < 平均价宽度 × quiet_bb_ratio（0.8）  **且**
    - ATR < 平均ATR × quiet_atr_ratio（0.9）

    平静态=低波动+窄幅整理，市场缺乏方向且动能不足；原 Pine 里平静态不给形态加分
    （bull_signal 不变但技术面加分条件难以同时满足），此处用 CN 硬过滤更清晰。

    BB width 计算：bb_width = (bb_upper − bb_lower) / bb_basis = 2×STDEV / SMA(C, bb_n)
    BB width 均值：SMA(bb_width, avg_n)

    :param atr_n: ATR 周期（原默认 14）
    :param bb_n: 布林带周期（原默认 20）
    :param avg_n: 均值回溯周期（原默认 50）
    :param quiet_bb_ratio: BB 宽度阈值倍数（原默认 0.8）
    :param quiet_atr_ratio: ATR 阈值倍数（原默认 0.9）
    :return: ConditionBase instance（挂 SYS 的 cn 插槽）
    """
    atr = ATR(atr_n)
    atr_avg = SMA(atr, avg_n)
    bb_basis = SMA(CLOSE(), bb_n)
    bb_dev = 2 * STDEV(CLOSE(), bb_n)
    # bb_width = (bb_upper − bb_lower) / bb_basis = 2×STDEV / SMA(C,bb_n)
    bb_width = (bb_basis + bb_dev - (bb_basis - bb_dev)) / bb_basis
    bb_width_avg = SMA(bb_width, avg_n)

    is_quiet_bb = bb_width < bb_width_avg * quiet_bb_ratio   # 1/0 indicator
    is_quiet_atr = atr < atr_avg * quiet_atr_ratio           # 1/0 indicator
    is_quiet = is_quiet_bb * is_quiet_atr                    # AND（乘法）
    # CN 有效 = NOT is_quiet → is_quiet==0 时返回 1，否则 0
    return CN_Bool(IF(is_quiet > 0, 0.0, 1.0))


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

    cn = part()
    print(cn)

    stk = sm['sz000001']
    k = stk.get_kdata(Query(Datetime(20160101)))
    cn.to = k
    valid_count = sum(1 for dt in k.get_datetime_list() if cn.is_valid(dt))
    print(f"有效交易日: {valid_count} / {len(k)} ({valid_count/len(k)*100:.1f}%)")
