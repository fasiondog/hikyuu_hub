#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261109"

_default_mm = MM_Nothing()
_default_tm = crtTM()


def part(entry_month: int = 10, exit_month: int = 1, st_p: float = None,
         tm: TradeManager = _default_tm, mm: MoneyManagerBase = _default_mm, sp: SlippageBase = None):
    """
    季节反转跨期交易系统（Seasonality Benchmark · EmpiricalFX · long-only A-share mapping）

    在入场月（默认 10 月）首个交易日买入，离场月（默认 1 月）首个交易日平仓，
    捕捉季节效应造成的价格反转。仅取做多方向（原策略 Position Type 默认 Long，
    做空腿按 A 股映射丢弃）。

    信号组成（见 sg 部件）：
        - 买入季节入场月：入场月首个交易日
        - 卖出季节离场月：离场月首个交易日

    原策略默认每次交易风险 25% 权益、0.5% 手续费；此处资金管理用等仓
    `MM_Nothing`（首轮），成本由 TM 统一配置（试跑用 `TC_FixedA2017` 占位）。

    :param entry_month: 入场月（1~12，默认 10）
    :param exit_month: 离场月（1~12，默认 1）；须与入场月不同，否则视为退化配置
    :param st_p: 固定百分比止损；None/不传则禁用（原策略未设止损）
    :param tm: 交易管理器
    :param mm: 资金管理器（默认等仓 MM_Nothing）
    :param sp: 滑点
    :return: SYS instance
    """
    if entry_month == exit_month:
        raise ValueError(
            f"退化配置：入场月({entry_month})与离场月({exit_month})相同，"
            f"季节窗口为空；请设置不同的入场月/离场月。")

    local_hub = get_current_hub(__file__)
    sg1 = get_part(f"{local_hub}.sg.买入季节入场月", entry_month=entry_month)
    sg2 = get_part(f"{local_hub}.sg.卖出季节离场月", exit_month=exit_month)
    sg = sg1 + sg2
    sg.set_param("alternate", True)

    st = ST_FixedPercent(st_p) if st_p is not None else None
    ret = SYS_Simple(tm=tm, sg=sg, mm=mm, sp=sp, st=st)
    ret.name = "季节反转跨期系统"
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

    # 请在下方编写测试代码
    local_hub = get_current_hub(__file__)
    update_hub(local_hub)

    my_sys = get_part(f"{local_hub}.sys.季节反转跨期")
    print(my_sys)

    my_tm = crtTM(Datetime(20180101), init_cash=100000, cost_func=TC_FixedA2017())
    my_sys.tm = my_tm
    my_sys.run(sm['sz000001'], Query(Datetime(20180101)))
    print(my_sys.tm)
    my_sys.tm.tocsv(os.path.dirname(os.path.abspath(__file__)))
    my_sys.performance()
    import matplotlib.pylab as plt
    plt.show()
