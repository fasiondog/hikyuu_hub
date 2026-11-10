#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"

_default_mm = MM_Nothing()
_default_tm = crtTM()


def part(n: int = 10, band_n: int = 250, buy_pct: float = 0.9,
         sell_pct: float = 0.3, ref_stk: str = "sh000001", st_p: float = None,
         tm: TradeManager = _default_tm, mm: MoneyManagerBase = _default_mm,
         sp: SlippageBase = None):
    """
    比较相对强度策略系统（Comparative Relative Strength · ChaoZhang/HPotter ·
    long-only A-share mapping）

    比较个股与基准指数的相对强弱：强弱比 RS = SMA(close_stock / close_benchmark, n)
    在滚动 band_n 窗口内归一化到 [0,1]，上穿超买阈值买入、下穿超卖阈值卖出，赚相对
    强弱的扩张与回归。仅做多（原策略做空腿在 A 股退化为空仓）。

    基准指数通过 `ref_stk` 指定，默认 `sh000001` 上证指数；SG 内经 `sm[ref_stk]`
    取数并按标的交易日轴对齐。

    归一化 band 是对原策略固定阈值（BuyBand=0.9988 / CloseBand=0.9975，BTC 期货对
    设计）的 A 股重标定——固定阈值在个股/指数比值（通常 0.001~0.66）下永不触发、
    无交易；归一化到窗口区间后阈值与量纲无关、全标的可比。

    信号组成（见 sg 部件）：
        - 买入相对强弱超买：归一化 RS > buy_pct
        - 卖出相对强弱回调：归一化 RS < sell_pct

    :param n: 相对强弱比平滑 MA 周期（原 len 默认 10）
    :param band_n: 归一化窗口（HHV/LLV 回看根数，默认 250 约一年）
    :param buy_pct: 超买阈值（归一化值 0~1，默认 0.9）
    :param sell_pct: 超卖阈值（归一化值 0~1，默认 0.3）
    :param ref_stk: 基准指数代码（默认 sh000001 上证指数）
    :param st_p: 固定百分比止损；None/不传则禁用
    :param tm: 交易管理器
    :param mm: 资金管理器（默认等仓 MM_Nothing）
    :param sp: 滑点
    :return: SYS instance
    """
    local_hub = get_current_hub(__file__)
    sg1 = get_part(f"{local_hub}.sg.买入相对强弱超买",
                   n=n, band_n=band_n, buy_pct=buy_pct, ref_stk=ref_stk)
    sg2 = get_part(f"{local_hub}.sg.卖出相对强弱回调",
                   n=n, band_n=band_n, sell_pct=sell_pct, ref_stk=ref_stk)
    sg = sg1 + sg2
    sg.set_param("alternate", True)

    st = ST_FixedPercent(st_p) if st_p is not None else None
    ret = SYS_Simple(tm=tm, sg=sg, mm=mm, sp=sp, st=st)
    ret.name = "比较相对强度系统"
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

    my_sys = get_part(f"{local_hub}.sys.比较相对强度")
    print(my_sys)

    # 示例：平安银行，2016 年起前复权日线。归一化 band 默认 n=10 / band_n=250 /
    # buy_pct=0.9 / sell_pct=0.3，在个股相对上证指数的强弱区间上做超买买入、
    # 回调卖出，全程有实际成交（可看下方 buy/sell 信号数与成交记录）。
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
