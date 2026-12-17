
#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *
from hikyuu.interactive import *

author = "fasiondog"
version = "20261114"

# ============================================================
# 情绪周期 · 主控策略脚本 (PF/AF/SYS)
# ------------------------------------------------------------
# 算法本意: 情绪档位控制「总仓位」, 内置 AF 自带该参数, 无需自定义 AF。
#
#   part/se/主线板块识别  -> detect_main_sector() 识别当前主线板块
#        (逐股行业聚合 + ≥3 门控 + 50% 粘性 + prev_sector 状态)
#        ↓ 主线板块 Block
#   part/ev/情绪周期      -> L1+L2 截面情绪分 -> 档位 T0-T5 -> 总仓位上限
#        ↓ total (0%~90%)
#   PF_Simple 的 AF(EQUAL WEIGHT) 每日 set_param("max_total_position", total)
#        ↓
#   SE 选标的, PF 每日(adjust_cycle=1)按情绪档位调仓
#
# 【关键实现 · 实测确认】
# 内置 AF_EqualWeight / AF_FixedWeight 自带公共参数(已用 have_param 实测):
#   max_total_position : 组合总仓位上限(0,1], 默认 1.0  ← 情绪档位映射到这里
#   max_single_position: 单标的仓位上限(0,1], 默认 1.0
#   fixed_amount       : 固定金额(默认 0)
#   adjust_running_sys : 是否调整运行中的子系统(默认 True)
# 因此每日只需: af.set_param("max_total_position", total)。T0/T1 时 total=0
# 即空仓, 由 PF 的零额度清仓机制自动处理, 不必自定义 AF 子类。
#
# 【依赖的待补实现】
# - part/se/主线板块识别 的 _sector_of(): 逐股行业归属, 需按本地 hikyuu 版本补一行。
# - ev/情绪周期 应归位到 part/ev/情绪周期/, 本脚本按归位后路径引用。
# - 本脚本未实际运行(缺行情数据); AF 参数已实测, 其余逻辑待验证。
# - 阈值来自原项目经验, 未经回测; 仅研究与教学, 非投资建议。
# ============================================================

# 情绪档位 -> 单标的仓位上限(与 ev/情绪周期 的 position_tier 对齐)
TIER_SINGLE = {
    "T5": 0.25, "T4": 0.20, "T3": 0.10, "T2": 0.05,
    "T1": 0.0, "T0": 0.0,
}


def build_sentiment_pf(tm, stks, ref_stk=None,
                       sentiment_score=5.0,
                       adjust_cycle=1,
                       se_name="se.最低单因子",
                       se_params=None):
    """
    构造情绪周期驱动的组合策略(PF)。

    流程:
      1) SE: 选标的(默认用最低单因子, 可替换)
      2) AF: 用内置 AF_EqualWeight, 靠 max_total_position/max_single_position
             承载情绪档位的仓位上限(不自定义 AF)
      3) PF: PF_Simple 每日调仓(adjust_cycle=1)

    :param TradeManager tm: 账户管理
    :param list stks: 候选标的列表(SE 从中选)
    :param Stock ref_stk: 参考指数(默认沪深300), 用于情绪打分对齐
    :param float sentiment_score: 初始情绪分(每日开盘前更新)
    :param int adjust_cycle: 调仓周期, 默认 1(每日)
    :param str se_name: SE 部件名, 默认最低单因子
    :param dict se_params: SE 部件参数(可选)
    :return: (PF_Simple 实例, 使用的 AF)
    """
    # ---- SE: 选标的 ----
    if se_params is None:
        se_params = {}
    my_se = get_part(f"default.{se_name}", **se_params)
    my_se.add_stock_list(stks)

    # ---- AF: 用内置 AF, 总仓位由 max_total_position 承载 ----
    # 实测: AF_EqualWeight 无自定义接口, 但带 max_total_position/max_single_position。
    # 初始按 sentiment_score 设一次, 之后每日由 daily_update_sentiment 刷新。
    from part.ev.情绪周期.part import position_tier
    tier, single, total = position_tier(sentiment_score)
    my_af = AF_EqualWeight()
    my_af.set_param("max_total_position", total)
    my_af.set_param("max_single_position", single)

    # ---- PF: 每日调仓 ----
    my_pf = PF_Simple(tm=tm, af=my_af, se=my_se,
                      adjust_cycle=adjust_cycle, adjust_mode="query")
    my_pf.name = "情绪周期组合"
    return my_pf, my_af


def daily_update_sentiment(pf, af, blk_all, ref_stk, prev_sector, query=Query(-250)):
    """
    每日更新情绪分并刷新 AF 的仓位上限。

    流程:
      1) 主线板块识别
      2) 情绪打分(ev 对主线板块打分, 对齐大盘指数时间轴)
      3) 把档位的 total/single 写进内置 AF 的 max_total_position/max_single_position
      4) PF 下一次调仓(adjust_cycle=1 即次日)按新档位分配

    :param PF_Simple pf: 组合策略实例(用于取 af)
    :param AllocateFundsBase af: 组合使用的 AF(内置 AF_EqualWeight)
    :param Block blk_all: 全市场股票池
    :param Stock ref_stk: 大盘指数
    :param str prev_sector: 上一日主线板块名(状态)
    :param Query query: 取数区间
    :return: (score, tier, total_pos, main_sector, new_prev_sector)
    """
    # ---- 1) 主线板块识别 ----
    from part.se.主线板块识别.part import detect_main_sector
    main_sector, _cnt = detect_main_sector(blk_all, prev_sector, query=Query(-5))

    # ---- 2) 情绪打分 ----
    from part.ev.情绪周期.part import part as sentiment_part, position_tier
    target_blk = blk_all
    if main_sector is not None:
        # 建议用主线板块成分 Block; hikyuu 取板块 Block 见 se 部件注释
        target_blk = blk_all      # 占位: 有主线时替换为主线板块 Block
    ev = sentiment_part(block=target_blk, query=query)

    k = ref_stk.get_kdata(query)
    x = ev(k)
    score = float(x[-1]) if len(x) > 0 else 0.0

    # ---- 3) 情绪分 -> 档位 -> 写入内置 AF 的总/单仓位参数 ----
    tier, single, total = position_tier(score)
    af.set_param("max_total_position", total)
    af.set_param("max_single_position", single)

    # ---- 4) 返回结果 ----
    new_prev_sector = main_sector if main_sector is not None else prev_sector
    return score, tier, total, main_sector, new_prev_sector


if __name__ == "__main__":
    import os
    import sys
    if sys.platform == "win32":
        os.system("chcp 65001")

    # 仅加载测试需要的数据, 请按需修改
    options = {
        "stock_list": ["sh000001"],
        "ktype_list": ["day"],
        "load_history_finance": False,
        "load_weight": False,
        "start_spot": False,
        "spot_worker_num": 1,
    }
    load_hikyuu(**options)

    # 构造账户
    tm = crtTM(Datetime(2020, 1, 1), init_cash=1000000)

    # 候选标的池(示例: 全 A)
    from hikyuu.interactive import block_a
    stks = list(block_a)

    # 构造组合策略
    pf, af = build_sentiment_pf(tm, stks, ref_stk=sm["sh000001"],
                                sentiment_score=6.0, adjust_cycle=1)

    # 逐日驱动(真实使用请循环每个交易日, 并持久化 prev_sector/prev_l2)
    prev_sector = None
    blk_all = Block()
    blk_all.add(list(block_a))

    score, tier, total, main_sector, prev_sector = daily_update_sentiment(
        pf, af, blk_all, sm["sh000001"], prev_sector)
    print(f"情绪分: {score:.2f}  档位: {tier}  "
          f"总仓位上限: {total:.0%}  主线: {main_sector}")

    # 运行组合策略
    pf.run()
    print("组合策略运行完成")
    print(tm.performance())
