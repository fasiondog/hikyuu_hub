#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261109"


def part(n: int = 25):
    """
    已实现波动率代理（Realized-Volatility Proxy）

    原策略的波动闸门依赖外部隐含波动率指数（VIX），A 股无对应 ticker，
    按回测基线的等价因子替换：用标的自身近 n 日对数收益率的滚动标准差
    作为波动率序列，替代 VIX 进入波动率相对位置（volatility()）的构造。

    :param n: 滚动窗口（原隐含/历史波动率周期 25/15，此处统一取 25）
    :return: 已实现波动率代理序列
    """
    c = CLOSE()
    logret = LOG(c) - REF(LOG(c), 1)
    ret = STDEV(logret, n)
    ret.name = "已实现波动率代理"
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

    stk = sm['sz000001']
    k = stk.get_kdata(Query(-300))
    vp = part()
    x = vp(k)
    print("vol_proxy[-1]", round(x[-1], 5))

    import matplotlib.pyplot as plt
    ax1, ax2 = create_figure(2)
    k.plot(axes=ax1)
    x.plot(axes=ax2)
    plt.show()
