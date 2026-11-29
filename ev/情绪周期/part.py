
#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *
from hikyuu.interactive import *

author = "fasiondog"
version = "20261114"

# ============================================================
# 情绪周期 · 市场环境判定策略 (ev)
# ------------------------------------------------------------
# 思路来源: github.com/314405571-star/a-share-sentiment-cycle
# 目标: 尽量对齐原项目的 L2 四分项打分体系(tier/fry/promote/face),
#       总分夹到 0-13, 再叠 L1 与「退潮两天确认」。
#
# 用到的 hikyuu 内建指标(均已核实):
#   ISLIMITUP/ISLIMITDOWN : 按各板块现行涨跌幅判定(主板10%/创业·科创20%/
#                           北交所30%/ST5%), 修掉原项目写死10%的硬伤。
#   INSUM(block,query,ind,0): 对全市场逐日截面累加, 得到各条件家数序列。
#   MA/REF: 在 INSUM 输出序列上算滚动基线 -> 实现原项目的
#           「炸板率/晋级率相对20日基线的偏离」而非绝对值。
# ev 不依赖任何单只 K 线: 签名只收 block + query。
#
# 【相对原项目仍有的简化, 使用前须知】
# 1. 板块归属: 原项目先识别主线板块再在板块内打分(带滞后 hysteresis)。
#    INSUM 只能给全市场/指定 block 聚合, 无法在纯 INSUM 里做「动态主线
#    板块识别+切换」。本版在传入的 block(建议=当前主线板块的 Block)上
#    打 L2 分; 若 block=全市场则退化为「全市场情绪宽度」。主线识别与
#    滞后需在上游(se 选股/外部脚本)完成。
#    建议接受: block 建议接收 part/se/主线板块识别 的 detect_main_sector()
#    产出的主线板块 Block(逐日更新, 带粘性/门控), 以贴近原项目主线语义;
#    也可按需直接传全市场 Block 做宽度打分。
# 2. 跨日状态机: 原项目把 fry_rate_seq/promote_rate_seq 存 JSON, 今日值
#    先比基线再追加(防自我强化)。本版改用 MA(基线窗口) 在 INSUM 序列上
#    直接取基线, 无需持久化, 但因此无法完全复刻「先比后追加」的细节。
# 3. 晋级率分母: 原项目是「昨日封板家数」的精确逐日比率; 本版用
#    「昨日封板且今日再封板」的截面家数近似分子, 分母用 REF(昨日封板)。
# 4. 阈值取自原项目经验, 未经回测; 仅研究与教学, 非投资建议。
# ============================================================


# ---------------- 单股逐日布尔条件(喂给 INSUM) ----------------
def _attempted_board_ge3():
    """今日「尝试3板」(炸板率分子/分母用): 近3日含今日封死涨停, 或今日炸板
    且前2日连续涨停。近似原项目的 attempted_board_number >= 3。"""
    sealed3 = EVERY(ISLIMITUP(), 3)
    broke_attempt3 = _break_up() & EVERY(ISLIMITUP() | _break_up(), 2)
    return sealed3 | broke_attempt3


def _break_up():
    """炸板: 盘中最高价触及当日涨停价(昨收*1.1), 收盘未封住。"""
    lu_price = REF(CLOSE, 1) * 1.10
    touched = HIGH >= lu_price - lu_price * 0.0005
    return touched & (~ISLIMITUP())


def _promoted():
    """晋级(昨日封板 且 今日仍封板) -> 晋级率分子。"""
    return ISLIMITUP() & REF(ISLIMITUP(), 1)


def _promoted_base():
    """昨日封板(含今日炸板) -> 晋级率分母的截面近似。"""
    return REF(ISLIMITUP(), 1) | _break_up()


def _high_face(burst_window=20, burst_min=5, pullback=0.08):
    """高位大面: 近 burst_window 日涨停>=burst_min 的热票, 自最高点回落>=pullback。"""
    is_hot = SUM(ISLIMITUP(), burst_window) >= burst_min
    give_back = (HIGH - CLOSE) / HIGH
    return is_hot & (give_back >= pullback)


def _sky_floor(burst_window=20, burst_min=5):
    """天地板: 热票一日内从涨停打到跌停。"""
    is_hot = SUM(ISLIMITUP(), burst_window) >= burst_min
    return is_hot & ISLIMITDOWN() & _high_face(burst_window, burst_min, 0.08)


# ---------------- 仓位分层(与原项目对齐) ----------------
POSITION_TIERS = (
    (11.0, 0.25, 0.90, "T5"),
    (8.0, 0.20, 0.70, "T4"),
    (5.0, 0.10, 0.30, "T3"),
    (2.0, 0.05, 0.10, "T2"),
)


def part(block=None, query=Query(-250),
         systemic_drop=-0.025,
         baseline_window=20,
         burst_window=20, burst_min=5, pullback=0.08,
         sector_min_count=3, drop_ratio_th=1.2,
         small_sample=2,
         ebb_hi=7.0, ebb_lo=6.0,
         l2_cap=13.0):
    """
    情绪周期市场环境判定(全截面统计, 不依赖任何单只 K 线)。

    L2 四分项(对齐原项目, 总分夹 0-13):
      tier   (满分4): >=4连板家数 >=3 -> 4分; >=1 -> 2分; 否则 0
      fry    (满分4): 炸板率(高板)相对20日基线, 低于基线 -> 4分;
                       小样本(高板股<small_sample)不给满分 -> 上限2分
      promote(满分3): 晋级率相对20日基线, 偏离>=0 -> 2分; 偏离>=-0.20 -> 1分
      face   (满分3): 高位大面=0 -> 3分; 出现天地板额外惩罚
    L1 叠加: 跌停/涨停比 > 阈值、或系统性跌停占优 -> 直接压为负分(空仓区间)。
    退潮确认: 前一日 L2 >= ebb_hi 且今日 L2 < ebb_lo -> 判定退潮(压负分)。

    逐日输出情绪分:
      高  -> 情绪扩张(T4/T5, 进攻); 中 -> 中性(T2/T3, 防守);
      <=0 -> 系统性风险/退潮(T0/T1, 空仓)。

    :param block: hikyuu Block。建议传入由 part/se/主线板块识别 的
                  detect_main_sector() 产出的「当前主线板块」Block, 以贴近
                  原项目的 L2 主线语义; 若传全市场 Block, 则退化为「全市场
                  情绪宽度」打分(此时 face 计数与主线语义不一致, 见已知局限)。
                  传 None 时在 __main__ 中构造全市场。
    :param query: hikyuu Query, 取数区间, 默认近 250 日。
    :param float systemic_drop: 备用指数跌幅阈值(截面未直接用)。
    :param int baseline_window: 炸板率/晋级率的滚动基线窗口, 默认 20。
    :param int burst_window: 热票涨停回看窗口, 默认 20。
    :param int burst_min: 热票最少涨停次数, 默认 5。
    :param float pullback: 高位大面回落阈值, 默认 0.08。
    :param int sector_min_count: 主线/梯队最少家数门控, 默认 3。
    :param float drop_ratio_th: 跌停/涨停比空头占优阈值, 默认 1.2。
    :param int small_sample: 炸板率小样本保护阈值, 默认 2。
    :param float ebb_hi: 退潮确认的前一日 L2 高位阈值, 默认 7.0。
    :param float ebb_lo: 退潮确认的今日 L2 低位阈值, 默认 6.0。
    :param float l2_cap: L2 总分上限, 默认 13.0。
    :return: 情绪周期市场环境判定部件(逐日情绪分序列)
    :rtype: hikyuu.indicator.Indicator
    """
    blk = block

    # ---------- L1: 涨跌停广度(截面) ----------
    lu_cnt = INSUM(blk, query, ISLIMITUP(), 0)
    ld_cnt = INSUM(blk, query, ISLIMITDOWN(), 0)
    drop_ratio = ld_cnt / IF(lu_cnt <= 0, 1.0, lu_cnt)
    bear_advantage = IF(drop_ratio > drop_ratio_th, 1.0, 0.0)

    # ---------- L2 分项: 各条件家数 ----------
    # tier: >=4 连板家数
    tier4_cnt = INSUM(blk, query, EVERY(ISLIMITUP(), 4), 0)
    # 高板股家数(尝试>=3板), 用于炸板率与小样本保护
    high_board_cnt = INSUM(blk, query, _attempted_board_ge3(), 0)
    # 炸板(高板)家数 -> 炸板率分子
    break_cnt = INSUM(blk, query, _break_up() & _attempted_board_ge3(), 0)
    # 晋级: 分子/分母
    promo_num = INSUM(blk, query, _promoted(), 0)
    promo_den = INSUM(blk, query, _promoted_base(), 0)
    # 高位大面 / 天地板
    face_cnt = INSUM(blk, query, _high_face(burst_window, burst_min, pullback), 0)
    sf_cnt = INSUM(blk, query, _sky_floor(burst_window, burst_min), 0)

    # ---------- L2.1 tier (满分4) ----------
    tier_score = IF(tier4_cnt >= sector_min_count, 4.0,
                    IF(tier4_cnt >= 1, 2.0, 0.0))

    # ---------- L2.2 fry 炸板率 (满分4, 相对基线 + 小样本保护) ----------
    fry_rate = break_cnt / IF(high_board_cnt <= 0, 1.0, high_board_cnt)
    fry_base = MA(fry_rate, baseline_window)            # 滚动20日基线
    # 小样本保护: 高板股不足 small_sample 时炸板率无信息量, 上限压到 2 分
    fry_full = IF(high_board_cnt < small_sample, 2.0,
                  IF(fry_rate <= fry_base, 4.0, 0.0))

    # ---------- L2.3 promote 晋级率 (满分3, 相对基线) ----------
    promote_rate = promo_num / IF(promo_den <= 0, 1.0, promo_den)
    promo_base = MA(promote_rate, baseline_window)
    promo_dev = promote_rate - promo_base
    promote_score = IF(promo_dev >= 0.0, 3.0,
                       IF(promo_dev >= -0.20, 1.0, 0.0))

    # ---------- L2.4 face 高位股惩罚 (满分3, 天地板加罚) ----------
    face_score = 3.0 - IF(face_cnt >= 1, 1.0, 0.0) * 1.0 \
                 - IF(face_cnt >= 3, 1.0, 0.0) * 1.0 \
                 - sf_cnt * 1.0

    # ---------- L2 总分(夹 0-13) ----------
    l2 = tier_score + fry_full + promote_score + face_score
    l2 = IF(l2 < 0.0, 0.0, IF(l2 > l2_cap, l2_cap, l2))

    # ---------- 退潮两天确认: 昨日>=ebb_hi 且今日<ebb_lo ----------
    prev_l2 = REF(l2, 1)
    is_ebb = IF((prev_l2 >= ebb_hi) & (l2 < ebb_lo), 1.0, 0.0)

    # ---------- 系统性风险门控 ----------
    is_risk_off = IF((ld_cnt > lu_cnt * drop_ratio_th) & (ld_cnt >= sector_min_count),
                     1.0, 0.0)

    # ---------- 合成: 系统性风险/退潮 -> 压负分; 否则 L2 为主 ----------
    sentiment = IF((is_risk_off > 0.5) | (is_ebb > 0.5), -1.0, l2)

    ret = sentiment
    ret.name = "情绪周期"
    return ret


def position_tier(score):
    """情绪分 -> 仓位档位(对齐原项目 T0-T5)。"""
    if score < 0:
        return ("T0", 0.0, 0.0)
    for cut, single, total, name in POSITION_TIERS:
        if score >= cut:
            return (name, single, total)
    return ("T1", 0.0, 0.0)


if __name__ == '__main__':
    if len(sys.argv) > 1:
        ev = part()
        print(ev)
        exit(0)

    local_hub = get_current_hub(__file__)
    update_hub(local_hub)

    from hikyuu.interactive import *

    # 全市场股票池: 主板 A + 北交所 + 创业板 + 科创板
    stks = [s for s in sm if s.type in (constant.STOCKTYPE_A,
                                        constant.STOCKTYPE_A_BJ,
                                        constant.STOCKTYPE_GEM,
                                        constant.STOCKTYPE_START) and s.valid]
    blk = Block()
    blk.add(stks)

    ev = part(block=blk)
    s = sm['sh000001']
    k = s.get_kdata(Query(-250))
    x = ev(k)
    print(x)

    last = x[-1]
    print(f"情绪分: {last:.2f}  仓位档位: {position_tier(last)}")

    x.plot()
    import matplotlib.pyplot as plt
    plt.show()
