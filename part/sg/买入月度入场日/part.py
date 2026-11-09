#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261109"


def part(entry_day: int = 26):
    """
    月度买入日期策略——入场信号。

    在每月的 `entry_day` 日（默认 26 日）买入。当根 K 线的日（day of month）
    等于入场日时触发。A 股按真实交易日历，若当月无该日（如 31 日）则当月跳过。

    :param entry_day: 每月入场日（1~31，默认 26）
    :return: part instance
    """

    def calculate(self, k):
        for i in range(len(k)):
            cur = k[i].datetime
            if cur.day == entry_day:
                self._add_buy_signal(cur)

    ret = crtSG(calculate, params={"entry_day": entry_day}, name="买入月度入场日")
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
