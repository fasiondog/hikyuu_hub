#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"

_default_mm = MM_Nothing()
_default_tm = crtTM()


def part(support_n: int = 200, trend_n: int = 5, ref_stk: str = "sh000001",
         st_p: float = None, tm: TradeManager = _default_tm,
         mm: MoneyManagerBase = _default_mm, sp: SlippageBase = None):
    """
    基准动量择时策略系统（Correlation Strategy · Wall Street 捕鼠光环指标 ·
    levieux · long-only A-share mapping）

    用基准指数的 200 期 WMA 方向决定目标标的的多空：基准 WMA 连续 `trend_n` 期
    上行时做多（赚基准趋势带动的同向收益），连续下行时离场（回避基准下行）。本质
    是**指数择时过滤**——目标标的只在大盘趋势向上时持有。

    基准指数通过 `ref_stk` 指定，默认 `sh000001` 上证指数；SG 内经 `sm[ref_stk]`
    取数并按标的交易日轴对齐。

    **指标替代**：Pine 原文用 `ta.rising/falling(supportLine, 5)`，hikyuu 无同名
    指标，改用内置 `UPNDAY/DOWNNDAY(line, trend_n)`（连续 trend_n 期涨/跌）等价
    表达；价源默认 hlc3 取 close 简化。全程 indicator 表达。

    **止盈止损说明**：Pine 原文的 TP/SL 基于**基准价格**（supportTicker）的百分比，
    hikyuu 的 `ST_FixedPercent`/`PG_FixedPercent` 基于**持仓标的**价格，两者基准
    不同、不直接等价，故本实现不挂基于基准价的 TP/SL（如需止损可经 `st_p` 传
    持仓标的固定百分比止损）。

    信号组成（见 sg 部件）：
        - 买入基准动量升：基准 WMA 连续 trend_n 期上行
        - 卖出基准动量跌：基准 WMA 连续 trend_n 期下行

    :param support_n: 基准择时 WMA 周期（原 Support Length 默认 200）
    :param trend_n: 连续涨/跌期数阈值（原 rising/falling 周期默认 5）
    :param ref_stk: 基准指数代码（默认 sh000001 上证指数）
    :param st_p: 固定百分比止损（基于持仓标的）；None/不传则禁用
    :param tm: 交易管理器
    :param mm: 资金管理器（默认等仓 MM_Nothing）
    :param sp: 滑点
    :return: SYS instance
    """
    local_hub = get_current_hub(__file__)
    sg1 = get_part(f"{local_hub}.sg.买入基准动量升",
                   support_n=support_n, trend_n=trend_n, ref_stk=ref_stk)
    sg2 = get_part(f"{local_hub}.sg.卖出基准动量跌",
                   support_n=support_n, trend_n=trend_n, ref_stk=ref_stk)
    sg = sg1 + sg2
    sg.set_param("alternate", True)

    st = ST_FixedPercent(st_p) if st_p is not None else None
    ret = SYS_Simple(tm=tm, sg=sg, mm=mm, sp=sp, st=st)
    ret.name = "基准动量择时系统"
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
        "stock_list": ["sz000001", "sh000001"],
        "ktype_list": ["day"],
        "load_history_finance": False,
        "load_weight": False,
        "start_spot": False,
    }
    load_hikyuu(**options)

    local_hub = get_current_hub(__file__)
    update_hub(local_hub)

    # 示例：平安银行，2016 年起前复权日线。基准 200 期 WMA 连续 5 期上行买入、
    # 连续 5 期下行离场，趋势过滤型、信号持续段较长，可看下方 buy/sell 信号数
    # 与成交记录。
    my_sys = get_part(f"{local_hub}.sys.基准动量择时")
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
