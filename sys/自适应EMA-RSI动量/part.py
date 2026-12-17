#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"

_default_mm = MM_Nothing()
_default_tm = crtTM()


def part(ci_n: int = 14, rsi_n: int = 14, fast_n: int = 9, slow_n: int = 21,
         trend_threshold: float = 38.2, range_threshold: float = 61.8,
         rsi_overbought: float = 70.0, rsi_oversold: float = 30.0,
         rsi_range_exit: float = 40.0,
         st_p: float = 0.02, tp_p: float = 0.04,
         tm: TradeManager = _default_tm,
         mm: MoneyManagerBase = _default_mm, sp: SlippageBase = None):
    """
    自适应多状态 EMA-RSI 动量策略系统（Adaptive Multi-State EMA-RSI Momentum
    with Choppiness Index Filter · S4-02 · long-only A-share mapping）

    Choppiness Index 划分市场状态，按状态切换交易逻辑：
    - **趋势模式**（CI < 38.2）：EMA9 上穿 EMA21 且 RSI<70 买入 → EMA 死叉平仓
    - **震荡模式**（CI > 61.8）：RSI<30 买入 → RSI>40 平仓
    - 中性区（38.2 ≤ CI ≤ 61.8）：不加仓；已持仓按入场模式（TREND/RANGE）原规则平仓。

    出场规则取决于入场来源（有状态），故挂单个 SG 子类（内含买卖双边 + origin
    状态机），不做 sg1+sg2 拼接。A 股 long-only：原文空头分支不实现。

    止损止盈（按 hikyuu 思路用独立组件）：
    - **止损**：`st` 插槽挂 `ST_FixedPercent(st_p)`（默认 2%，对应原策略 stopLossPerc）
    - **止盈**：`pg` 插槽挂 `PG_FixedPercent(tp_p)`（默认 4%，对应原策略 takeProfitPerc）。
      hikyuu 内置 ProfitGoal 组件，当价格达到均价×(1+p) 时触发卖出。
    - SG 自身的 EMA 死叉/RSI>40 退出条件与 st/pg 并行：三者谁先触发即离场
      （信号退出=逻辑平仓，止损=风险控制，止盈=利润锁定）。

    详见 sg 部件 `part` docstring（含 Pine 原文逐条对照）。

    :param ci_n: Choppiness 指数周期（原默认 14）
    :param rsi_n: RSI 周期（原默认 14）
    :param fast_n: 快速 EMA 周期（原默认 9）
    :param slow_n: 慢速 EMA 周期（原默认 21）
    :param trend_threshold: 趋势模式 CI 阈值（原默认 38.2）
    :param range_threshold: 震荡模式 CI 阈值（原默认 61.8）
    :param rsi_overbought: 趋势模式 RSI 超买上限（原默认 70，做多过滤）
    :param rsi_oversold: 震荡模式 RSI 超卖阈值（原默认 30，做多入场）
    :param rsi_range_exit: 震荡模式 RSI 平仓阈值（原默认 40）
    :param st_p: 固定百分比止损（默认 0.02=2%，对应原策略 stopLossPerc）
    :param tp_p: 固定百分比止盈（默认 0.04=4%，对应原策略 takeProfitPerc）
    :param tm: 交易管理器
    :param mm: 资金管理器（默认等仓 MM_Nothing）
    :param sp: 滑点
    :return: SYS instance
    """
    local_hub = get_current_hub(__file__)
    sg = get_part(f"{local_hub}.sg.自适应EMA-RSI动量",
                  ci_n=ci_n, rsi_n=rsi_n, fast_n=fast_n, slow_n=slow_n,
                  trend_threshold=trend_threshold, range_threshold=range_threshold,
                  rsi_overbought=rsi_overbought, rsi_oversold=rsi_oversold,
                  rsi_range_exit=rsi_range_exit)

    st = ST_FixedPercent(st_p) if st_p is not None else None
    pg = PG_FixedPercent(tp_p) if tp_p is not None else None
    ret = SYS_Simple(tm=tm, sg=sg, mm=mm, sp=sp, st=st, pg=pg)
    ret.name = "自适应EMA-RSI动量系统"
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

    # 示例：平安银行，2016 年起前复权日线。Choppiness 划分趋势/震荡双模式，
    # 趋势模式跟 EMA 金叉顺势、震荡模式 RSI 超卖抢反弹，2% 固定止损。
    my_sys = get_part(f"{local_hub}.sys.自适应EMA-RSI动量")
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
