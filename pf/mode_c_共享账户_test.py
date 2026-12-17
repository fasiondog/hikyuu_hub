#!/usr/bin/env python
# -*- coding:utf-8 -*-
"""
PF Mode C（Shared Account，共享账户兼容模式）混合测试

将 RSI均值回归 与 IBS均值回归 两个 SYS 直接共享同一个 TradeManager 运行，
对应旧版本 Portfolio 语义（PF_WithoutAF）。
该模式下不做配额分配、不做 L1/L2/L3 资金调度，
子系统与母账户共用一个账户，等价于把两个 SYS 直接叠加到一个账户里跑。

适合验证“把两个 SYS 在同一账户内同时运行”的整体表现，
对比 Mode A（信号聚合但子账户独立）与 Mode B（配额分配）的差异。

依赖 hikyuu_hub 中已创建的：
    - sys/RSI均值回归
    - sys/IBS均值回归
"""

import os
import sys

from hikyuu import (load_hikyuu, get_stock, get_part, get_current_hub, update_hub,
                    crtTM, Query, Datetime, TC_FixedA2017,
                    PF_ModeC, SE_Fixed)


def build_pf(tm, stk_list, ref_stk=None, adjust_cycle: int = 1,
             adjust_mode: str = "query"):
    """
    构造 Mode C 混合 PF

    :param TradeManager tm: 账户管理实例（所有子 SYS 共享此账户）
    :param list stk_list: 混合测试的标的列表
    :param Stock ref_stk: 绩效参考标的，默认沪深300
    :param int adjust_cycle: 调仓周期
    :param str adjust_mode: 调仓方式
    :return: MultiSystem (Mode C)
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

    pf = PF_ModeC(tm=tm, se=se,
                  adjust_cycle=adjust_cycle, adjust_mode=adjust_mode,
                  delay_to_trading_day=True, trade_on_close=True,
                  sys_use_self_tm=False,
                  sell_at_not_selected=False,
                  keep_watch_force_sell=False)
    pf.set_param("ref_stk", ref_stk)
    pf.name = "ModeC_共享账户_RSI_IBS"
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
