#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261109"


def part(period: int = 130, vcoef: float = 2.5, coef: float = 0.2):
    """
    资金流量指标（Volume Flow Indicator, VFI）

    源自 Markos Katsanos 的 Volume Flow Indicator。以典型价 hlc3 的变化方向
    作为资金流向，用波动带（cutoff）过滤噪声，仅当价格变动突破波动带时计入
    该方向的成交量；再按平均成交量归一化并做 3 期 EMA 平滑。

    计算步骤：
        hlc3    = (H + L + C) / 3
        MF      = hlc3 - REF(hlc3, 1)            # 典型价变动
        Vinter  = STDEV(LOG(hlc3) - LOG(REF(hlc3,1)), 30)   # 波动率
        Vave    = REF(MA(VOL, period), 1)        # 前一期平均成交量
        Cutoff  = coef * C * Vinter              # 波动带
        VC      = MIN(VOL, Vave * vcoef)         # 削峰后的成交量
        VCP     = MF >  Cutoff ?  VC :
                  MF < -Cutoff ? -VC : 0
        VFI     = EMA(SUM(VCP, period) / Vave, 3)

    取值围绕 0 波动，显著为正表示资金净流入，显著为负表示资金净流出。

    :param period: 采样周期（默认 130）
    :param vcoef: 成交量削峰系数（默认 2.5）
    :param coef: 波动带系数（默认 0.2）
    :return: VFI 指标
    """
    c = CLOSE()
    hlc3 = (HIGH() + LOW() + c) / 3
    last_hlc3 = REF(hlc3, 1)
    mf = hlc3 - last_hlc3
    vinter = STDEV(LOG(hlc3) - LOG(last_hlc3), 30)
    vave = REF(MA(VOL(), period), 1)
    cutoff = coef * c * vinter
    vc = MIN(VOL(), vave * vcoef)
    vcp = IF(mf > cutoff, vc, IF(mf < -cutoff, -vc, 0.0))
    ret = EMA(SUM(vcp, period) / vave, 3)
    ret.name = "VFI"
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

    stk = sm['sz000001']
    k = stk.get_kdata(Query(-300))
    vfi = part()
    x = vfi(k)
    print("VFI[-1]", round(x[-1], 3))

    import matplotlib.pyplot as plt
    ax1, ax2 = create_figure(2)
    k.plot(axes=ax1)
    x.plot(axes=ax2)
    plt.axhline(-20, color='r', linestyle='--')
    plt.show()
