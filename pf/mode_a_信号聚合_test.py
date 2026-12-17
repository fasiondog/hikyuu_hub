#!/usr/bin/env python
# -*- coding:utf-8 -*-
"""
PF Mode A（Signal Aggregation，信号聚合）混合测试

将 RSI均值回归 与 IBS均值回归 两个 SYS 的信号聚合到同一个 PF 中运行。
该模式下每个子 SYS 不做配额分配，PF 直接汇总子 SYS 的买卖指令，
适合验证“多个单标的 SYS 信号叠加”的整体表现。

依赖 hikyuu_hub 中已创建的：
    - sys/RSI均值回归
    - sys/IBS均值回归
"""

import os
import sys

from hikyuu import (load_hikyuu, get_stock, get_part, get_current_hub, update_hub,
                    crtTM, Query, Datetime, TC_FixedA2017,
                    PF_ModeA, AF_EqualWeight, SE_Fixed)


def build_pf(tm, stk_list, ref_stk=None):
    """
    构造 Mode A 混合 PF

    :param TradeManager tm: 账户管理实例
    :param list stk_list: 需要混合测试的标的列表（同一组标的被两个 SYS 同时覆盖）
    :param Stock ref_stk: 绩效参考标的，默认沪深300
    :return: MultiSystem (Mode A)
    """
    local_hub = get_current_hub(__file__)
    update_hub(local_hub)

    sys_rsi = get_part(f"{local_hub}.sys.RSI均值回归")
    sys_ibs = get_part(f"{local_hub}.sys.IBS均值回归")

    se = SE_Fixed()
    # 同一组标的分别挂上两个 SYS，由 PF 在同一账户下聚合信号
    se.add_stock_list(stk_list, sys_rsi)
    se.add_stock_list(stk_list, sys_ibs)

    if ref_stk is None:
        ref_stk = get_stock("sh000300")

    af = AF_EqualWeight()
    pf = PF_ModeA(tm=tm, se=se, af=af, adjust_cycle=1)
    pf.set_param("ref_stk", ref_stk)
    pf.name = "ModeA_信号聚合_RSI_IBS"
    return pf


def main():
    if sys.platform == 'win32':
        os.system('chcp 65001')

    # 按需精简加载，加速启动；如需全市场请自行放宽 stock_list
    options = {
        "stock_list": ["sz000001", "sz000002", "sh600000", "sh600036",
                       "sh601318", "sz002465", "sh600519"],
        "ktype_list": ["day"],
        "load_history_finance": False,
        "load_weight": True,
        "start_spot": False,
        "spot_worker_num": 1,
    }
    load_hikyuu(**options)

    stk_list = [get_stock(code) for code in options["stock_list"]]

    start_date = Datetime(20180101)
    tm = crtTM(start_date, init_cash=1000000, cost_func=TC_FixedA2017())
    pf = build_pf(tm, stk_list)
    print(pf)

    pf.set_param("trace", False)
    pf.run(Query(start_date))

    out_dir = os.path.dirname(os.path.abspath(__file__))
    pf.tm.tocsv(out_dir)
    pf.performance()

    import matplotlib.pylab as plt
    plt.show()


if __name__ == "__main__":
    main()
