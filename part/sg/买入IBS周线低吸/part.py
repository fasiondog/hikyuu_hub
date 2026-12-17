#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261109"


def part(ibs_th: float = 50.0):
    """
    IBS + 周线高点策略——入场信号。

    在**周一**收盘时，若同时满足：
        1. 当日收盘价 < 上一个自然周最后一个交易日的收盘价（"上周收盘"）
        2. 当日 IBS < ibs_th（IBS=(C-L)/(H-L)*100，0~100 标度；原策略 0~1 标度阈值 0.5）
        3. 当前无持仓（由系统级 alternate 保证）
    则收盘买入。

    "上周收盘"取上一个自然周最后一个交易日（周内最后一个交易日，非字面上的
    上周五）的收盘价，A 股节假日按真实交易日历自然适配。

    :param ibs_th: IBS 入场阈值（0~100 标度，默认 50 对应原策略 0.5）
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

        # cur_week_close：当前周至今最后一个交易日的收盘
        # prev_week_close：上一周最后一个交易日的收盘（本周判定用）
        cur_week = week_key(k[0].datetime)
        cur_week_close = float(k[0].close)
        prev_week_close = None
        for i in range(1, len(k)):
            cur = k[i].datetime
            high = float(k[i].high)
            low = float(k[i].low)
            close = float(k[i].close)
            rng = high - low
            ibs = (close - low) / rng * 100.0 if rng > 0 else None
            is_monday = cur.day_of_week() == 1
            wk = week_key(cur)
            if wk != cur_week:
                # 跨周：本周开盘前一瞬，prev_week_close 即为上周最后交易日收盘
                prev_week_close = cur_week_close
                cur_week_close = close
                cur_week = wk
            else:
                cur_week_close = close
            # 判定入场：周一 + 收盘低于上周收盘 + IBS 低于阈值
            if (is_monday and prev_week_close is not None
                    and close < prev_week_close and ibs is not None
                    and ibs < ibs_th):
                self._add_buy_signal(cur)

    ret = crtSG(calculate, params={"ibs_th": ibs_th}, name="买入IBS周线低吸")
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
