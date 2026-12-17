#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *
import math

author = "fasiondog"
version = "20261109"


def part(sell_month: int = 8, max_vi: float = 60.0, crit_vfi: float = -20.0,
         vol_n: int = 25, vfi_ma_n: int = 10):
    """
    混合季节性平仓信号（季节 + 波动率 + 资金流量三类离场，任一触发即平）。

    1. 季节离场 Sseasonal：进入卖出月（默认 8 月）的第一个交易日。
    2. 波动率离场 Svol：VIup > 2 * max_vi（波动率相对位置翻倍），取前一根 K 线 [1]。
    3. 资金流量离场 Scrit：VFI 向下穿越 crit_vfi 且 VFI 的 vfi_ma_n 均线向下，取前一根 [1]。

    VIup 为已实现波动率代理相对近 vol_n 日最高值的百分比位置（A 股以已实现波动率
    代理替代 VIX）。仅做多方向；任一离场触发即产生卖出信号。

    :param sell_month: 卖出月（默认 8）
    :param max_vi: 波动率上限阈值（默认 60，波动离场阈值为其 2 倍）
    :param crit_vfi: VFI 临界阈值（默认 -20）
    :param vol_n: 波动率相对位置窗口（默认 25）
    :param vfi_ma_n: VFI 均线周期（默认 10）
    :return: part instance
    """

    def calculate(self, k):
        if len(k) < 135:
            return
        c = CLOSE(k)
        logret = LOG(c) - REF(LOG(c), 1)
        vp = STDEV(logret, vol_n)
        vi_up = (vp / REF(HHV(vp, vol_n), 1) - 1.0) * 100.0
        # VFI（period=130, vcoef=2.5, coef=0.2）
        hlc3 = (HIGH(k) + LOW(k) + c) / 3
        last = REF(hlc3, 1)
        mf = hlc3 - last
        vinter = STDEV(LOG(hlc3) - LOG(last), 30)
        vave = REF(MA(VOL(k), 130), 1)
        cutoff = 0.2 * c * vinter
        vc = MIN(VOL(k), vave * 2.5)
        vcp = IF(mf > cutoff, vc, IF(mf < -cutoff, -vc, 0.0))
        vfi = EMA(SUM(vcp, 130) / vave, 3)
        vfi10 = MA(vfi, vfi_ma_n)

        prev = k[0].datetime
        for i in range(1, len(k)):
            cur = k[i].datetime
            # 1) 季节离场：卖出月首日
            first_day = (cur.year, cur.month) != (prev.year, prev.month)
            s_seasonal = first_day and (cur.month == sell_month)

            # 2) 波动率离场（取前一根 i-1）
            vi_prev = vi_up[i - 1]
            s_vol = (not (isinstance(vi_prev, float) and math.isnan(vi_prev))
                     and vi_prev > 2.0 * max_vi)

            # 3) 资金流量离场（取前一根 i-1）：VFI 下穿 crit_vfi 且 VFI 均线向下
            vfi_i = vfi[i]
            vfi_p = vfi[i - 1]
            vfi10_i = vfi10[i]
            vfi10_p = vfi10[i - 1]
            s_crit = False
            if not (isinstance(vfi_i, float) and math.isnan(vfi_i)) and \
               not (isinstance(vfi_p, float) and math.isnan(vfi_p)) and \
               not (isinstance(vfi10_i, float) and math.isnan(vfi10_i)) and \
               not (isinstance(vfi10_p, float) and math.isnan(vfi10_p)):
                crossed_down = vfi_p >= crit_vfi and vfi_i < crit_vfi
                s_crit = crossed_down and (vfi10_i < vfi10_p)

            if s_seasonal or s_vol or s_crit:
                self._add_sell_signal(cur)
            prev = cur

    ret = crtSG(calculate,
                params={"sell_month": sell_month, "max_vi": max_vi,
                        "crit_vfi": crit_vfi, "vol_n": vol_n,
                        "vfi_ma_n": vfi_ma_n},
                name="卖出混合季节性")
    ret.set_param("alternate", False)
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

    sg = part()
    print(sg)

    stk = sm['sz000001']
    k = stk.get_kdata(Query(0))
    sg.to = k

    import matplotlib.pyplot as plt
    ax1, ax2 = create_figure(2)
    k.plot(axes=ax1)
    sg.plot(new=False, axes=ax2)
    plt.show()
