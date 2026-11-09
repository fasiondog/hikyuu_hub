#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"

_default_mm = MM_Nothing()
_default_tm = crtTM()


def part(ibs_grid=(30.0, 50.0, 70.0), hold_grid=(3, 4, 5),
         train_n: int = 500, test_n: int = 250,
         tm: TradeManager = _default_tm,
         mm: MoneyManagerBase = _default_mm, sp: SlippageBase = None):
    """
    IBS + 周线高点策略系统——滚动前推（walk-forward）版本。

    本系统**本身即用 `SYS_WalkForward` 构造**：内部把 IBS 阈值 × hold_days 的
    候选网格各组装为一条候选系统，运行时在滚动窗口内自动前推——每个窗口先在
    训练段评估各候选表现、选出最优者，再在紧随其后的验证段执行该候选，逐窗
    滚动。因此**不需要、也不应指定任何具体日期**：窗口只以柱数
    （`train_n`/`test_n`）刻画，对任意标的、任意起点都按其自身 K 线自动切段。

    候选信号（见 sg 部件，与 `IBS周线高点` 同源）：
        - 买入IBS周线低吸：周一 + 收盘<上周最后交易日收盘 + IBS<阈值
        - 卖出IBS周线持有：收盘>前一日最高 或 距买入成交满 hold_days 根

    网格默认 IBS 阈值 {30, 50, 70} × hold_days {3, 4, 5}，共 9 条候选；
    默认窗口 train_n=500 / test_n=250 根（日频约训练 2 年、验证 1 年）。

    **用法注意（重要）**：传入的执行账户 `tm` 的起始日须**不晚于**回测 `Query`
    的数据起点。选优器在训练段逐窗评估候选绩效、查询账户资金时，要求查询时刻
    ≥ `tm` 的 `lastDatetime`；若两者错位（如 `tm` 从 2018 起、而 `Query()` 全量
    自 1991 起），会触发
    `datetime must >= tm->lastDatetime ! (Performance.cpp:316)` 报错。用
    `Query()` 全量时 `tm` 起始设为数据最早日，用 `Query(Datetime(20180101))`
    时 `tm` 起始设为同日或更早即可。

    仅做多（原策略只做多），原策略无止损故不挂 ST。

    :param ibs_grid: IBS 入场阈值候选序列（0~100 标度）
    :param hold_grid: 距买入成交的平仓根数候选序列
    :param train_n: 滚动训练窗口柱数
    :param test_n: 滚动验证窗口柱数
    :param mm: 资金管理器（默认等仓 MM_Nothing）
    :param sp: 滑点
    :return: SYS instance（walk-forward 系统）
    """
    local_hub = get_current_hub(__file__)

    cand_list = []
    for ibs_th in ibs_grid:
        for hold_days in hold_grid:
            cand = get_part(f"{local_hub}.sys.IBS周线高点",
                            ibs_th=ibs_th, hold_days=hold_days,
                            mm=mm, sp=sp)
            cand_list.append(cand)

    ret = SYS_WalkForward(cand_list, tm=tm, train_len=train_n, test_len=test_n)
    ret.name = "IBS周线高点-滚动"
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
        "stock_list": ["sz000001"],
        "ktype_list": ["day"],
        "load_history_finance": False,
        "load_weight": False,
        "start_spot": False,
        "spot_worker_num": 1,
    }
    load_hikyuu(**options)

    local_hub = get_current_hub(__file__)
    update_hub(local_hub)

    # tm 起始日须不晚于 Query 数据起点；Query() 全量自数据最早日起，故 tm 也设为最早
    my_tm = crtTM(Datetime(19900101), init_cash=100000, cost_func=TC_FixedA2017())
    my_sys = get_part(f"{local_hub}.sys.IBS周线高点-滚动", tm=my_tm)
    print(my_sys)

    # 运行时不指定日期：Query 全量，滚动窗口由系统内部按柱数自动前推
    my_sys.run(sm['sz000001'], Query())
    print(my_sys.tm)
    my_sys.tm.tocsv(os.path.dirname(os.path.abspath(__file__)))
    my_sys.performance()
    import matplotlib.pylab as plt
    plt.show()
