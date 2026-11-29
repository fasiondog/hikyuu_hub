#!/usr/bin/env python
# -*- coding:utf-8 -*-
"""
PF Mode B（Fund Allocation，资金配额分配 / FOF / MOM 风格）混合测试

将 RSI均值回归 与 IBS均值回归 两个 SYS 作为子策略放入同一 PF，
PF 在每个调仓日由 AF 给每个被选中的子 SYS 分配配额，
子 SYS 在自己的影子账户内按配额运行，母账户镜像子 SYS 的真实指令。

与 Mode A 的区别：Mode B 在每个调仓日会先清算未选中的子系统，
并根据配额对子系统做仓位校准，是“多策略资金分配”语义。

依赖 hikyuu_hub 中已创建的：
    - sys/RSI均值回归
    - sys/IBS均值回归
"""

import os
import sys

from hikyuu import (load_hikyuu, get_stock, get_part, get_current_hub, update_hub,
                    crtTM, Query, Datetime, TC_FixedA2017,
                    PF_ModeB, AF_EqualWeight, SE_Fixed)


def build_pf(tm, stk_list, ref_stk=None, adjust_cycle: int = 1,
             adjust_mode: str = "query"):
    """
    构造 Mode B 混合 PF

    :param TradeManager tm: 账户管理实例
    :param list stk_list: 混合测试的标的列表
    :param Stock ref_stk: 绩效参考标的，默认沪深300
    :param int adjust_cycle: 调仓周期
    :param str adjust_mode: 调仓方式，query/day/week/month/quarter/year
    :return: MultiSystem (Mode B)
    """
    local_hub = get_current_hub(__file__)
    update_hub(local_hub)

    sys_rsi = get_part(f"{local_hub}.sys.RSI均值回归")
    sys_ibs = get_part(f"{local_hub}.sys.IBS均值回归")

    se = SE_Fixed()
    se.add_stock_list(stk_list, sys_rsi)
    se.add_stock_list(stk_list, sys_ibs)

    if ref_stk is None:
        ref_stk = get_stock("sh000300")

    af = AF_EqualWeight()
    pf = PF_ModeB(tm=tm, se=se, af=af,
                  adjust_cycle=adjust_cycle, adjust_mode=adjust_mode,
                  delay_to_trading_day=True, trade_on_close=True,
                  sell_at_not_selected=True)
    pf.set_param("ref_stk", ref_stk)
    pf.name = "ModeB_资金分配_RSI_IBS"
    return pf


def main():
    if sys.platform == 'win32':
        os.system('chcp 65001')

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
    pf = build_pf(tm, stk_list, adjust_cycle=1, adjust_mode="query")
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
