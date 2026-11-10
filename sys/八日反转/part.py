#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"

_default_mm = MM_Nothing()
_default_tm = crtTM()


def part(sma_n: int = 5, run_n: int = 8, st_p: float = None,
         tm: TradeManager = _default_tm, mm: MoneyManagerBase = _default_mm,
         sp: SlippageBase = None):
    """
    八日反转动量策略系统（8D Run · Linda Bradford Raschke / Marcuscor ·
    long-only A-share mapping）

    均值回归 + 动能反转：价格连续 `run_n`(8) 日收于 `sma_n`(5) 日 SMA 下方后，
    首根收盘价收复 SMA 时买入（赌下行动能耗尽、向上反转）；对称地，连续 `run_n`
    日收于 SMA 上方后，首根收盘价跌破 SMA 时卖出离场（赌上行动能耗尽、向下反转）。
    原策略做空腿 → A 股 long-only 退化为平多离场。

    **指标替代**：Pine 用 `ta.barssince(close < SMA) >= 8`（连续段计数）及 `[1]`
    移位取前一根状态；hikyuu 内置 `BARSLASTCOUNT(CLOSE<SMA)` 计连续段根数、
    `REF(...,1)` 取前一根状态，等价表达。全程 indicator、无 Python 循环。

    信号组成（见 sg 部件）：
        - 买入八日反转：run_n 日下跑 + 首根收复 SMA
        - 卖出八日反转：run_n 日上跑 + 首根跌破 SMA

    :param sma_n: 趋势均线周期（原 SMA 默认 5）
    :param run_n: 连续下/上跑天数阈值（原 8 日，默认 8）
    :param st_p: 固定百分比止损；None/不传则禁用
    :param tm: 交易管理器
    :param mm: 资金管理器（默认等仓 MM_Nothing）
    :param sp: 滑点
    :return: SYS instance
    """
    local_hub = get_current_hub(__file__)
    sg1 = get_part(f"{local_hub}.sg.买入八日反转", sma_n=sma_n, run_n=run_n)
    sg2 = get_part(f"{local_hub}.sg.卖出八日反转", sma_n=sma_n, run_n=run_n)
    sg = sg1 + sg2
    sg.set_param("alternate", True)

    st = ST_FixedPercent(st_p) if st_p is not None else None
    ret = SYS_Simple(tm=tm, sg=sg, mm=mm, sp=sp, st=st)
    ret.name = "八日反转系统"
    return ret


if __name__ == "__main__":
    # 执行 testall 命令时，会多传入一个参数，防止测试时间过长
    if len(sys.argv) > 1:
        print("ignore test")
        exit(0)

    import sys
    if sys.platform == 'win32':
        import os
        os.system('chcp 65001')

    options = {
        "stock_list": ["sz000001"],
        "ktype_list": ["day"],
        "load_history_finance": False,
        "load_weight": False,
        "start_spot": False,
    }
    load_hikyuu(**options)

    local_hub = get_current_hub(__file__)
    update_hub(local_hub)

    # 示例：平安银行，2016 年起前复权日线。8 日下跑首根收复 SMA 买入、8 日上跑
    # 首根跌破 SMA 离场，均值回归型、信号稀疏但明确，可看下方 buy/sell 信号数
    # 与成交记录。
    my_sys = get_part(f"{local_hub}.sys.八日反转")
    print(my_sys)

    my_tm = crtTM(Datetime(20160101), init_cash=100000,
                  cost_func=TC_FixedA2017())
    my_sys.tm = my_tm
    stk = sm['sz000001']
    my_sys.run(stk, Query(Datetime(20160101)))

    k = stk.get_kdata(Query(Datetime(20160101)))
    sg = my_sys.sg
    sg.to = k
    print("买入信号数:", len(list(sg.get_buy_signal())))
    print("卖出信号数:", len(list(sg.get_sell_signal())))
    print("成交记录数:", len(list(my_sys.tm.get_trade_list())))
    print(my_sys.tm)
    my_sys.performance()

    from matplotlib import pyplot as plt
    plt.show()
