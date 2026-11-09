#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261109"


def part(hold_days: int = 4):
    """
    IBS + 周线高点策略——出场信号（以买入 SG 的信号锚定）。

    与买入 SG 同源、共享 `alternate` 的买入/卖出序列（买卖交替）。本 SG 通过
    重放买入 SG 的买入时点来锚定持仓起点，再在持仓期间于**任一**条件满足时平仓：
        1. 当日收盘价 > 前一日最高价（`close > high[1]`，日内反转确认）
        2. 距买入已过 hold_days 根（默认 4 → 第 5 个交易日收盘平仓）

    为锚定买入时点，本 SG **独立重放买入 SG 的周一低吸判定**以确定买入成交根
    （买入信号当根挂单、T+1 成交）。持仓期间于**任一**条件满足时平仓：
        1. 当日收盘价 > 前一日最高价（`close > high[1]`，日内反转确认）
        2. 距买入成交已过 hold_days 根（默认 4 → 自买入成交起第 5 个交易日收盘平仓）

    持仓起点为买入信号次根（T+1 成交）。两个 SG 组合后由 sys 的
    `alternate=True` 统一买卖交替配对。

    :param hold_days: 距买入成交的根数阈值（默认 4，对应第 5 个交易日平仓）
    :return: part instance
    """

    def calculate(self, k):
        if len(k) == 0:
            return

        def week_key(dt):
            """返回 (年, ISO 周号)，用于界定自然周；跨 ISO 周即视为新一周。"""
            py_dt = dt.datetime()
            iso = py_dt.isocalendar()
            return (iso[0], iso[1])

        def is_entry(i):
            """重现买入 SG 的周一低吸判定（ibs_th=50，与买入 SG 一致）。"""
            cur = k[i].datetime
            if cur.day_of_week() != 1:
                return False
            # 找上一自然周最后一个交易日的收盘
            cur_week = week_key(cur)
            prev_week_close = None
            last_week = None
            last_close = None
            for j in range(i - 1, -1, -1):
                dj = k[j].datetime
                wk_j = week_key(dj)
                if last_week is None:
                    last_week = wk_j
                    last_close = float(k[j].close)
                elif wk_j != last_week:
                    prev_week_close = last_close
                    break
                else:
                    last_close = float(k[j].close)
            if prev_week_close is None:
                return False
            high = float(k[i].high)
            low = float(k[i].low)
            close = float(k[i].close)
            rng = high - low
            if rng <= 0:
                return False
            ibs = (close - low) / rng * 100.0
            return close < prev_week_close and ibs < 50.0

        # entry_exec_bar：买入成交根（买入信号次根，T+1）
        entry_exec_bar = -1
        for i in range(len(k)):
            cur = k[i].datetime
            close = float(k[i].close)
            if entry_exec_bar >= 0:
                bars_held = i - entry_exec_bar  # 自买入成交根起持有的根数
                prev_high = float(k[i - 1].high) if i > 0 else None
                sell = False
                # 条件 1：收盘突破前一日最高
                if prev_high is not None and close > prev_high:
                    sell = True
                # 条件 2：距买入成交满 hold_days 根（第 hold_days+1 个交易日）
                if bars_held >= hold_days:
                    sell = True
                if sell:
                    self._add_sell_signal(cur)
                    entry_exec_bar = -1
                continue
            # 未持仓：若第 i 根出现买入信号，则成交于 i+1 根
            if is_entry(i):
                entry_exec_bar = i + 1

    ret = crtSG(calculate, params={"hold_days": hold_days}, name="卖出IBS周线持有")
    ret.set_param("alternate", False)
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
        "stock_list": ["sz000001"],
        "ktype_list": ["day"],
        "load_history_finance": False,
        "load_weight": False,
        "start_spot": False,
        "spot_worker_num": 1,
    }
    load_hikyuu(**options)

    sg = part()
    print(sg)

    stk = sm['sz000001']
    k = stk.get_kdata(Query(0))
    sg.to = k

    import matplotlib.pyplot as plt
    ax1, ax2 = create_figure(2)
    k.plot(axes=ax1)
    sg.plot(new=False, axes=ax2)
    plt.show()
