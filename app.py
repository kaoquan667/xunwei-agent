"""Web 入口：FastAPI + 单页前端。

为什么不用 Streamlit / Gradio？
  两个原因：一是这两个库体积大、启动慢，PyCharm 里新手容易被安装问题劝退；
  二是我希望在页面上把「每个 Agent 的产出」分块展示，自己写 HTML 更可控。

启动后访问 http://127.0.0.1:8000
"""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

sys.path.insert(0, str(Path(__file__).resolve().parent))

from xunwei.config import settings  # noqa: E402
from xunwei.orchestrator.pipeline import XunweiPipeline  # noqa: E402
from xunwei.schemas import FoodieRequest  # noqa: E402

app = FastAPI(title="寻味 · 多智能体美食行程规划", version="1.0.0")
pipeline = XunweiPipeline()


@app.get("/api/health")
async def health() -> dict:
    return {
        "status": "ok",
        "stage": "ready",
        "llm_mode": "real" if settings.llm_available else "mock",
        "model": settings.model if settings.llm_available else "本地规则引擎",
    }


@app.post("/api/plan")
async def plan(request: FoodieRequest) -> JSONResponse:
    try:
        state = await pipeline.run(request)
        return JSONResponse(state.model_dump(mode="json"))
    except Exception as exc:  # 前端需要看到可读的错误，而不是 500 堆栈
        return JSONResponse({"error": f"{type(exc).__name__}: {exc}"}, status_code=400)


@app.get("/", response_class=HTMLResponse)
async def index() -> str:
    return PAGE


PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>寻味 · 多智能体美食行程规划</title>
<style>
  :root{
    --bg:#fbf8f3; --card:#ffffff; --ink:#221c16; --muted:#8a7f72;
    --line:#eae2d6; --brand:#c2452d; --brand-soft:#fdf0ec; --ok:#2f7d54; --warn:#b4690e;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
    font-family:"PingFang SC","Microsoft YaHei",system-ui,-apple-system,sans-serif;line-height:1.6}
  header{padding:34px 24px 18px;max-width:960px;margin:0 auto}
  h1{margin:0;font-size:26px;letter-spacing:.5px}
  .sub{color:var(--muted);font-size:14px;margin-top:6px}
  main{max-width:960px;margin:0 auto;padding:0 24px 60px}
  .panel{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px;margin-bottom:18px}
  .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}
  label{display:block;font-size:13px;color:var(--muted);margin-bottom:4px}
  input,select{width:100%;padding:9px 10px;border:1px solid var(--line);border-radius:9px;
    font-size:14px;background:#fff;color:var(--ink);font-family:inherit}
  input:focus,select:focus{outline:2px solid var(--brand-soft);border-color:var(--brand)}
  button{margin-top:16px;width:100%;padding:12px;border:0;border-radius:10px;cursor:pointer;
    background:var(--brand);color:#fff;font-size:15px;font-weight:600;letter-spacing:1px}
  button:disabled{opacity:.55;cursor:progress}
  .row{display:flex;gap:14px;flex-wrap:wrap;align-items:baseline}
  .tag{display:inline-block;padding:2px 9px;border-radius:99px;background:var(--brand-soft);
    color:var(--brand);font-size:12px;margin:2px 4px 2px 0}
  h2{font-size:15px;margin:0 0 10px;letter-spacing:.4px}
  h2 span{color:var(--muted);font-weight:400;font-size:12px;margin-left:8px}
  .money{font-variant-numeric:tabular-nums}
  .day{border-top:1px dashed var(--line);padding:10px 0}
  .day:first-of-type{border-top:0}
  .meal{display:flex;gap:10px;font-size:14px;padding:3px 0}
  .slot{width:52px;color:var(--brand);font-size:12px;flex:none;padding-top:2px}
  .muted{color:var(--muted);font-size:13px}
  .timeline{font-size:13px;color:var(--muted);border-left:2px solid var(--line);padding-left:12px}
  .timeline div{padding:3px 0}
  .ok{color:var(--ok)} .warn{color:var(--warn)}
  .bars{margin-top:8px}
  .bar{display:flex;align-items:center;gap:8px;font-size:13px;margin:4px 0}
  .bar i{display:block;height:8px;border-radius:4px;background:var(--brand);opacity:.75}
  .bar b{width:44px;font-weight:400;color:var(--muted)}
  .err{color:var(--brand);font-size:14px}
  footer{text-align:center;color:var(--muted);font-size:12px;padding:10px 0 30px}
</style>
</head>
<body>
<header>
  <h1>寻味 · 多智能体美食行程规划</h1>
  <div class="sub">6 个 Agent 协作：口味偏好 → 城市推荐 →（交通 / 住宿 / 探店 并行）→ 预算校验与降级</div>
</header>
<main>
  <form class="panel" id="form">
    <div class="grid">
      <div><label>总预算（元）</label><input name="budget" type="number" value="8000" min="500" step="100"></div>
      <div><label>同行人数</label><input name="people" type="number" value="2" min="1" max="10"></div>
      <div><label>出发城市</label><input name="depart_city" value="北京"></div>
      <div><label>目的地（留空=智能推荐）</label><input name="city_hint" placeholder="如 潮州"></div>
      <div><label>出发日期</label><input name="start_date" type="date" value="2026-05-01"></div>
      <div><label>返程日期</label><input name="end_date" type="date" value="2026-05-04"></div>
      <div><label>辣度承受</label>
        <select name="spice_level">
          <option value="none">完全不吃辣</option>
          <option value="mild">微辣</option>
          <option value="medium" selected>中辣</option>
          <option value="hot">无辣不欢</option>
        </select>
      </div>
      <div><label>每天几顿</label>
        <select name="meals_per_day">
          <option value="2">2 顿</option>
          <option value="3" selected>3 顿</option>
          <option value="4">4 顿（含夜宵）</option>
          <option value="5">5 顿（含下午茶）</option>
        </select>
      </div>
      <div><label>口味标签（逗号分隔，可空）</label><input name="flavors" placeholder="川菜,小吃"></div>
      <div><label>忌口（逗号分隔，可空）</label><input name="avoid" placeholder="香菜,海鲜"></div>
    </div>
    <button id="go" type="submit">开始规划</button>
  </form>
  <div id="out"></div>
  <footer>数据为演示用途：餐厅、票价、评分为模拟值，不构成消费或出行建议</footer>
</main>
<script>
const SLOT = {breakfast:"早餐", afternoon:"下午茶", lunch:"午餐", dinner:"晚餐", late_night:"夜宵"};
const yuan = n => "¥" + Math.round(n).toLocaleString("zh-CN");

document.getElementById("form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const btn = document.getElementById("go");
  const out = document.getElementById("out");
  btn.disabled = true; btn.textContent = "6 个 Agent 正在协作…";
  out.innerHTML = "";

  const fd = new FormData(ev.target);
  const split = v => (v || "").split(/[,，\\s]+/).filter(Boolean);
  const body = {
    budget: Number(fd.get("budget")),
    people: Number(fd.get("people")),
    depart_city: fd.get("depart_city") || "北京",
    city_hint: fd.get("city_hint") || null,
    start_date: fd.get("start_date"),
    end_date: fd.get("end_date"),
    spice_level: fd.get("spice_level"),
    meals_per_day: Number(fd.get("meals_per_day")),
    flavors: split(fd.get("flavors")),
    avoid: split(fd.get("avoid")),
    budget_tier: "comfort",
    notes: ""
  };

  try {
    const resp = await fetch("/api/plan", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(body)
    });
    const data = await resp.json();
    if (!resp.ok || data.error) throw new Error(data.error || "请求失败");
    out.innerHTML = render(data);
  } catch (e) {
    out.innerHTML = `<div class="panel err">规划失败：${e.message}</div>`;
  } finally {
    btn.disabled = false; btn.textContent = "开始规划";
  }
});

function render(s) {
  const pick = s.city_pick || {};
  const city = pick.chosen;
  let html = "";

  if (city) {
    html += `<div class="panel"><h2>目的地推荐 <span>CityAgent</span></h2>
      <div class="row"><strong style="font-size:18px">${city.city}</strong>
      <span class="muted">${city.province}</span></div>
      <div class="muted" style="margin:6px 0">${city.highlight || ""}</div>
      <div>${(city.signature_dishes||[]).map(d=>`<span class="tag">${d}</span>`).join("")}</div>
      <div class="muted" style="margin-top:8px">美食街：${(city.food_streets||[]).join("、")}</div>
      <div class="muted" style="margin-top:6px">理由：${pick.reason || ""}</div>`;

    const scores = pick.scores || {};
    const top = Object.entries(scores).sort((a,b)=>b[1]-a[1]).slice(0,4);
    if (top.length) {
      const max = Math.max(...top.map(t=>Math.abs(t[1]))) || 1;
      html += `<div class="bars">` + top.map(([k,v]) =>
        `<div class="bar"><b>${k}</b><i style="width:${Math.max(4,Math.abs(v)/max*160)}px"></i><span class="muted">${v}</span></div>`
      ).join("") + `</div>`;
    }
    html += `</div>`;
  }

  const t = s.transit, st = s.stay, f = s.foodie, b = s.budget;
  if (t && t.recommended_outbound) {
    html += `<div class="panel"><h2>交通 <span>TransitAgent</span></h2>
      <div class="muted">去程 ${t.recommended_outbound.mode} ${t.recommended_outbound.code}
        ${t.recommended_outbound.depart.slice(11)} → ${t.recommended_outbound.arrive.slice(11)}
        （${t.recommended_outbound.duration_hours} 小时）
        <span class="money">${yuan(t.recommended_outbound.price)}/人</span></div>`;
    if (t.recommended_inbound) {
      html += `<div class="muted">返程 ${t.recommended_inbound.mode} ${t.recommended_inbound.code}
        ${t.recommended_inbound.depart.slice(11)} → ${t.recommended_inbound.arrive.slice(11)}
        <span class="money">${yuan(t.recommended_inbound.price)}/人</span></div>`;
    }
    html += `<div class="muted" style="margin-top:6px">合计 <span class="money">${yuan(t.total_cost)}</span></div></div>`;
  }

  if (st && st.recommended) {
    html += `<div class="panel"><h2>住宿 <span>StayAgent</span></h2>
      <div><strong>${st.recommended.name}</strong></div>
      <div class="muted">${yuan(st.recommended.nightly_price)}/晚 × ${st.nights} 晚 =
        <span class="money">${yuan(st.total_cost)}</span>；步行到${st.recommended.area}约
        ${st.recommended.walk_to_food_street_min} 分钟</div></div>`;
  }

  if (f && f.days) {
    html += `<div class="panel"><h2>每日探店 <span>FoodieAgent · 共 ${f.eatery_count} 顿</span></h2>`;
    for (const d of f.days) {
      html += `<div class="day"><div class="row"><strong>${d.date}</strong>
        <span class="tag">${d.theme || ""}</span>
        <span class="muted money">${yuan(d.day_cost)}</span></div>`;
      for (const m of d.meals) {
        html += `<div class="meal"><div class="slot">${SLOT[m.slot] || m.slot}</div>
          <div><strong>${m.eatery.name}</strong>
          <span class="muted">· ${m.eatery.street} · ${yuan(m.cost)}</span><br>
          <span class="muted">${(m.dishes||[]).join("、")}</span></div></div>`;
      }
      html += `</div>`;
    }
    html += `</div>`;
  }

  if (b) {
    const cls = b.within_budget ? "ok" : "warn";
    html += `<div class="panel"><h2>预算 <span>BudgetAgent</span></h2>
      <div class="muted">交通 ${yuan(b.transit_cost)} ｜ 住宿 ${yuan(b.stay_cost)} ｜ 餐饮 ${yuan(b.food_cost)}</div>
      <div style="margin-top:6px">合计 <strong class="money">${yuan(b.total_cost)}</strong>
        / 预算 <span class="money">${yuan(b.budget)}</span></div>
      <div class="${cls}" style="margin-top:6px">${b.within_budget ? "✅ 预算内，剩余 " + yuan(b.remaining) : "⚠️ 超预算 " + yuan(b.over_amount)}</div>`;
    if ((b.suggestions||[]).length) {
      html += `<div class="muted" style="margin-top:8px">` +
        b.suggestions.map(x=>"· "+x).join("<br>") + `</div>`;
    }
    if (s.adjust_round) html += `<div class="muted" style="margin-top:6px">已触发 ${s.adjust_round} 轮降级</div>`;
    html += `</div>`;
  }

  if ((s.trace||[]).length) {
    html += `<div class="panel"><h2>执行轨迹</h2><div class="timeline">` +
      s.trace.map(x=>`<div>${x}</div>`).join("") + `</div></div>`;
  }
  if ((s.warnings||[]).length) {
    html += `<div class="panel"><h2>提示</h2><div class="muted">` +
      s.warnings.map(x=>"· "+x).join("<br>") + `</div></div>`;
  }
  return html || `<div class="panel muted">没有产出结果，请检查输入。</div>`;
}
</script>
</body>
</html>"""


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host=settings.host, port=settings.port, reload=False)
