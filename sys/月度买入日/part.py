#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261109"

_default_mm = MM_Nothing()
_default_tm = crtTM()


def part(entry_day: int = 26, exit_day: int = 6, use_exit_day: bool = False,
         st_p: float = None,
         tm: TradeManager = _default_tm, mm: MoneyManagerBase = _default_mm, sp: SlippageBase = None):
    """
    月度买入日期策略系统（Buy on day-of-month · dennis.decoene · long-only A-share mapping）

    在每月 `entry_day` 日（默认 26 日）买入；若 `use_exit_day=True` 则在每月
    `exit_day` 日（默认 6 日）平仓，否则不平（持有到期末，对应原策略默认
    `useExitDay=false` 的买入持有）。仅做多（原策略只做多）。

    信号组成（见 sg 部件）：
        - 买入月度入场日：每月 entry_day 日
        - 卖出月度离场日：每月 exit_day 日（仅 use_exit_day=True 时纳入）

    :param entry_day: 每月入场日（1~31，默认 26）
    :param exit_day: 每月离场日（1~31，默认 6）
    :param use_exit_day: 是否启用离场日平仓（默认 False，对齐原 useExitDay）
    :param st_p: 固定百分比止损；None/不传则禁用
    :param tm: 交易管理器
    :param mm: 资金管理器（默认等仓 MM_Nothing）
    :param sp: 滑点
    :return: SYS instance
    """
    local_hub = get_current_hub(__file__)
    sg1 = get_part(f"{local_hub}.sg.买入月度入场日", entry_day=entry_day)

    if use_exit_day:
        sg2 = get_part(f"{local_hub}.sg.卖出月度离场日", exit_day=exit_day)
        sg = sg1 + sg2
        sg.set_param("alternate", True)
    else:
        # 原策略默认：不平仓，持有到期末（买入持有）。仅入场 SG。
        sg = sg1
        sg.set_param("alternate", False)

    st = ST_FixedPercent(st_p) if st_p is not None else None
    ret = SYS_Simple(tm=tm, sg=sg, mm=mm, sp=sp, st=st)
    ret.name = "月度买入日系统"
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

    # 仅加载测试需要的数据
    options = {
        "stock_list": ["sz000001"],
        "ktype_list": ["day"],
        "load_history_finance": False,
        "load_weight": False,
        "start_spot": False,
        "spot_worker_num": 1,
    }
    load_hikyuu(**options)

    local_hub = get_current_hub(__file__)
    update_hub(local_hub)

    # 默认：每月 26 日买入持有（原策略 useExitDay=false）
    my_sys = get_part(f"{local_hub}.sys.月度买入日")
    print(my_sys)

    my_tm = crtTM(Datetime(20160101), init_cash=100000,
                  cost_func=TC_FixedA2017())
    my_sys.tm = my_tm
    my_sys.run(sm['sz000001'], Query(Datetime(20160101)))
    print(my_sys.tm)
    my_sys.tm.tocsv(os.path.dirname(os.path.abspath(__file__)))
    my_sys.performance()
    import matplotlib.pylab as plt
    plt.show()
