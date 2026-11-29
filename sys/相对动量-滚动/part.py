#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"

_default_mm = MM_Nothing()
_default_tm = crtTM()


def part(loopback_grid=(20, 40, 60), ma_grid=(10, 20), ref_stk: str = "sh000001",
         train_n: int = 500, test_n: int = 250,
         tm: TradeManager = _default_tm, mm: MoneyManagerBase = _default_mm, sp: SlippageBase = None):
    """
    相对动量策略系统——滚动前推（walk-forward）版本。

    本系统**本身即用 `SYS_WalkForward` 构造**：内部把动量回看窗口 `loopback_n` ×
    MA 周期 `ma_n` 的候选网格各组装为一条 `sys.相对动量` 候选系统，运行时在滚动
    窗口内自动前推——每个窗口先在训练段评估各候选表现、选出最优者，再在紧随其后的
    验证段执行该候选，逐窗滚动。因此**不需要、也不应指定任何具体日期**：窗口只以
    柱数（`train_n`/`test_n`）刻画，对任意标的、任意起点都按其自身 K 线自动切段。

    基准指数通过 `ref_stk` 透传给每条候选（默认 sh000001 上证指数）。SG 内经
    `sm[ref_stk]` 取数，故回测时 `load_hikyuu` 的 `stock_list` 须同时加载 `ref_stk`。

    网格默认 loopback_n {20, 40, 60} × ma_n {10, 20}，共 6 条候选；默认窗口
    train_n=500 / test_n=250 根（日频约训练 2 年、验证 1 年）。默认选优器为
    hikyuu 的账户年化收益最大。

    **用法注意（重要）**：传入的执行账户 `tm` 的起始日须**不晚于**回测 `Query`
    的数据起点，否则选优器评估时触发
    `datetime must >= tm->lastDatetime ! (Performance.cpp:316)`。用 `Query()` 全量
    时 `tm` 起始设为数据最早日，用 `Query(Datetime(20180101))` 时 `tm` 起始设为
    同日或更早。

    仅做多（原策略只做多），默认形态无止损故不挂 ST。

    :param loopback_grid: 动量回看窗口候选序列（根）
    :param ma_grid: 动量平滑 MA 周期候选序列
    :param ref_stk: 基准指数代码（透传给各候选）
    :param train_n: 滚动训练窗口柱数
    :param test_n: 滚动验证窗口柱数
    :param tm: 执行账户
    :param mm: 资金管理器（默认等仓 MM_Nothing）
    :param sp: 滑点
    :return: SYS instance（walk-forward 系统）
    """
    local_hub = get_current_hub(__file__)

    cand_list = []
    for loopback_n in loopback_grid:
        for ma_n in ma_grid:
            cand = get_part(f"{local_hub}.sys.相对动量",
                            loopback_n=loopback_n, ma_n=ma_n, ref_stk=ref_stk,
                            mm=mm, sp=sp)
            cand_list.append(cand)

    ret = SYS_WalkForward(cand_list, tm=tm, train_len=train_n, test_len=test_n)
    ret.name = "相对动量-滚动"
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

    # SG 内 sm[ref_stk] 取基准数据，stock_list 须同时加载 ref_stk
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

    # tm 起始日须不晚于 Query 数据起点；Query() 全量自数据最早日起，故 tm 也设为最早
    my_tm = crtTM(Datetime(20160101), init_cash=100000,
                  cost_func=TC_FixedA2017())
    my_sys = get_part(f"{local_hub}.sys.相对动量-滚动", tm=my_tm)
    print(my_sys)

    # 运行时不指定日期：Query 全量，滚动窗口由系统内部按柱数自动前推
    my_sys.run(sm['sz000001'], Query(Datetime(20160101)))
    print(my_sys.tm)
    my_sys.tm.tocsv(os.path.dirname(os.path.abspath(__file__)))
    my_sys.performance()
    import matplotlib.pylab as plt
    plt.show()
