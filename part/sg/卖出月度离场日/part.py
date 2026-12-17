#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261109"


def part(exit_day: int = 6):
    """
    月度买入日期策略——离场信号。

    在每月的 `exit_day` 日（默认 6 日）平仓。当根 K 线的日（day of month）
    等于离场日时触发。原策略离场条件为 `dayofmonth == exit_day - 1`（前一日），
    此处按台账语义取「离场日当日」；原策略默认 `useExitDay=false`（不平仓，
    持有到期末），该语义由系统级 `alternate` 控制——离场 SG 是否纳入组装。

    :param exit_day: 每月离场日（1~31，默认 6）
    :return: part instance
    """

    def calculate(self, k):
        for i in range(len(k)):
            cur = k[i].datetime
            if cur.day == exit_day:
                self._add_sell_signal(cur)

    ret = crtSG(calculate, params={"exit_day": exit_day}, name="卖出月度离场日")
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
