"""端到端测试：不依赖任何外部 API，全部跑在 mock 模式。

测试关注的是「编排是否正确」，而不是「模型答得好不好」——
这也是多智能体项目最该被测试的地方。
"""

from __future__ import annotations

import pytest

from xunwei.orchestrator.pipeline import XunweiPipeline
from xunwei.schemas import FoodieRequest, PlanStage, SpiceLevel


def make_request(**kwargs) -> FoodieRequest:
    base = dict(
        budget=8000,
        people=2,
        depart_city="北京",
        start_date="2026-05-01",
        end_date="2026-05-04",
        spice_level=SpiceLevel.MEDIUM,
        meals_per_day=3,
    )
    base.update(kwargs)
    return FoodieRequest(**base)


@pytest.mark.asyncio
async def test_full_pipeline_completes() -> None:
    state = await XunweiPipeline().run(make_request())
    assert state.stage == PlanStage.DONE
    assert state.city_pick and state.city_pick.chosen
    assert state.transit and state.stay and state.foodie
    # 5.1 到 5.4 共 4 天
    assert len(state.foodie.days) == 4
    assert state.foodie.eatery_count == 4 * 3


@pytest.mark.asyncio
async def test_same_city_is_never_recommended() -> None:
    state = await XunweiPipeline().run(make_request(depart_city="成都"))
    assert state.city_pick.chosen.city != "成都"


@pytest.mark.asyncio
async def test_spice_averse_user_not_sent_to_chongqing() -> None:
    """完全不吃辣的人，不该被推荐到重庆。"""
    state = await XunweiPipeline().run(
        make_request(spice_level=SpiceLevel.NONE, flavors=["粤菜"])
    )
    assert state.city_pick.chosen.city != "重庆"


@pytest.mark.asyncio
async def test_avoid_keyword_filters_dishes() -> None:
    """忌口「牛肉」时，不应出现含牛肉的招牌菜。"""
    state = await XunweiPipeline().run(
        make_request(city_hint="潮州", avoid=["牛肉"], spice_level=SpiceLevel.NONE)
    )
    assert state.city_pick.chosen.city == "潮州"
    for day in state.foodie.days:
        for meal in day.meals:
            text = " ".join(meal.eatery.signature) + " " + meal.eatery.name
            assert "牛肉" not in text


@pytest.mark.asyncio
async def test_over_budget_triggers_degrade_loop() -> None:
    """预算紧一点（但还在可行区间内）应触发降级，并且最终给出方案。"""
    state = await XunweiPipeline().run(make_request(budget=3400))
    assert state.stage == PlanStage.DONE
    assert state.adjust_round >= 1
    assert state.budget is not None


@pytest.mark.asyncio
async def test_impossible_budget_stops_early() -> None:
    """预算连最低成本都不够时，不该空转三轮，而要直接给出可执行建议。"""
    state = await XunweiPipeline().run(make_request(budget=1200))
    assert state.stage == PlanStage.DONE
    assert any("最低可行成本" in w for w in state.warnings)


@pytest.mark.asyncio
async def test_city_hint_is_respected() -> None:
    state = await XunweiPipeline().run(make_request(city_hint="西安"))
    assert state.city_pick.chosen.city == "西安"
