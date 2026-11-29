
#!/usr/bin/env python
# -*- coding:utf-8 -*-

from hikyuu import *

author = "fasiondog"
version = "20261114"

# ============================================================
# 主线板块识别 · 选股策略 (se)
# ------------------------------------------------------------
# 复刻 github.com/314405571-star/a-share-sentiment-cycle 的
# `_detect_main_sector`: 按行业涨停家数取 argmax + ≥3 家门控 + 50% 粘性。
#
# 与 ev/情绪周期 配套: 本部件负责「动态识别当前主线板块」,
# 识别出的板块 Block 交给 ev/情绪周期 做 L2 打分, 拼成完整闭环。
#
# 【为什么放在 se 而非 ev】
# 主线识别依赖: (a) 逐股行业归属 (b) 跨日 prev_main_sector 状态
# (c) 50% 粘性判定 —— 这些是「逐股归类 + 状态机」, INSUM 纯截面聚合
# 做不了动态主线切换, 故必须用逐股逻辑实现。
#
# 【实现状态 · 老实说明】
# 1. 逐股行业归属: 原项目用申万二级(缺失回退一级)。hikyuu 中股票所属
#    板块需用 Stock 的板块/分类 API。不同版本方法名可能为
#    stk.get_block()/stk.category/stk.belong_block 之类, 本地 hub 未验证,
#    故 _sector_of() 留出清晰接口, 请按你的 hikyuu 版本补一行实现。
# 2. 未实际运行(缺 hikyuu 环境/数据)。
# 3. 阈值 sector_min_count=3 / hold_ratio=0.5 来自原项目, 未经回测。
# 4. 仅研究与教学, 非投资建议。
# ============================================================


def _sector_of(stk):
    """
    取单只股票的行业(板块)名。对应原项目的申万二级(缺失回退一级)。

    TODO(按本地 hikyuu 版本确认接口): 不同版本 Stock 的板块 API 命名不一,
    常见候选:
        stk.get_block("申万二级")        # 若有申万板块分类
        stk.belong_block(...)            # 所属 Block 列表
        stk.category / stk.get_category()
    请用你环境里的实际方法返回一个行业名字符串; 取不到返回 None。
    建议优先申万二级, 为空再回退申万一级。
    """
    # 占位实现: 请替换为你的 hikyuu 版本实际可用的行业取法
    return None


def detect_main_sector(blk, prev_sector, query=Query(-5),
                       sector_min_count=3, hold_ratio=0.5):
    """
    识别当前主线板块。纯 python 状态逻辑, 复刻原项目 `_detect_main_sector`。

    规则:
      1) 逐股统计近 1 根 K 线是否涨停(ISLIMITUP), 按 _sector_of() 行业分组计数。
      2) 取涨停家数最多的行业为候选主线(argmax)。
      3) 门控: 候选主线涨停家数 >= sector_min_count 才有效, 否则返回 None。
      4) 粘性: 若上一日已有主线 prev_sector, 且其今日涨停数 >= 最高板块 *
         hold_ratio, 则让它继续留任(防止单日新板块乱跳)。
      5) 无任何板块达标 -> 返回 (None, 0)。

    :param blk: hikyuu Block, 股票池(建议全A+创业+科创+北交所)。
    :param prev_sector: str 或 None, 上一交易日的在位主线板块名。
    :param query: hikyuu Query, 取数区间(至少 2 根以取昨日), 默认近 5。
    :param int sector_min_count: 主线最少涨停家数门控, 默认 3。
    :param float hold_ratio: 在位主线留任所需保持的最高板块比例, 默认 0.5。
    :return: (主线板块名 或 None, 该板块涨停家数); 无主线返回 (None, 0)。
    :rtype: tuple
    """
    # ---- 1) 逐股: 今日/昨日是否涨停, 并按行业聚合计数 ----
    today_cnt = {}      # {行业名: 今日涨停家数}
    for stk in blk:
        sector = _sector_of(stk)
        if sector is None:
            continue
        k = stk.get_kdata(query)
        if len(k) < 1:
            continue
        if ISLIMITUP()(k)[-1]:              # 今日是否涨停
            today_cnt[sector] = today_cnt.get(sector, 0) + 1

    if not today_cnt:
        return (None, 0)

    # ---- 2) argmax ----
    top_sector = max(today_cnt, key=today_cnt.get)
    top_cnt = today_cnt[top_sector]

    # ---- 3) 门控: 不足 sector_min_count 视为无主线 ----
    if top_cnt < sector_min_count:
        return (None, 0)

    # ---- 4) 粘性: 在位主线仍达最高板块的 hold_ratio 则留任 ----
    if prev_sector is not None and prev_sector in today_cnt:
        if today_cnt[prev_sector] >= top_cnt * hold_ratio:
            return (prev_sector, today_cnt[prev_sector])

    # ---- 5) 否则切换为新 argmax 主线 ----
    return (top_sector, top_cnt)


def part(query=Query(-5), sector_min_count=3, hold_ratio=0.5):
    """
    主线板块识别选股部件(接口占位)。

    真正复刻「行业聚合 + ≥3 门控 + 50% 粘性 + prev_sector 状态」需逐日驱动,
    由策略或外部脚本在每日开盘/收盘调用 detect_main_sector(blk, prev_sector),
    并把返回的主线板块名持久化(如写入 JSON), 作为下一日的 prev_sector。

    本部件的 part() 返回一个占位信号部件, 便于 hub 的 create/testall 流程跑通;
    实际主线识别请调用上面的 detect_main_sector()。返回的信号为空实现。

    :param query: 取数区间, 默认近 5 日。
    :param int sector_min_count: 主线最少涨停家数门控, 默认 3。
    :param float hold_ratio: 在位主线留任保持比例, 默认 0.5。
    """
    local_hub = get_current_hub(__file__)

    # 占位信号: 主线识别是逐日状态机, 不适合塞进无状态的指标信号;
    # 这里返回一个恒不触发的 SE_Signal 以满足 hub 部件接口。
    from hikyuu import SE_Signal
    se = SE_Signal()
    se.name = "主线板块识别"
    return se


if __name__ == '__main__':
    # 执行 testall 命令时，会多传入一个参数，防止测试时间过长
    if len(sys.argv) > 1:
        se = part()
        print(se)
        exit(0)

    local_hub = get_current_hub(__file__)
    update_hub(local_hub)

    from hikyuu.interactive import *

    # 全市场股票池
    stks = [s for s in sm if s.type in (constant.STOCKTYPE_A,
                                        constant.STOCKTYPE_A_BJ,
                                        constant.STOCKTYPE_GEM,
                                        constant.STOCKTYPE_START) and s.valid]
    blk = Block()
    blk.add(stks)

    # 演示逐日驱动主线识别(需先补全 _sector_of 才能真正跑通)
    prev = None
    sector, cnt = detect_main_sector(blk, prev, query=Query(-5))
    print(f"当前主线板块: {sector}  涨停家数: {cnt}")
