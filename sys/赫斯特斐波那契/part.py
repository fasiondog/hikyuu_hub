#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"

_default_mm = MM_Nothing()
_default_tm = crtTM()


def part(hurst_len: int = 50, fib_n: int = 20, hurst_threshold: float = 0.5,
         fib_low_ratio: float = 0.382, fib_high_ratio: float = 0.618,
         st_p: float = 0.02, tp_p: float = 0.04,
         tm: TradeManager = _default_tm,
         mm: MoneyManagerBase = _default_mm, sp: SlippageBase = None):
    """
    多时间周期赫斯特指数+斐波那契回撤动态趋势策略系统（Multi-Timeframe Hurst
    Exponent and Fibonacci Retracement Dynamic Trend Trading Strategy · S4-03 ·
    long-only A-share mapping）

    入场逻辑（趋势 + 黄金分割确认）：
    - **做多**：close 上穿当根斐波那契 61.8% 水平 且 Hurst > 0.5（趋势持续）
    - **做空**：close 跌破 38.2% 水平 且 Hurst < 0.5（A 股 long-only 不实现）

    退出逻辑（原 Pine 无逻辑退出，纯靠固定比例离场）：
    - **止损**：`st` 插槽挂 `ST_FixedPercent(st_p)`（默认 2%，对应 riskPerc）
    - **止盈**：`pg` 插槽挂 `PG_FixedPercent(tp_p)`（默认 4% = 2×2%，对应 rrRatio=2
      的 1:2 盈亏比）。三者并行：谁先触发即离场。

    Hurst 用 rescaled range 近似（滚动 hurst_len 窗口，Python 逐根算 numpy）；
    Fib 水平用当根日线 H/L 区间代替原策略的 `request.security("D")`（A 股日频映射）。
    A 股日频下「上穿当根 61.8% 位置」信号稀疏（收盘通常在当根区间上半部），符合
    原意；原策略在 1h 周期 bar 数多、信号才密。持仓期间 SYS_Simple 自动忽略重复
    买入信号（pyramiding=1）。

    详见 sg 部件 `part` docstring（含 Pine 原文逐条对照）。

    :param hurst_len: Hurst 指数回溯周期（原默认 50）
    :param fib_n: 斐波那契高低点回溯窗口（模拟更高周期，默认 20）
    :param hurst_threshold: Hurst 趋势阈值（原默认 0.5）
    :param fib_low_ratio: 斐波那契低水位比率（原默认 0.382）
    :param fib_high_ratio: 斐波那契高水位比率（原默认 0.618）
    :param st_p: 固定百分比止损（默认 0.02=2%，对应原策略 riskPerc）
    :param tp_p: 固定百分比止盈（默认 0.04=4%=2×2%，对应 rrRatio=2 的 1:2 盈亏比）
    :param tm: 交易管理器
    :param mm: 资金管理器（默认等仓 MM_Nothing）
    :param sp: 滑点
    :return: SYS instance
    """
    local_hub = get_current_hub(__file__)
    sg = get_part(f"{local_hub}.sg.赫斯特斐波那契",
                  hurst_len=hurst_len, fib_n=fib_n, hurst_threshold=hurst_threshold,
                  fib_low_ratio=fib_low_ratio, fib_high_ratio=fib_high_ratio)

    st = ST_FixedPercent(st_p) if st_p is not None else None
    pg = PG_FixedPercent(tp_p) if tp_p is not None else None
    ret = SYS_Simple(tm=tm, sg=sg, mm=mm, sp=sp, st=st, pg=pg)
    ret.name = "赫斯特斐波那契系统"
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

    # 示例：平安银行，2016 年起前复权日线。Hurst>0.5 确认趋势 + 上穿当根 61.8%
    # 黄金分割水平入场，2% 止损 / 4% 止盈（1:2 盈亏比）离场。
    my_sys = get_part(f"{local_hub}.sys.赫斯特斐波那契")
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
