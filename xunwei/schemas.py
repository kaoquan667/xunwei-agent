"""数据模型：定义 Agent 之间流转的全部结构。

为什么单独抽一层？
  多智能体系统里最容易出问题的不是模型，而是「数据契约」。
  每个 Agent 都有明确的输入（读 state 的哪几个字段）和输出（写 state 的哪几个字段），
  用 Pydantic 定义后，字段类型、单位、必填与否都能在运行时被校验住。

约定：
  - 金额统一 float，单位人民币元；
  - 日期统一 "YYYY-MM-DD" 字符串；
  - 评分统一 0-10；辣度统一 0-10。
"""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ━━━━━━━━━━━━━━━━━━ 枚举 ━━━━━━━━━━━━━━━━━━


class SpiceLevel(str, Enum):
    """能吃多辣。"""

    NONE = "none"      # 完全不吃辣
    MILD = "mild"      # 微辣
    MEDIUM = "medium"  # 中辣
    HOT = "hot"        # 无辣不欢


SPICE_CAP = {
    SpiceLevel.NONE: 2.0,
    SpiceLevel.MILD: 4.5,
    SpiceLevel.MEDIUM: 7.0,
    SpiceLevel.HOT: 10.0,
}


class BudgetTier(str, Enum):
    """消费档位，决定餐标与住宿的基准系数。"""

    ECONOMY = "economy"
    COMFORT = "comfort"
    PREMIUM = "premium"


class PlanStage(str, Enum):
    """状态机：整个流程当前走到哪一步。"""

    INTAKE = "intake"
    CITY_PICKING = "city_picking"
    PARALLEL_SEARCH = "parallel_search"
    BUDGET_CHECK = "budget_check"
    ADJUSTING = "adjusting"
    DONE = "done"
    FAILED = "failed"


# ━━━━━━━━━━━━━━━━━━ 用户请求 ━━━━━━━━━━━━━━━━━━


class FoodieRequest(BaseModel):
    """用户输入：一次寻味之旅的全部约束。"""

    budget: float = Field(..., gt=0, description="总预算（元，含交通住宿餐饮）")
    people: int = Field(default=1, ge=1, le=10, description="同行人数")
    depart_city: str = Field(default="北京", description="出发城市")
    city_hint: Optional[str] = Field(default=None, description="想去哪个城市，留空则由系统推荐")
    start_date: str = Field(..., description="出发日期 YYYY-MM-DD")
    end_date: str = Field(..., description="返程日期 YYYY-MM-DD")
    spice_level: SpiceLevel = Field(default=SpiceLevel.MEDIUM)
    flavors: list[str] = Field(default_factory=list, description="偏好标签，如 川菜/粤菜/小吃/甜品")
    avoid: list[str] = Field(default_factory=list, description="忌口，如 香菜/牛肉/海鲜")
    meals_per_day: int = Field(default=3, ge=2, le=5, description="每天想吃几顿，4 顿含夜宵")
    budget_tier: BudgetTier = Field(default=BudgetTier.COMFORT)
    notes: str = Field(default="")


# ━━━━━━━━━━━━━━━━━━ 城市 ━━━━━━━━━━━━━━━━━━


class CityProfile(BaseModel):
    """一个「值得为吃去一趟」的城市画像。"""

    city: str
    province: str
    cuisine_tags: list[str] = Field(default_factory=list, description="菜系标签")
    signature_dishes: list[str] = Field(default_factory=list)
    food_streets: list[str] = Field(default_factory=list)
    spice_index: float = Field(default=3.0, ge=0, le=10)
    meal_cost_index: float = Field(default=55.0, description="人均一顿正餐的参考价")
    best_months: list[int] = Field(default_factory=list)
    highlight: str = ""


class CityPick(BaseModel):
    candidates: list[CityProfile] = Field(default_factory=list)
    chosen: Optional[CityProfile] = None
    reason: str = ""
    scores: dict[str, float] = Field(default_factory=dict)


# ━━━━━━━━━━━━━━━━━━ 交通 ━━━━━━━━━━━━━━━━━━


class TransitLeg(BaseModel):
    mode: str = Field(description="高铁 / 飞机")
    code: str = Field(default="", description="车次或航班号（模拟）")
    from_city: str
    to_city: str
    depart: str
    arrive: str
    price: float = Field(ge=0, description="单程单价（元/人）")
    duration_hours: float = Field(ge=0)


class TransitResult(BaseModel):
    outbound: list[TransitLeg] = Field(default_factory=list)
    inbound: list[TransitLeg] = Field(default_factory=list)
    recommended_outbound: Optional[TransitLeg] = None
    recommended_inbound: Optional[TransitLeg] = None
    total_cost: float = 0.0


# ━━━━━━━━━━━━━━━━━━ 住宿 ━━━━━━━━━━━━━━━━━━


class StayOption(BaseModel):
    name: str
    area: str = Field(description="所在片区，优先靠近美食街")
    nightly_price: float = Field(ge=0)
    rating: float = Field(default=8.0, ge=0, le=10)
    walk_to_food_street_min: int = Field(default=10, ge=0, description="步行到最近美食街的分钟数")
    tags: list[str] = Field(default_factory=list)


class StayResult(BaseModel):
    options: list[StayOption] = Field(default_factory=list)
    recommended: Optional[StayOption] = None
    nights: int = 0
    total_cost: float = 0.0


# ━━━━━━━━━━━━━━━━━━ 探店 ━━━━━━━━━━━━━━━━━━


class Eatery(BaseModel):
    name: str
    category: str = Field(description="正餐 / 小吃 / 夜宵 / 甜品 / 早餐")
    street: str = ""
    signature: list[str] = Field(default_factory=list, description="招牌菜")
    avg_price: float = Field(ge=0, description="人均消费")
    rating: float = Field(default=8.0, ge=0, le=10)
    spice: float = Field(default=3.0, ge=0, le=10)
    tags: list[str] = Field(default_factory=list)


class Meal(BaseModel):
    slot: str = Field(description="breakfast / lunch / dinner / late_night")
    eatery: Eatery
    dishes: list[str] = Field(default_factory=list)
    cost: float = 0.0


class DayPlan(BaseModel):
    date: str
    theme: str = ""
    meals: list[Meal] = Field(default_factory=list)
    day_cost: float = 0.0


class FoodieResult(BaseModel):
    days: list[DayPlan] = Field(default_factory=list)
    total_cost: float = 0.0
    eatery_count: int = 0


# ━━━━━━━━━━━━━━━━━━ 预算 ━━━━━━━━━━━━━━━━━━


class BudgetReport(BaseModel):
    transit_cost: float = 0.0
    stay_cost: float = 0.0
    food_cost: float = 0.0
    total_cost: float = 0.0
    budget: float = 0.0
    remaining: float = 0.0
    within_budget: bool = True
    over_amount: float = 0.0
    suggestions: list[str] = Field(default_factory=list)


# ━━━━━━━━━━━━━━━━━━ 全局状态 ━━━━━━━━━━━━━━━━━━


class PlanState(BaseModel):
    """在整条 Pipeline 上流转的共享状态。

    所有 Agent 都接收同一个 state，只修改自己负责的字段。
    这相当于「黑板模式」：谁需要什么就从黑板上读，算完写回去。
    """

    stage: PlanStage = PlanStage.INTAKE
    request: FoodieRequest
    city_pick: Optional[CityPick] = None
    transit: Optional[TransitResult] = None
    stay: Optional[StayResult] = None
    foodie: Optional[FoodieResult] = None
    budget: Optional[BudgetReport] = None
    adjust_round: int = 0
    max_rounds: int = 3
    # 降级系数：BudgetAgent 调低这些系数后，搜索类 Agent 重跑时会自动选更省的方案。
    # 这是「改输入」而不是「改结果」，所以重跑不会把调整覆盖掉。
    food_scale: float = 1.0
    stay_scale: float = 1.0
    transit_scale: float = 1.0
    avoid_keys: list[str] = Field(default_factory=list, description="忌口展开后的食材关键字，内部使用")
    warnings: list[str] = Field(default_factory=list)
    trace: list[str] = Field(default_factory=list, description="执行轨迹，前端按此渲染时间线")

    @property
    def chosen_city(self) -> Optional[CityProfile]:
        return self.city_pick.chosen if self.city_pick else None
