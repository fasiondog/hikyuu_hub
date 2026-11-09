#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261109"

_default_mm = MM_Nothing()
_default_tm = crtTM()


def part(sell_month: int = 8, max_vi: float = 60.0, crit_vfi: float = -20.0,
         k_ratio: float = 1.5, atr_n: int = 15, vol_n: int = 25,
         vfi_ma_n: int = 10,
         st_p: float = None,
         tm: TradeManager = _default_tm, mm: MoneyManagerBase = _default_mm, sp: SlippageBase = None):
    """
    S&P500 混合季节性策略系统（TASC 2022.04 · Markos Katsanos · long-only A-share mapping）

    每年 10 月～次年 7 月做多（10 月首个交易日进、波动闸门通过），次年 8 月首个交易日
    或波动率/VFI 离场条件触发时平仓。仅取做多方向（原策略的做空腿已去除）。

    信号组成（见 sg 部件）：
        - 买入混合季节性：季节首日 + 波动闸门通过（VFI>-20 且低波动）
        - 卖出混合季节性：季节离场（8 月首日）+ 波动率离场（VIup>2×max_vi）+ VFI 临界离场

    原策略的波动率闸门使用外部 VIX 指数，A 股无对应 ticker，
    以标的自身已实现波动率（n 日对数收益标准差）作为等价因子替代。

    :param sell_month: 卖出月（默认 8）
    :param max_vi: 波动率上限阈值（默认 60）
    :param crit_vfi: VFI 临界阈值（默认 -20）
    :param k_ratio: ATR/波动率比率（默认 1.5）
    :param atr_n: ATR 周期（默认 15）
    :param vol_n: 波动率相对位置窗口（默认 25）
    :param vfi_ma_n: VFI 均线周期（默认 10）
    :param st_p: 固定百分比止损；None/不传则禁用（原策略未设置止损）
    :param tm: 交易管理器
    :param mm: 资金管理器（默认等仓 MM_Nothing）
    :param sp: 滑点
    :return: SYS instance
    """
    local_hub = get_current_hub(__file__)
    sg1 = get_part(f"{local_hub}.sg.买入混合季节性",
                   sell_month=sell_month, max_vi=max_vi,
                   crit_vfi=crit_vfi, k_ratio=k_ratio,
                   atr_n=atr_n, vol_n=vol_n)
    sg2 = get_part(f"{local_hub}.sg.卖出混合季节性",
                   sell_month=sell_month, max_vi=max_vi,
                   crit_vfi=crit_vfi, vol_n=vol_n,
                   vfi_ma_n=vfi_ma_n)
    sg = sg1 + sg2
    sg.set_param("alternate", True)

    st = ST_FixedPercent(st_p) if st_p is not None else None
    ret = SYS_Simple(tm=tm, sg=sg, mm=mm, sp=sp, st=st)
    ret.name = "SP500混合季节性系统"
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

    my_sys = get_part(f"{local_hub}.sys.SP500混合季节性")
    print(my_sys)

    my_tm = crtTM(Datetime(20180101), init_cash=100000, cost_func=TC_FixedA2017())
    my_sys.tm = my_tm
    my_sys.run(sm['sz000001'], Query(Datetime(20180101)))
    print(my_sys.tm)
    my_sys.tm.tocsv(os.path.dirname(os.path.abspath(__file__)))
    my_sys.performance()
    import matplotlib.pylab as plt
    plt.show()
