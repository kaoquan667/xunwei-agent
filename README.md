# 寻味 · 多智能体美食行程规划

六个 Agent 协作，把「我想出去吃几天」变成一份带预算、带时间槽、可执行的探店行程。

- **主题**：美食探店行程（不是旅游景点行程）
- **架构**：Pipeline 编排 + 三路并行 + 预算降级循环（带循环的状态机）
- **零成本可跑**：默认 mock 模式走本地规则引擎，不配任何 API Key 也能完整跑通
- **可解释**：每一步都有执行轨迹，为什么推荐这个城市、为什么超预算，都能逐项报出来

---

## 1. 快速开始

```powershell
cd xunwei-agent
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt

# 命令行跑一次（默认：北京出发，西安，4 天，2 人，预算 8000，中辣）
python cli.py

# 只输出结果，不打印运行日志
python cli.py --quiet
```

### 常用参数

```powershell
# 指定城市 + 完全不吃辣 + 每天 4 顿（含夜宵）+ 忌口
python cli.py --city 潮州 --spice none --meals 4 --avoid 牛肉 --flavors 粤菜 小吃

# 预算故意给低，观察降级循环
python cli.py --budget 3400
```

参数说明：

| 参数 | 含义 | 可选值 |
| --- | --- | --- |
| `--budget` | 总预算（元） | 正整数 |
| `--people` | 同行人数 | 1-10 |
| `--depart` | 出发城市 | 北京/上海/广州/成都… |
| `--city` | 指定目的地 | 留空则自动推荐 |
| `--start` / `--end` | 起止日期 | `YYYY-MM-DD` |
| `--spice` | 辣度承受 | `none` / `mild` / `medium` / `hot` |
| `--flavors` | 口味标签 | 川菜、粤菜、小吃… |
| `--avoid` | 忌口 | 香菜、牛肉、海鲜、内脏… |
| `--meals` | 每天几顿 | 2 / 3 / 4 / 5 |

### 网页界面

```powershell
python app.py
```

打开 <http://127.0.0.1:8000> ，表单填完点「开始规划」即可，结果会按 Agent 分块展示。

### PyCharm

1. `File → Open` 打开 `xunwei-agent`；
2. 右下角添加解释器：`Virtualenv` → 位置选项目下的 `.venv`；
3. 终端 `pip install -r requirements.txt`；
4. 右键 `cli.py → Run 'cli'`，或 `app.py → Run 'app'`。

> PowerShell 报「禁止运行脚本」时，先执行：`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### 接入真实大模型（可选）

```powershell
copy .env.example .env
# 编辑 .env：LLM_PROVIDER=openai，填 LLM_API_KEY / LLM_BASE_URL / LLM_MODEL
```

任何 OpenAI 兼容接口都能用（SiliconFlow、DeepSeek、通义、本地 vLLM 都行）。
接上之后，每天行程的「今日主题」会由模型来起名；不接则用规则生成，流程不受影响。

---

## 2. 目录结构

```
xunwei-agent/
├── cli.py                      # 命令行入口
├── app.py                      # FastAPI + 单页前端
├── xunwei/
│   ├── config.py               # 配置（环境变量 + .env，自己解析，不依赖 dotenv）
│   ├── schemas.py              # 全部数据模型（Pydantic）
│   ├── utils.py                # 日期、房间数等公共换算
│   ├── llm.py                  # OpenAI 兼容客户端 + mock 降级
│   ├── data/knowledge.py       # 城市画像 / 探店清单 / 里程（演示数据）
│   ├── agents/
│   │   ├── base.py             # Agent 基类（模板方法）
│   │   ├── taste.py            # 口味偏好归一化
│   │   ├── city.py             # 城市推荐（六维打分）
│   │   ├── transit.py          # 交通
│   │   ├── stay.py             # 住宿（离美食街多近）
│   │   ├── foodie.py           # 探店排程（核心）
│   │   └── budget.py           # 预算校验 + 降级决策
│   └── orchestrator/
│       ├── pipeline.py         # 主编排
│       ├── parallel.py         # 并发执行器
│       └── budget_loop.py      # 预算循环
├── tests/                      # 7 个端到端测试
└── docs/architecture.md        # 架构详解 + 面试问答
```

---

## 3. 业务流程

```
用户输入（预算 / 人数 / 日期 / 辣度 / 口味 / 忌口）
        │
        ▼
 ┌──────────────┐   校验日期、补全默认口味、把「忌口」展开成食材关键字
 │ TasteAgent   │
 └──────┬───────┘
        ▼
 ┌──────────────┐   六维打分：预算可行性 / 辣度适配 / 口味匹配 / 当季 / 档位 / 是否指定
 │ CityAgent    │   → 输出前三名 + 每一项的分数
 └──────┬───────┘
        ▼
 ┌──────────────────────────────────────────┐
 │ 并发三路（asyncio.gather，各自写自己的字段） │
 │  TransitAgent   StayAgent   FoodieAgent  │
 │  交通           住宿        逐顿排店        │
 └──────┬───────────────────────────────────┘
        ▼
 ┌──────────────┐   汇总：交通 + 住宿 + 餐饮 vs 预算
 │ BudgetAgent  │   ├─ 预算内 → 结束
 └──────┬───────┘   ├─ 超预算 → 调低某一项的系数 → 回到并发三路重算
        │           └─ 降无可降 → 给出「换个近点的城市」这类可执行建议
        ▼
    输出行程（含执行轨迹）
```

一次典型运行（`python cli.py --quiet`）：

```
📍 西安（陕西）        ← CityAgent，得分 136.4，备选 武汉、上海
🚄 去程 高铁 G2216  ¥560/人
🛏  西安·街区快捷酒店（永兴坊店） ¥220/晚 × 3 晚
🍽  2026-05-01 ｜ 回民街片区 · 腊汁肉夹馍、羊肉泡馍 ｜ ¥196
     早餐  回民街腊汁肉夹馍  ¥36
     午餐  洒金桥羊肉泡馍    ¥90
     晚餐  永兴坊biangbiang面 ¥70
💰 合计 ¥3,586 / 预算 ¥8,000  ✅ 剩余 ¥4,414
```

---

## 4. 六个 Agent 各自在解决什么问题

| Agent | 职责 | 关键设计 |
| --- | --- | --- |
| TasteAgent | 把残缺输入补成完整输入 | 关注点分离：后面所有 Agent 都可以假设「输入是自洽的」 |
| CityAgent | 从 10 个城市里选 1 个 | 六维加权，**每项分数都会被记录**，可逐条解释 |
| TransitAgent | 往返交通 | 价格 55% + 时长 25% + **到达时段是否赶得上饭点** 20% |
| StayAgent | 住宿 | 离美食街的步行距离权重高于星级——晚上吃完能走回去 |
| FoodieAgent | 逐顿排店 | 时间槽贪心 + 硬过滤（忌口/辣度）+ 不重复约束 |
| BudgetAgent | 预算校验 | 只改**输入侧系数**，不直接改价格（见下节） |

---

## 5. 三个值得讲的技术点

### ① 预算降级：改输入，不改结果

最直觉的写法是把 `state` 里的价格乘个折扣。但这在**多轮重算**的架构里必然失效：
下一轮搜索 Agent 重跑会重新生成价格，折扣就被覆盖了，于是永远超预算、循环到死。

正确做法是只调「输入侧系数」：

```python
state.food_scale = 0.65    # 餐饮预算系数
state.stay_scale = 0.60    # 住宿预算系数
state.transit_scale = 0.80 # 交通预算系数
```

搜索 Agent 读这些系数，重算自然产出更省的方案，调整不会丢。
降级顺序也不是写死的：**先降占比最大的那一项**，交通永远最后动
（把人从「能去」变成「去不了」没有意义）。

### ② 还能识别「预算根本不现实」

预算连最低成本都覆盖不了时，循环三轮只是浪费用户时间。所以先算一个下限：

```
最低成本 ≈ 最便宜交通 × 2 × 人数 + 最便宜住宿 × 晚数 × 间数 + 餐饮 × 0.55
```

`预算 2000` 跑一次会直接得到：

> 预算 ¥2000 低于这趟行程的最低可行成本（约 ¥2890），再降级也压不下来，
> 建议换一个更近的城市或提高预算

### ③ 并行 + 超时 + 局部失败

交通、住宿、探店三路互不依赖，用 `asyncio.gather(..., return_exceptions=True)` 并发，
每个任务外面套 `asyncio.wait_for` 设超时。某一路挂了，另外两路的结果照常保留，
`BudgetAgent` 会把缺失项按 0 计入，用户仍能拿到一份「不完整但可用」的方案。

---

## 6. 测试

```powershell
pytest -q
```

7 个测试，全部 mock 模式，不联网：

- 完整流程跑通、天数与餐数正确
- 不会推荐出发城市自己
- 完全不吃辣的人不会被推荐重庆
- 忌口「牛肉」后结果里不出现牛肉
- 预算紧张时触发降级循环
- 预算不可能达成时提前止损
- 指定城市会被尊重

---

## 7. 常见问题

**Q：`ModuleNotFoundError: No module named 'xunwei'`？**
在项目根目录执行（`cli.py` 所在目录），或直接用 `python cli.py` 而不是 `python xunwei/cli.py`。

**Q：结果里为什么没有大模型？**
默认 `LLM_PROVIDER=mock`。这是刻意的：多智能体的价值在编排，不在模型。
配好 `.env` 后会自动切到真实模型，编排代码一行不用改。

**Q：数据是真的吗？**
不是。城市、菜系、招牌菜、美食街是公开常识；餐厅名、评分、人均、票价都是**模拟数据**，
用于演示链路，不构成任何消费建议。接真实接口时只需替换 `data/knowledge.py`，Agent 代码不动。

---

## 8. 来源与致谢

架构思路参考了开源项目 [bcefghj/multi-agent-travel-planner](https://github.com/bcefghj/multi-agent-travel-planner)
公开的「Pipeline + 并行 + 预算循环」设计。该仓库未声明开源许可证，因此**本项目为独立重写实现，未复制其代码**：

- 主题：旅游行程 → 美食探店行程（Agent 职责、数据结构、评分维度全部重写）
- 领域数据：航班/酒店/景点 → 城市味型画像 / 探店清单 / 里程估算
- 预算降级：直接改价格 → 改输入侧系数（修复了原设计在多轮重算下会被覆盖的问题）
- 新增：预算下限提前止损、降级目标按占比动态选择、忌口关键词展开、时间槽选店不重复策略
- 编排：沿用 Pipeline + `asyncio.gather` 并行的思路，编排器与执行器重新实现
- 界面：Streamlit → FastAPI + 单页前端（少一个重依赖，启动更快）

如果只想快速理解「多智能体怎么编排」，强烈建议也读一读上面两个上游仓库。
