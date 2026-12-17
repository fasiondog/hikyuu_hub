#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *
import math

author = "fasiondog"
version = "20261109"


def part(sell_month: int = 8, max_vi: float = 60.0, crit_vfi: float = -20.0,
         k_ratio: float = 1.5, atr_n: int = 15, vol_n: int = 25):
    """
    混合季节性做多入场信号。

    在季节窗口内（进入月 10 月 .. 卖出月前一个月 7 月）的**首个交易日**，
    且前一根 K 线波动闸门通过时买入。波动闸门（原策略 VolatC）：
        VFIatCrit = VFI > crit_vfi
        lowVolat  = (VIup < max_vi) or (ATRup < k_ratio * max_vi)
        VolatC    = VFIatCrit ? lowVolat : false
    闸门取前一根 K 线（[1]）。VIup/ATRup 为波动率代理与 ATR 相对近 vol_n 日
    最高值的百分比位置（原 volatility() 函数），A 股用已实现波动率代理替代 VIX。

    仅在季节首日判定一次，闸门不通过则该季度跳过（不做后续补入）。

    :param sell_month: 卖出月（默认 8）
    :param max_vi: 波动率上限阈值（默认 60）
    :param crit_vfi: VFI 临界阈值（默认 -20）
    :param k_ratio: ATR/VIX 比率（默认 1.5）
    :param atr_n: ATR 周期（默认 15）
    :param vol_n: 波动率相对位置窗口（默认 25）
    :return: part instance
    """

    def calculate(self, k):
        if len(k) < vol_n + 2:
            return
        c = CLOSE(k)
        logret = LOG(c) - REF(LOG(c), 1)
        vp = STDEV(logret, vol_n)
        vi_up = (vp / REF(HHV(vp, vol_n), 1) - 1.0) * 100.0
        atr = ATR(atr_n)(k)
        atr_up = (atr / REF(HHV(atr, vol_n), 1) - 1.0) * 100.0
        hlc3 = (HIGH(k) + LOW(k) + c) / 3
        last = REF(hlc3, 1)
        vinter = STDEV(LOG(hlc3) - LOG(last), 30)
        vave = REF(MA(VOL(k), 130), 1)
        cutoff = 0.2 * c * vinter
        vc = MIN(VOL(k), vave * 2.5)
        vcp = IF(hlc3 - last > cutoff, vc, IF(hlc3 - last < -cutoff, -vc, 0.0))
        vfi = EMA(SUM(vcp, 130) / vave, 3)

        prev = k[0].datetime
        for i in range(1, len(k)):
            cur = k[i].datetime
            first_day = (cur.year, cur.month) != (prev.year, prev.month)
            in_season = (cur.month >= 10) or (cur.month < sell_month)
            # 闸门取前一根 K 线 i-1
            vfi_prev = vfi[i - 1]
            vi_prev = vi_up[i - 1]
            atr_prev = atr_up[i - 1]
            ok = (not (isinstance(vfi_prev, float) and math.isnan(vfi_prev))
                  and vfi_prev > crit_vfi
                  and ((vi_prev < max_vi) or (atr_prev < k_ratio * max_vi)))
            if first_day and in_season and ok:
                self._add_buy_signal(cur)
            prev = cur

    ret = crtSG(calculate,
                params={"sell_month": sell_month, "max_vi": max_vi,
                        "crit_vfi": crit_vfi, "k_ratio": k_ratio,
                        "atr_n": atr_n, "vol_n": vol_n},
                name="买入混合季节性")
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
