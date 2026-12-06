"""命令行入口。

用法示例：
    python cli.py
    python cli.py --budget 6000 --people 2 --depart 北京 --start 2026-05-01 --end 2026-05-04
    python cli.py --city 潮州 --spice none --flavors 粤菜 小吃 --meals 4
    python cli.py --budget 3000 --people 3          # 故意超预算，看降级循环
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from loguru import logger

# 允许从项目根目录直接 python cli.py
sys.path.insert(0, str(Path(__file__).resolve().parent))

from xunwei.orchestrator.pipeline import XunweiPipeline  # noqa: E402
from xunwei.schemas import FoodieRequest, SpiceLevel  # noqa: E402
from xunwei.utils import money  # noqa: E402

SLOT_CN = {
    "breakfast": "早餐",
    "afternoon": "下午茶",
    "lunch": "午餐",
    "dinner": "晚餐",
    "late_night": "夜宵",
}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="寻味 · 多智能体美食行程规划")
    p.add_argument("--budget", type=float, default=8000, help="总预算（元），默认 8000")
    p.add_argument("--people", type=int, default=2, help="同行人数，默认 2")
    p.add_argument("--depart", type=str, default="北京", help="出发城市，默认 北京")
    p.add_argument("--city", type=str, default=None, help="指定目的地城市，留空由系统推荐")
    p.add_argument("--start", type=str, default="2026-05-01", help="出发日期 YYYY-MM-DD")
    p.add_argument("--end", type=str, default="2026-05-04", help="返程日期 YYYY-MM-DD")
    p.add_argument("--spice", type=str, default="medium",
                   choices=[s.value for s in SpiceLevel], help="辣度承受范围")
    p.add_argument("--flavors", type=str, nargs="*", default=[], help="口味标签，如 川菜 小吃")
    p.add_argument("--avoid", type=str, nargs="*", default=[], help="忌口，如 香菜 牛肉 海鲜")
    p.add_argument("--meals", type=int, default=3, choices=[2, 3, 4, 5], help="每天几顿")
    p.add_argument("--quiet", action="store_true", help="只打印结果，不打印运行日志")
    return p


def render(state) -> None:
    line = "─" * 58
    print(f"\n{line}\n🍜 寻味结果｜{state.stage.value}\n{line}")

    if state.city_pick and state.city_pick.chosen:
        c = state.city_pick.chosen
        print(f"\n📍 {c.city}（{c.province}）")
        print(f"   {c.highlight}")
        print(f"   招牌菜：{'、'.join(c.signature_dishes)}")
        print(f"   美食街：{'、'.join(c.food_streets)}")
        print(f"   推荐理由：{state.city_pick.reason}")
        others = [x.city for x in state.city_pick.candidates[1:]]
        if others:
            print(f"   备选：{'、'.join(others)}")

    if state.transit and state.transit.recommended_outbound:
        o = state.transit.recommended_outbound
        r = state.transit.recommended_inbound
        print(f"\n🚄 交通")
        print(f"   去程 {o.mode} {o.code}  {o.depart[11:]}→{o.arrive[11:]}  {money(o.price)}/人")
        if r:
            print(f"   返程 {r.mode} {r.code}  {r.depart[11:]}→{r.arrive[11:]}  {money(r.price)}/人")
        print(f"   交通合计：{money(state.transit.total_cost)}")

    if state.stay and state.stay.recommended:
        s = state.stay.recommended
        print(f"\n🛏  住宿")
        print(f"   {s.name}")
        print(f"   {money(s.nightly_price)}/晚 × {state.stay.nights} 晚 = {money(state.stay.total_cost)}")
        print(f"   步行到{s.area}约 {s.walk_to_food_street_min} 分钟，评分 {s.rating}")

    if state.foodie:
        print(f"\n🍽  每日探店（{state.foodie.eatery_count} 顿）")
        for day in state.foodie.days:
            print(f"\n   {day.date} ｜ {day.theme} ｜ {money(day.day_cost)}")
            for meal in day.meals:
                dishes = "、".join(meal.dishes)
                print(f"     {SLOT_CN.get(meal.slot, meal.slot):<4} {meal.eatery.name}"
                      f"（{meal.eatery.street}）{money(meal.cost)}  {dishes}")

    if state.budget:
        b = state.budget
        print(f"\n💰 预算")
        print(f"   交通 {money(b.transit_cost)}   住宿 {money(b.stay_cost)}   餐饮 {money(b.food_cost)}")
        print(f"   合计 {money(b.total_cost)} / 预算 {money(b.budget)}")
        print(f"   {'✅ 预算内，剩余 ' + money(b.remaining) if b.within_budget else '⚠️ 超预算 ' + money(b.over_amount)}")
        for s in b.suggestions:
            print(f"   · {s}")

    if state.adjust_round:
        print(f"\n🔁 触发降级 {state.adjust_round} 轮")

    if state.warnings:
        print(f"\n⚠️  提示")
        for w in state.warnings:
            print(f"   · {w}")

    print(f"\n{line}\n🧭 执行轨迹")
    for t in state.trace:
        print(f"   · {t}")
    print(f"{line}\n")


def main() -> None:
    args = build_parser().parse_args()
    logger.remove()
    if not args.quiet:
        logger.add(sys.stderr, level="INFO",
                   format="<green>{time:HH:mm:ss}</green> | <level>{level:<7}</level> | {message}")

    request = FoodieRequest(
        budget=args.budget,
        people=args.people,
        depart_city=args.depart,
        city_hint=args.city,
        start_date=args.start,
        end_date=args.end,
        spice_level=SpiceLevel(args.spice),
        flavors=args.flavors,
        avoid=args.avoid,
        meals_per_day=args.meals,
    )

    state = asyncio.run(XunweiPipeline().run(request))
    render(state)


if __name__ == "__main__":
    main()
