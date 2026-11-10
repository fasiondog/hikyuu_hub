#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"

_default_mm = MM_Nothing()
_default_tm = crtTM()


def part(n_grid=(5, 10, 20), band_n_grid=(120, 250),
         buy_pct_grid=(0.85, 0.9, 0.95), sell_pct: float = 0.3,
         ref_stk: str = "sh000001", train_n: int = 500, test_n: int = 250,
         tm: TradeManager = _default_tm, mm: MoneyManagerBase = _default_mm,
         sp: SlippageBase = None):
    """
    比较相对强度策略系统——滚动前推（walk-forward）版本（独立系统）。

    与非滚动的 `sys.比较相对强度` 分离：本系统用 `SYS_WalkForward` 把
    强弱比平滑周期 `n` × 归一化窗口 `band_n` × 超买阈值 `buy_pct` 的候选网格各
    组装为一条候选系统，运行时逐窗在训练段选优、验证段执行。sell_pct 固定
    （出场用回调线，不参与选优）。基准指数 `ref_stk` 透传给各候选。

    默认网格 3 × 2 × 3 = 18 条候选；窗口 train_n=500 / test_n=250 根。
    归一化 band 见 sg 部件说明（A 股重标定，固定阈值不可用）。

    **用法注意**：`tm` 起始日须不晚于回测 `Query` 数据起点。

    :param n_grid: 强弱比平滑 MA 周期候选
    :param band_n_grid: 归一化窗口候选（根）
    :param buy_pct_grid: 超买阈值候选（归一化 0~1）
    :param sell_pct: 超卖阈值（固定）
    :param ref_stk: 基准指数代码
    :param train_n: 滚动训练窗口柱数
    :param test_n: 滚动验证窗口柱数
    :param tm: 执行账户
    :param mm: 资金管理器
    :param sp: 滑点
    :return: SYS instance（walk-forward 系统）
    """
    local_hub = get_current_hub(__file__)

    cand_list = []
    for n in n_grid:
        for band_n in band_n_grid:
            for buy_pct in buy_pct_grid:
                cand = get_part(f"{local_hub}.sys.比较相对强度",
                                n=n, band_n=band_n, buy_pct=buy_pct,
                                sell_pct=sell_pct, ref_stk=ref_stk,
                                mm=mm, sp=sp)
                cand_list.append(cand)

    ret = SYS_WalkForward(cand_list, tm=tm, train_len=train_n, test_len=test_n)
    ret.name = "比较相对强度-滚动"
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

    # 示例：平安银行，2016 年起前复权日线。walk-forward 候选网格
    # n{5,10,20} × band_n{120,250} × buy_pct{0.85,0.9,0.95} = 18 条，
    # 每窗在训练段选优、验证段执行，逐窗滚动，全程有实际成交。
    # 注：茅台在本 train500/test250 配置下会触发 walk-forward 首窗垄断
    # （见 S3-01 v37 / S3-02 v38），故示例选成交稳定的平安银行。
    my_tm = crtTM(Datetime(20160101), init_cash=100000,
                  cost_func=TC_FixedA2017())
    my_sys = get_part(f"{local_hub}.sys.比较相对强度-滚动", tm=my_tm)
    print(my_sys)

    stk = sm['sz000001']
    my_sys.run(stk, Query(Datetime(20160101)))
    print("成交记录数:", len(list(my_sys.tm.get_trade_list())))
    print(my_sys.tm)
    my_sys.performance()

    from matplotlib import pyplot as plt
    plt.show()
