#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"

_default_mm = MM_Nothing()
_default_tm = crtTM()


def part(loopback_n: int = 40, ma_n: int = 10, ref_stk: str = "sh000001",
         st_p: float = None,
         tm: TradeManager = _default_tm, mm: MoneyManagerBase = _default_mm, sp: SlippageBase = None):
    """
    相对动量策略系统（Relative Returns Strategy · ChaoZhang · long-only A-share mapping）

    比较个股与基准指数的动量，判断个股相对大盘强弱：当个股动量 MA 高于基准动量
    MA 时买入（赚相对超额），下穿时卖出。动量取 `(close - close[loopback_n]) /
    close * 100`，各自做 `ma_n` 周期 SMA 平滑。仅做多（原策略 strategy.long）。

    原策略含 `useStopAndIndexReturns` / `useStopAndIndexReturnsMa` 两个开关：二者
    默认 true，即采用「个股/指数动量各自 MA」比较；为 false 时退化为「相对差
    relativeReturns vs 其 MA」。本实现取默认形态（各自动量 MA 比较）。

    基准指数通过 `ref_stk` 指定，默认 `sh000001` 上证指数；SG 内经 `sm[ref_stk]`
    取数并按标的交易日轴对齐。

    信号组成（见 sg 部件）：
        - 买入相对动量强：个股动量 MA > 指数动量 MA
        - 卖出相对动量弱：个股动量 MA < 指数动量 MA

    :param loopback_n: 动量回看窗口（根，原 Loopback 默认 40）
    :param ma_n: 动量平滑 MA 周期（原 MALength 默认 10）
    :param ref_stk: 基准指数代码（默认 sh000001 上证指数）
    :param st_p: 固定百分比止损；None/不传则禁用（原策略建议止损，默认形态未启用）
    :param tm: 交易管理器
    :param mm: 资金管理器（默认等仓 MM_Nothing）
    :param sp: 滑点
    :return: SYS instance
    """
    local_hub = get_current_hub(__file__)
    sg1 = get_part(f"{local_hub}.sg.买入相对动量强", loopback_n=loopback_n, ma_n=ma_n, ref_stk=ref_stk)
    sg2 = get_part(f"{local_hub}.sg.卖出相对动量弱", loopback_n=loopback_n, ma_n=ma_n, ref_stk=ref_stk)
    sg = sg1 + sg2
    sg.set_param("alternate", True)

    st = ST_FixedPercent(st_p) if st_p is not None else None
    ret = SYS_Simple(tm=tm, sg=sg, mm=mm, sp=sp, st=st)
    ret.name = "相对动量系统"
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
        "stock_list": ["sz000001", "sh000001"],
        "ktype_list": ["day"],
        "load_history_finance": False,
        "load_weight": False,
        "start_spot": False,
    }
    load_hikyuu(**options)

    local_hub = get_current_hub(__file__)
    update_hub(local_hub)

    my_sys = get_part(f"{local_hub}.sys.相对动量")
    print(my_sys)

    my_tm = crtTM(Datetime(20180101), init_cash=100000, cost_func=TC_FixedA2017())
    my_sys.tm = my_tm
    my_sys.run(sm['sz000001'], Query(Datetime(20180101)))
    print(my_sys.tm)
    my_sys.tm.tocsv(os.path.dirname(os.path.abspath(__file__)))
    my_sys.performance()
    import matplotlib.pylab as plt
    plt.show()
