#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261109"

_default_mm = MM_Nothing()
_default_tm = crtTM()


def part(ibs_th: float = 50.0, hold_days: int = 4, st_p: float = None,
         tm: TradeManager = _default_tm, mm: MoneyManagerBase = _default_mm, sp: SlippageBase = None):
    """
    IBS + 周线高点策略系统（SP500 IBS + Higher · hobbiecode · long-only A-share mapping）

    仅在**周一**收盘判定入场：当日收盘低于上一自然周最后一个交易日收盘、且 IBS
    低于阈值（默认 50，对应原策略 0~1 标度的 0.5）时买入。持仓期间于收盘突破前
    一日最高、或自买入成交起满 `hold_days` 根（默认 4 → 第 5 个交易日）时平仓。
    仅做多（原策略只做多）。

    信号组成（见 sg 部件）：
        - 买入IBS周线低吸：周一 + 收盘<上周收盘 + IBS<阈值
        - 卖出IBS周线持有：收盘>前一日最高 或 距买入成交满 hold_days 根

    :param ibs_th: IBS 入场阈值（0~100 标度，默认 50）
    :param hold_days: 距买入成交的平仓根数（默认 4 → 第 5 个交易日）
    :param st_p: 固定百分比止损；None/不传则禁用（原策略无止损）
    :param tm: 交易管理器
    :param mm: 资金管理器（默认等仓 MM_Nothing）
    :param sp: 滑点
    :return: SYS instance
    """
    local_hub = get_current_hub(__file__)
    sg1 = get_part(f"{local_hub}.sg.买入IBS周线低吸", ibs_th=ibs_th)
    sg2 = get_part(f"{local_hub}.sg.卖出IBS周线持有", hold_days=hold_days)
    sg = sg1 + sg2
    sg.set_param("alternate", True)

    st = ST_FixedPercent(st_p) if st_p is not None else None
    ret = SYS_Simple(tm=tm, sg=sg, mm=mm, sp=sp, st=st)
    ret.name = "IBS周线高点系统"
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

    local_hub = get_current_hub(__file__)
    update_hub(local_hub)

    my_sys = get_part(f"{local_hub}.sys.IBS周线高点")
    print(my_sys)

    my_tm = crtTM(Datetime(20180101), init_cash=100000, cost_func=TC_FixedA2017())
    my_sys.tm = my_tm
    my_sys.run(sm['sz000001'], Query(Datetime(20180101)))
    print(my_sys.tm)
    my_sys.tm.tocsv(os.path.dirname(os.path.abspath(__file__)))
    my_sys.performance()
    import matplotlib.pylab as plt
    plt.show()
