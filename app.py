from __future__ import annotations

import os
from typing import Any

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI(title="FanValue Studio", version="1.0.0")

# Synthetic portfolio data for the interview prototype. Values are illustrative,
# not DraftKings internal or reported cohort data.
SEGMENTS = [
    {"id": "sideline", "name": "The Sideline Scrollers", "size": 18400, "signal": "High event browsing · low wagering", "experience": "Sponsor-backed Watch Party Pass", "base_retention": 0.24, "lift": 0.09, "unit_value": 96.0, "cost": 2.2, "risk": "Low", "channel": "In-app + opt-in email", "legal": "Eligible markets only"},
    {"id": "returners", "name": "The Sunday Returners", "size": 12600, "signal": "Lapsed 30–60 days · strong past tenure", "experience": "Free Pick'em + highlights bundle", "base_retention": 0.31, "lift": 0.07, "unit_value": 96.0, "cost": 3.6, "risk": "Low", "channel": "Push, if opted in", "legal": "Suppress self-excluded users"},
    {"id": "scouts", "name": "The Stat Scouts", "size": 9200, "signal": "Repeated stats/content sessions", "experience": "Personalized matchup brief", "base_retention": 0.38, "lift": 0.06, "unit_value": 96.0, "cost": 1.1, "risk": "Low", "channel": "In-app", "legal": "No wager prompt required"},
    {"id": "high_value", "name": "The High-Value Regulars", "size": 4300, "signal": "Consistent activity · rising promo reliance", "experience": "Recognition, not a bigger bonus", "base_retention": 0.72, "lift": 0.02, "unit_value": 150.0, "cost": 4.0, "risk": "Guarded", "channel": "Service-led", "legal": "Exclude risky play signals"},
    {"id": "cooldown", "name": "The Quiet Clock", "size": 3100, "signal": "Play intensity or harm indicators elevated", "experience": "No marketing · support resources", "base_retention": 0.0, "lift": 0.0, "unit_value": 0.0, "cost": 0.0, "risk": "Protected", "channel": "None", "legal": "Hard suppression"},
]

# The app can use a configured Supabase Postgres URL (DATABASE_URL). It deliberately
# starts with a synthetic fallback so an interviewer can run it without secrets.
_DB: Any = None

def get_db():
    global _DB
    if _DB is not None:
        return _DB
    url = os.getenv("DATABASE_URL")
    if not url:
        return None
    try:
        import psycopg
        _DB = psycopg.connect(url, autocommit=True)
        return _DB
    except Exception:
        return None


def dashboard_data():
    db = get_db()
    if db:
        try:
            with db.cursor() as cur:
                cur.execute("SELECT segment_id, segment_name, eligible_fans, signal_label, experience_name, baseline_retention, retention_lift, contribution_per_retained_fan, experience_cost_per_fan, risk_tier, channel, legal_rule FROM public.fan_segments ORDER BY eligible_fans DESC")
                rows = cur.fetchall()
                if rows:
                    keys = ["id", "name", "size", "signal", "experience", "base_retention", "lift", "unit_value", "cost", "risk", "channel", "legal"]
                    return [dict(zip(keys, row)) for row in rows]
        except Exception:
            pass
    return SEGMENTS


class Scenario(BaseModel):
    budget: float = Field(default=90000, ge=0, le=1000000)
    lift_multiplier: float = Field(default=1.0, ge=0.5, le=1.5)
    segment_ids: list[str] = Field(default_factory=lambda: ["sideline", "returners", "scouts"])


def calculate(s: Scenario):
    segments = dashboard_data()
    chosen = [x for x in segments if x["id"] in s.segment_ids and x["risk"] != "Protected"]
    # Budget allocated by estimated incremental contribution per eligible fan,
    # capped by cohort size. This is a demonstration rule, not an AI prediction.
    scored = []
    for x in chosen:
        lift = min(x["lift"] * s.lift_multiplier, 0.25)
        net = lift * x["unit_value"] - x["cost"]
        scored.append((x, net, lift))
    scored = [row for row in scored if row[1] > 0]
    scored.sort(key=lambda row: row[1] / max(row[0]["cost"], 0.01), reverse=True)
    remain = s.budget
    out = []
    total_cost = total_incremental = 0.0
    for x, net, lift in scored:
        per_fan = max(x["cost"], 0.01)
        count = min(x["size"], int(remain // per_fan))
        cost = count * x["cost"]
        incremental = count * lift * x["unit_value"]
        contribution = incremental - cost
        remain -= cost
        total_cost += cost
        total_incremental += contribution
        out.append({"id": x["id"], "name": x["name"], "experience": x["experience"], "fans": count,
                    "cost": round(cost), "incremental_value": round(incremental),
                    "net_contribution": round(contribution), "lift_pct": round(lift * 100, 1),
                    "risk": x["risk"], "channel": x["channel"], "legal": x["legal"]})
    return {"budget": s.budget, "allocated": round(total_cost), "remaining": round(max(0, remain)),
            "incremental_contribution": round(total_incremental),
            "roi": round(total_incremental / total_cost, 2) if total_cost else 0,
            "retained_fans": round(sum(r["fans"] * r["lift_pct"] / 100 for r in out)),
            "segments": out, "data_mode": "Supabase" if get_db() else "Synthetic demo data"}


@app.get("/api/dashboard")
def dashboard():
    segments = dashboard_data()
    total = sum(x["size"] for x in segments)
    eligible = sum(x["size"] for x in segments if x["risk"] != "Protected")
    return {"segments": segments, "total_fans": total, "eligible_fans": eligible,
            "suppressed": total - eligible, "demo": not bool(get_db())}


@app.post("/api/scenario")
def scenario(s: Scenario):
    return calculate(s)


@app.get("/health")
def health():
    return {"status": "ok"}


PAGE = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>FanValue Studio | DraftKings</title>
<style>
:root{--ink:#142018;--muted:#68736c;--line:#e5eae5;--paper:#f6f8f5;--green:#b7f36a;--deep:#143b2b;--mint:#e7f5df;--amber:#f2c66d;--red:#c45646;--white:#fff;--shadow:0 14px 42px #17251a0d}*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif}.shell{max-width:1440px;margin:auto;padding:28px 40px 48px}.top{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--line);padding-bottom:20px}.brand{display:flex;align-items:center;gap:12px;font-weight:800;letter-spacing:-.04em;font-size:20px}.mark{width:37px;height:37px;background:var(--green);border-radius:12px;display:grid;place-items:center;font-size:18px}.tag{color:var(--muted);font-size:12px;font-weight:600;letter-spacing:.02em}.right{display:flex;gap:10px;align-items:center}.badge{padding:8px 12px;border:1px solid var(--line);border-radius:30px;background:white;font-size:11px;font-weight:700;color:var(--deep)}.hero{display:grid;grid-template-columns:1.4fr .6fr;gap:24px;padding:34px 0 22px}.eyebrow{text-transform:uppercase;letter-spacing:.13em;color:#537b5d;font-size:10px;font-weight:800}.hero h1{font-size:40px;letter-spacing:-.055em;line-height:1.04;margin:11px 0 12px;max-width:700px}.hero p{color:var(--muted);max-width:670px;line-height:1.6;font-size:14px;margin:0}.hero-note{background:var(--deep);border-radius:18px;padding:22px 24px;color:white;position:relative;overflow:hidden}.hero-note:after{content:"";position:absolute;width:130px;height:130px;border:1px solid #b7f36a55;border-radius:50%;right:-44px;bottom:-54px;box-shadow:0 0 0 18px #b7f36a12,0 0 0 36px #b7f36a0a}.hero-note .eyebrow{color:var(--green)}.hero-note h2{font-size:18px;letter-spacing:-.03em;margin:10px 0}.hero-note p{font-size:12px;color:#d6e2d9;max-width:330px;line-height:1.55}.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:10px 0 20px}.card{background:#fff;border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow)}.kpi{padding:18px 20px}.kpi-label{font-size:11px;color:var(--muted);font-weight:700}.kpi-value{font-size:27px;letter-spacing:-.04em;font-weight:800;margin:8px 0 4px}.kpi-foot{font-size:10px;color:#78827b}.layout{display:grid;grid-template-columns:1.35fr .85fr;gap:16px}.section{padding:20px}.section-head{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:16px}.section h3{font-size:15px;letter-spacing:-.02em;margin:0 0 5px}.sub{font-size:11px;color:var(--muted)}.table-wrap{overflow:auto}table{border-collapse:collapse;width:100%;min-width:670px}th{text-align:left;text-transform:uppercase;letter-spacing:.09em;color:#89928c;font-size:9px;padding:10px 8px;border-bottom:1px solid var(--line)}td{padding:13px 8px;border-bottom:1px solid #edf0ed;font-size:11px;vertical-align:middle}.segment{font-size:12px;font-weight:750}.tiny{display:block;color:var(--muted);font-size:9px;margin-top:4px}.pill{font-size:9px;font-weight:750;padding:5px 8px;border-radius:20px;background:var(--mint);color:#346341;white-space:nowrap}.pill.guard{background:#fff1d7;color:#845c10}.pill.protected{background:#fbe8e5;color:#9c4539}.toggle{accent-color:#234c35;width:15px;height:15px}.sim{background:#fff;border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow);padding:20px}.sim-head{display:flex;justify-content:space-between;align-items:center}.sim h3{font-size:15px;margin:0}.ai-chip{background:#edf6e7;color:#28533a;border-radius:20px;padding:7px 10px;font-size:9px;font-weight:800}.field{margin-top:18px}.fieldrow{display:flex;justify-content:space-between;font-size:11px;font-weight:700}.fieldrow span:last-child{color:var(--deep)}input[type=range]{width:100%;accent-color:#315c3f;margin:12px 0 0}.minor{font-size:9px;color:var(--muted);margin-top:4px}.btn{width:100%;border:0;border-radius:10px;background:var(--deep);color:white;padding:12px 15px;font-size:12px;font-weight:800;margin-top:18px;cursor:pointer}.btn:hover{background:#20573d}.results{margin-top:16px;padding-top:15px;border-top:1px solid var(--line);display:none}.result-top{display:grid;grid-template-columns:1fr 1fr;gap:9px}.result-box{background:#f6f8f5;border-radius:11px;padding:12px}.result-box .lab{font-size:9px;color:var(--muted);font-weight:700}.result-box .num{font-size:20px;font-weight:800;margin-top:5px;letter-spacing:-.04em}.recommend{margin-top:14px;background:#f0f7eb;border-radius:12px;padding:13px;font-size:11px;line-height:1.5;color:#31533b}.recommend strong{color:#173c29}.insight{margin-top:16px;display:grid;grid-template-columns:1fr 1fr;gap:14px}.insight .card{padding:17px 19px}.insight h4{font-size:12px;margin:0 0 9px}.insight p{font-size:10px;line-height:1.55;color:var(--muted);margin:0}.guardrail{display:flex;gap:10px;align-items:flex-start}.shield{width:24px;height:24px;background:#fbe8e5;color:#a94c41;border-radius:8px;display:grid;place-items:center;flex:none;font-size:12px}.footer{display:flex;justify-content:space-between;color:#8b958d;font-size:9px;margin-top:20px}.toast{position:fixed;bottom:22px;right:22px;background:#143b2b;color:white;padding:12px 16px;border-radius:12px;font-size:11px;box-shadow:var(--shadow);display:none}.sources{font-size:9px;color:#8b958d;margin-top:12px;line-height:1.5}.sources a{color:#58735f}@media(max-width:900px){.shell{padding:18px}.hero,.layout{grid-template-columns:1fr}.kpis{grid-template-columns:repeat(2,1fr)}.hero h1{font-size:34px}}@media(max-width:530px){.hero h1{font-size:30px}.kpis{grid-template-columns:1fr 1fr}.top{align-items:flex-start}.right{flex-direction:column;align-items:flex-end}.insight{grid-template-columns:1fr}}
</style></head>
<body><div class="shell"><header class="top"><div class="brand"><div class="mark">✦</div><div>FANVALUE <span style="font-weight:450">STUDIO</span><div class="tag">DRAFTKINGS · FAN ECONOMY LAB</div></div></div><div class="right"><span class="badge">DEMO · SYNTHETIC COHORTS</span><span class="badge">NOV 2026 SNAPSHOT</span></div></header>
<section class="hero"><div><div class="eyebrow">From promo arms race to fan value flywheel</div><h1>Win attention without buying every bet.</h1><p>FanValue Studio finds lower-cost, responsible ways to keep fans close to DraftKings—using opt-in content, free-to-play experiences, and sponsor-funded moments. Every idea is tested against incremental contribution, not clicks alone.</p></div><div class="hero-note"><div class="eyebrow">The strategic wedge</div><h2>Monetize fandom before monetizing a wager.</h2><p>Turn high-intent sports attention into sponsor value and repeat product visits. Offer wagering only where legal, appropriate, and user-led.</p></div></section>
<section class="kpis"><div class="card kpi"><div class="kpi-label">Addressable fan cohorts</div><div class="kpi-value" id="eligible">—</div><div class="kpi-foot">Synthetic prototype population</div></div><div class="card kpi"><div class="kpi-label">Protected from campaigns</div><div class="kpi-value" id="suppressed">—</div><div class="kpi-foot">Suppression is a product feature</div></div><div class="card kpi"><div class="kpi-label">Illustrative campaign budget</div><div class="kpi-value">$90k</div><div class="kpi-foot">Editable in the scenario lab</div></div><div class="card kpi"><div class="kpi-label">North-star metric</div><div class="kpi-value" style="font-size:22px">Incremental profit</div><div class="kpi-foot">Net of incentive and experience costs</div></div></section>
<div class="layout"><section class="card section"><div class="section-head"><div><h3>Fan journeys worth testing</h3><div class="sub">Select cohorts to include in the next 30-day pilot</div></div><div class="ai-chip">✦ MODEL-READY DECISION SUPPORT</div></div><div class="table-wrap"><table><thead><tr><th>Include</th><th>Fan cohort</th><th>Signal</th><th>Experience</th><th>Guardrail</th></tr></thead><tbody id="segments"></tbody></table></div></section>
<aside class="sim"><div class="sim-head"><h3>90-day scenario lab</h3><span class="ai-chip">WHAT-IF</span></div><div class="sub" style="margin-top:6px">Shift spend from blanket bonuses to fan experiences.</div><div class="field"><div class="fieldrow"><label for="budget">Pilot budget</label><span id="budget-label">$90,000</span></div><input id="budget" type="range" min="25000" max="250000" step="5000" value="90000"><div class="minor">Budget allocated by expected net contribution per fan.</div></div><div class="field"><div class="fieldrow"><label for="lift">Retention lift assumption</label><span id="lift-label">1.0×</span></div><input id="lift" type="range" min="0.5" max="1.5" step="0.1" value="1"><div class="minor">Scenario assumption only; validate with randomized holdouts.</div></div><button class="btn" id="run">Run the fan-value scenario →</button><div class="results" id="results"><div class="result-top"><div class="result-box"><div class="lab">NET CONTRIBUTION</div><div class="num" id="net">—</div></div><div class="result-box"><div class="lab">INCREMENTAL RETAINED FANS</div><div class="num" id="retained">—</div></div><div class="result-box"><div class="lab">RETURN ON EXPERIENCE COST</div><div class="num" id="roi">—</div></div><div class="result-box"><div class="lab">BUDGET USED</div><div class="num" id="spent">—</div></div></div><div class="recommend" id="recommendation"></div></div></aside></div>
<section class="insight"><div class="card"><h4>Why this is different</h4><p>Prediction-market competition is an attention problem as much as a price problem. A sponsor-backed watch party, matchup brief, or free pick'em can create a reason to return without escalating cash bonuses or nudging every fan toward a wager.</p></div><div class="card"><div class="guardrail"><div class="shield">✚</div><div><h4>Trust is built into the journey</h4><p>Suppress self-excluded and elevated-risk users; respect consent and age/market eligibility; do not use inferred vulnerability to target. Measure sponsor revenue and fan retention separately from wagering lift.</p></div></div></div></section>
<div class="sources">Business context: DraftKings Q3 2026 investor update and 2025 Form 10-K. Prototype cohorts and economics are synthetic assumptions, not company data or an investment forecast. <a href="https://ir.aboutdraftkings.com/financials/quarterly-results/default.aspx" target="_blank">Investor relations</a> · <a href="https://www.sec.gov/Archives/edgar/data/1883685/000188368526000013/dkng-20251231.htm" target="_blank">2025 Form 10-K</a></div>
<footer class="footer"><span>FANVALUE STUDIO · CUSTOMER VALUE, WITH GUARDRAILS</span><span id="mode">Rules-based prototype · LLM summary is a production extension</span></footer></div><div class="toast" id="toast">Scenario updated.</div>
<script>
const fmt=n=>new Intl.NumberFormat('en-US').format(n);const money=n=>'$'+new Intl.NumberFormat('en-US',{maximumFractionDigits:0}).format(n);let data;
async function init(){const r=await fetch('/api/dashboard');data=await r.json();document.getElementById('eligible').textContent=fmt(data.eligible_fans);document.getElementById('suppressed').textContent=fmt(data.suppressed);document.getElementById('mode').textContent=data.demo?'Synthetic demo mode · Supabase ready':'Connected to Supabase';document.getElementById('segments').innerHTML=data.segments.map((s,i)=>`<tr><td><input class="toggle" type="checkbox" data-id="${s.id}" ${s.risk==='Protected'?'disabled':'checked'}></td><td><span class="segment">${s.name}</span><span class="tiny">${fmt(s.size)} fans</span></td><td>${s.signal}</td><td>${s.experience}</td><td><span class="pill ${s.risk==='Protected'?'protected':s.risk==='Guarded'?'guard':''}">${s.risk}</span></td></tr>`).join('');}
document.getElementById('budget').oninput=e=>document.getElementById('budget-label').textContent=money(+e.target.value);document.getElementById('lift').oninput=e=>document.getElementById('lift-label').textContent=(+e.target.value).toFixed(1)+'×';
document.getElementById('run').onclick=async()=>{const ids=[...document.querySelectorAll('.toggle:checked')].map(x=>x.dataset.id);const r=await fetch('/api/scenario',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({budget:+document.getElementById('budget').value,lift_multiplier:+document.getElementById('lift').value,segment_ids:ids})});const d=await r.json();document.getElementById('net').textContent=money(d.incremental_contribution);document.getElementById('retained').textContent=fmt(d.retained_fans);document.getElementById('roi').textContent=d.roi.toFixed(2)+'×';document.getElementById('spent').textContent=money(d.allocated);const top=d.segments.filter(x=>x.fans>0).sort((a,b)=>b.net_contribution-a.net_contribution)[0];document.getElementById('recommendation').innerHTML=top?`<strong>First pilot:</strong> ${top.experience} for ${top.name}. Model ${fmt(top.fans)} eligible fans, ${top.lift_pct}% assumed lift, and ${money(top.net_contribution)} net contribution. Keep a randomized holdout; scale only if the measured lift clears the cost.`:'Choose at least one eligible cohort.';document.getElementById('results').style.display='block';const t=document.getElementById('toast');t.style.display='block';setTimeout(()=>t.style.display='none',1800)};init();
</script></body></html>'''


@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE
