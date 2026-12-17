#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"

_default_mm = MM_Nothing()
_default_tm = crtTM()


def part(sma_n: int = 200, rsi_n: int = 2, rsi_buy: float = 20.0,
         rsi_close: float = 80.0, mr_factor: float = 0.5, tf_factor: float = 1.0,
         st_p: float = None, tm: TradeManager = _default_tm,
         mm: MoneyManagerBase = _default_mm, sp: SlippageBase = None):
    """
    均值回归 + 趋势跟踪混合策略系统（Mean Reversion & Trendfollowing · I11L ·
    long-only A-share mapping）

    双模式单标的策略，200SMA 划分市场状态：
    - **均值回归模式**（收盘 < 200SMA）：RSI2 < 20 买入，RSI2 > 80 平仓（超跌抢反弹）
    - **趋势跟踪模式**（收盘 > 200SMA）：收盘上穿 SMA 买入，跌破 0.95×SMA 平仓（顺势）

    出场规则取决于入场来源（有状态），故挂单个 SG 子类（内含买卖双边 + `_origin`
    状态机），不做 `sg1+sg2` 拼接。原策略 `pyramiding=1` 不重复加仓，A 股 long-only
    单标的 MM_Nothing 等仓，`mr_factor`/`tf_factor` 仓位因子透传 SG 但不影响信号时序。

    详见 sg 部件 `part` docstring（含 Pine 原文逐条对照）。

    :param sma_n: 趋势均线周期（原 sma200 默认 200）
    :param rsi_n: RSI 周期（原 rsi2 默认 2）
    :param rsi_buy: RSI 均值回归买入阈值（默认 20）
    :param rsi_close: RSI 均值回归平仓阈值（默认 80）
    :param mr_factor: 均值回归模式仓位因子（透传）
    :param tf_factor: 趋势跟踪模式仓位因子（透传）
    :param st_p: 固定百分比止损；None/不传则禁用
    :param tm: 交易管理器
    :param mm: 资金管理器（默认等仓 MM_Nothing）
    :param sp: 滑点
    :return: SYS instance
    """
    local_hub = get_current_hub(__file__)
    sg = get_part(f"{local_hub}.sg.均值回归趋势混合",
                  sma_n=sma_n, rsi_n=rsi_n, rsi_buy=rsi_buy, rsi_close=rsi_close,
                  mr_factor=mr_factor, tf_factor=tf_factor)

    st = ST_FixedPercent(st_p) if st_p is not None else None
    ret = SYS_Simple(tm=tm, sg=sg, mm=mm, sp=sp, st=st)
    ret.name = "均值回归趋势混合系统"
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

    # 示例：平安银行，2016 年起前复权日线。200SMA 划分均值回归/趋势跟踪双模式，
    # RSI2<20 抢反弹、上穿SMA 顺势，可看下方 buy/sell 信号数与成交记录。
    my_sys = get_part(f"{local_hub}.sys.均值回归趋势混合")
    print(my_sys)

    my_tm = crtTM(Datetime(20160101), init_cash=100000,
                  cost_func=TC_FixedA2017())
    my_sys.tm = my_tm
    stk = sm['sz000001']
    my_sys.run(stk, Query(Datetime(20160101)))

    k = stk.get_kdata(Query(Datetime(20160101)))
    print("买入信号数:", len(list(my_sys.sg.get_buy_signal())))
    print("卖出信号数:", len(list(my_sys.sg.get_sell_signal())))
    print("成交记录数:", len(list(my_sys.tm.get_trade_list())))
    print(my_sys.tm)
    my_sys.performance()

    from matplotlib import pyplot as plt
    plt.show()
