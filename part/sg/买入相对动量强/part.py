#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261110"


def diff_ind(loopback_n: int, ma_n: int, ref_stk: str):
    """相对动量差 indicator：个股动量 MA − 基准动量 MA。

    动量 = (close − close[loopback_n]) / close × 100；各自做 ma_n 周期 SMA。
    基准指数 ref_stk 经 CONTEXT 锁到独立 context，再随标的 KData 轴对齐
    （指数停市/标的停牌处按前值填充，由 hikyuu 内核完成，无需逐根循环）。
    返回差值 indicator（>0 个股强于大盘、<0 弱于大盘），尚未绑 KData。
    """
    momentum = (CLOSE() - REF(CLOSE(), loopback_n)) / CLOSE() * 100.0
    stock_ma = MA(momentum, ma_n)                       # 个股轴
    ref_ma = CONTEXT(MA(momentum, ma_n), sm[ref_stk])   # 基准独立 context，随标的轴对齐
    return stock_ma - ref_ma


def part(loopback_n: int = 40, ma_n: int = 10, ref_stk: str = "sh000001"):
    """
    相对动量策略——入场信号。

    个股动量高于基准指数动量时买入，赚个股相对大盘的超额。动量取
    `(close - close[loopback_n]) / close * 100`（loopback_n 根前的收益率），
    各自做 `ma_n` 周期 SMA 平滑；当个股动量 SMA 高于指数动量 SMA 时买入。

    基准指数通过 `ref_stk` 指定（默认 sh000001 上证指数），用 `CONTEXT` 把基准
    动量 MA 锁到独立 context，再随标的交易日轴对齐（停市处填前值），全程用
    indicator 表达，不在 Python 侧逐根循环。单边信号（仅买入），与出场 SG 在
    系统内 `alternate` 配对。

    :param loopback_n: 动量回看窗口（根）
    :param ma_n: 动量平滑 MA 周期
    :param ref_stk: 基准指数代码
    :return: part instance
    """
    diff = diff_ind(loopback_n, ma_n, ref_stk)
    ret = SG_OneSide(diff > 0, True)
    ret.name = "买入相对动量强"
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

    sg = part()
    print(sg)

    stk = sm['sz000001']
    k = stk.get_kdata(Query(Datetime(20180101)))
    sg.to = k
    print('buy signals:', len(list(sg.get_buy_signal())))

    import matplotlib.pyplot as plt
    plt.show()
