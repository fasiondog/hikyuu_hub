#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"

_default_mm = MM_Nothing()
_default_tm = crtTM()


def part(entry_days=range(1, 32), exit_days=(1,), train_n: int = 500, test_n: int = 250,
         tm: TradeManager = _default_tm, mm: MoneyManagerBase = _default_mm,
         sp: SlippageBase = None, st_p: float = None):
    """
    月度买入日期策略系统——滚动前推（walk-forward）版本。

    本系统**本身即用 `SYS_WalkForward` 构造**：把候选入场日网格（`entry_days`，
    默认每月 1~31 日）各组装为一条候选系统，运行时在滚动窗口内自动前推——每个
    窗口先在训练段评估各候选入场日的表现、选出最优者，再在紧随其后的验证段执行
    该候选，逐窗滚动。因此 `entry_day` 的选择由数据驱动、天然样本外，**无需手工
    指定具体某一天，也不需要指定日期**：窗口只以柱数（`train_n`/`test_n`）刻画，
    对任意标的、任意起点都按其自身 K 线自动切段。

    候选形态为买入持有（对齐原策略默认 `useExitDay=false`；原策略只做多、无止损
    故不挂 ST）。买入持有由系统级仓位规则实现（已持仓则忽略后续买入信号），故
    候选信号为「买入月度入场日 SG + 空卖出 SG」的组合：组合后为 C++ SignalBase，
    在 `SYS_WalkForward` 多候选克隆时原生可用（裸 Python 回调 SG 在多候选克隆时
    会因缺少 `_clone` 失败），且空卖出 SG 永不触发，语义仍等于买入持有。

    网格默认入场日 1~31，共 31 条候选；默认窗口 train_n=500 / test_n=250 根
    （日频约训练 2 年、验证 1 年）。默认选优器为 hikyuu 的账户年化收益最大。

    **用法注意（重要）**：传入的执行账户 `tm` 的起始日须**不晚于**回测 `Query`
    的数据起点。选优器在训练段逐窗评估候选绩效、查询账户资金时，要求查询时刻
    ≥ `tm` 的 `lastDatetime`；若 `tm` 起始晚于数据起点（例如 `tm` 从 2018 起、
    而 `Query()` 是全量自 1991 起），会触发
    `datetime must >= tm->lastDatetime ! (Performance.cpp:316)` 报错。因此用
    `Query()` 全量时，`tm` 起始应设为数据最早日（如 1990/最早交易日）；用
    `Query(Datetime(20180101))` 时，`tm` 起始日设为同日或更早即可。

    :param entry_days: 候选入场日序列（每月日，1~31）
    :param exit_days: 预留的候选离场日（当前候选形态为买入持有，不启用离场日）
    :param train_n: 滚动训练窗口柱数
    :param test_n: 滚动验证窗口柱数
    :param tm: 交易管理器（执行账户）
    :param mm: 资金管理器（默认等仓 MM_Nothing）
    :param sp: 滑点
    :param st_p: 固定百分比止损；None/不传则禁用
    :return: SYS instance（walk-forward 系统）
    """
    local_hub = get_current_hub(__file__)

    cand_list = []
    # 空卖出 SG（永不触发），与买入 SG 组合成 C++ SignalBase 以支持多候选克隆

    def _no_sell(self, k):
        pass
    empty_sell = crtSG(_no_sell, params={}, name="空卖出")
    for day in entry_days:
        sg_buy = get_part(f"{local_hub}.sg.买入月度入场日", entry_day=int(day))
        sg = sg_buy + empty_sell
        sg.set_param("alternate", False)
        st = ST_FixedPercent(st_p) if st_p is not None else None
        cand = SYS_Simple(tm=tm, sg=sg, mm=mm, sp=sp, st=st)
        cand.name = "月度买入日-候选%02d" % int(day)
        cand_list.append(cand)

    ret = SYS_WalkForward(cand_list, tm=tm, train_len=train_n, test_len=test_n)
    ret.name = "月度买入日-滚动"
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
    my_tm = crtTM(Datetime(20160101), init_cash=100000,
                  cost_func=TC_FixedA2017())
    my_sys = get_part(f"{local_hub}.sys.月度买入日-滚动", tm=my_tm)
    print(my_sys)

    # 运行时不指定日期：Query 全量，滚动窗口由系统内部按柱数自动前推
    my_sys.run(sm['sz000001'], Query(Datetime(20160101)))
    print(my_sys.tm)
    my_sys.tm.tocsv(os.path.dirname(os.path.abspath(__file__)))
    my_sys.performance()
    import matplotlib.pylab as plt
    plt.show()
