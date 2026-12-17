#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261109"


def part(entry_month: int = 10):
    """
    季节反转跨期策略——入场信号。

    在入场月（默认 10 月）的**首个交易日**买入。当根 K 线的 (year, month)
    与前一根不同即为当月首个交易日，且当月等于入场月时触发。

    原策略入场条件为「无持仓 且 当前月==入场月」，无持仓由系统级
    `alternate`（买卖交替）保证，故本部件只负责「入场月首日」这一日历事件。

    :param entry_month: 入场月（1~12，默认 10）
    :return: part instance
    """

    def calculate(self, k):
        if len(k) == 0:
            return
        prev = k[0].datetime
        for i in range(1, len(k)):
            cur = k[i].datetime
            first_day = (cur.year, cur.month) != (prev.year, prev.month)
            if first_day and cur.month == entry_month:
                self._add_buy_signal(cur)
            prev = cur

    ret = crtSG(calculate, params={"entry_month": entry_month},
                name="买入季节入场月")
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
