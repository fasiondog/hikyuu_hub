#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"

_default_mm = MM_Nothing()
_default_tm = crtTM()


def part(q: float = 0.01, r: float = 0.1, dev: float = 2.0, dev_n: int = 20,
         vol_n: int = 10, ref_stk: str = "sh000001", st_p: float = None,
         tm: TradeManager = _default_tm, mm: MoneyManagerBase = _default_mm,
         sp: SlippageBase = None):
    """
    卡尔曼滤波均值回归策略系统（Transitive Ratio Trading · Kalman + Mean
    Reversion · xXM3GAXx · long-only A-share mapping）

    股票/基准指数价格比经 hikyuu `KALMAN` 平滑，滤波值跌破下轨（比率高估低估的
    ±dev 倍标准差）且放量时交易，赚比率向均值回归。原策略比率跌破下轨做多、升破
    上轨做空；A 股 long-only 映射——做空腿退化为平多离场，出场取上轨信号。

    基准指数通过 `ref_stk` 指定，默认 `sh000001` 上证指数；SG 内经 `sm[ref_stk]`
    取数并按标的交易日轴对齐。

    **指标替代**：Pine 原文手写递推 Kalman（velocity/kfilt 逐根更新），hikyuu 内置
    `KALMAN(ind, q, r)` 指标即完成该平滑，故全程 indicator 表达、无需 Python 递推
    循环。比率原用 `roc(stock,1)/|roc(benchmark,1)|`，A 股 indicator 侧难以表达该
    跨品种比值，改用标准价格比 close_stock / close_benchmark 同族映射。

    信号组成（见 sg 部件）：
        - 买入卡尔曼比率低估：kfilt < 下轨 & 放量
        - 卖出卡尔曼比率高估：kfilt > 上轨 & 放量

    :param q: Kalman 过程噪声系数（默认 0.01）
    :param r: Kalman 观测噪声系数（默认 0.1）
    :param dev: 带宽标准差倍数（原策略 2σ，默认 2.0）
    :param dev_n: 带宽标准差窗口（默认 20）
    :param vol_n: 成交量 EMA 周期（默认 10）
    :param ref_stk: 基准指数代码（默认 sh000001 上证指数）
    :param st_p: 固定百分比止损；None/不传则禁用
    :param tm: 交易管理器
    :param mm: 资金管理器（默认等仓 MM_Nothing）
    :param sp: 滑点
    :return: SYS instance
    """
    local_hub = get_current_hub(__file__)
    sg1 = get_part(f"{local_hub}.sg.买入卡尔曼比率低估",
                   q=q, r=r, dev=dev, dev_n=dev_n, vol_n=vol_n, ref_stk=ref_stk)
    sg2 = get_part(f"{local_hub}.sg.卖出卡尔曼比率高估",
                   q=q, r=r, dev=dev, dev_n=dev_n, vol_n=vol_n, ref_stk=ref_stk)
    sg = sg1 + sg2
    sg.set_param("alternate", True)

    st = ST_FixedPercent(st_p) if st_p is not None else None
    ret = SYS_Simple(tm=tm, sg=sg, mm=mm, sp=sp, st=st)
    ret.name = "卡尔曼比率均值回归系统"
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

    # 示例：平安银行，2016 年起前复权日线。Kalman 比率 ±2σ 偏离 + 放量确认，
    # 均值回归型策略信号偏稀疏，可看下方 buy/sell 信号数与成交记录。
    my_sys = get_part(f"{local_hub}.sys.卡尔曼比率均值回归")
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
