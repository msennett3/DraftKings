# FanValue Studio — DraftKings case study prototype

**Thesis:** DraftKings should compete for attention and loyalty without making every retention moment a cash bonus or wager prompt. FanValue Studio uses consented fan-interest signals to match eligible customer cohorts with sponsor-funded or low-cost, no-wager experiences, then proves incremental contribution with randomized holdouts.

## Run locally (VS Code)

```bash
cd draftkings_fanvalue
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --reload
```

Open <http://127.0.0.1:8000>. The demo starts immediately with synthetic cohorts and no credentials. `/health` is the Render health check; `/api/dashboard` serves dashboard rows; `/api/scenario` runs the editable what-if model.

## Supabase and Render

1. Create a Supabase project and run `schema.sql` in its SQL Editor.
2. Set the Supabase Postgres connection string as `DATABASE_URL` in the local environment and in Render's environment settings. Use the pooled connection URI where appropriate and keep credentials server-side; never put a service key in browser JavaScript.
3. Deploy this folder as a Python web service using `render.yaml` (or use `pip install -r requirements.txt` and `uvicorn app:app --host 0.0.0.0 --port $PORT`).
4. The API uses Supabase `fan_segments` rows when it can connect, and otherwise stays in synthetic demo mode.

The prototype never requires real customer records. The scenario engine here is deterministic rather than a live LLM; a production LLM layer can summarize cohort evidence and draft experiments, with deterministic policy checks outside the model. For a production pilot, implement authentication, row-level security, least-privilege service access, consent checks, source lineage, data retention limits, audit logging, and a human review before campaign activation.

## What the app demonstrates

- A portfolio of five synthetic cohorts, including a hard-suppressed protected cohort.
- Interactive selection of cohorts, pilot budget, and a retention-lift assumption.
- A what-if allocation that ranks only positive expected contribution per dollar, calculates incremental retained fans and net contribution, and suggests a first pilot.
- An API backed by Supabase Postgres where configured, with a local synthetic-data fallback for a no-secret demo.

The numerical estimates are deliberately labeled synthetic. Lift and contribution assumptions are not DraftKings data, forecasts, or promises. The next version should learn causal lift from randomized treatment/holdout experiments. A production language model can summarize evidence and propose test plans, while deterministic eligibility, consent, and harm-suppression rules remain outside the model and cannot be overridden by it.

## Business problem and solution

A defensible problem statement is **confidence in profitable growth may be weakening**: customer acquisition, retention, and prediction-market expansion all require investment, while the market must assess how quickly those investments create durable contribution. This is a hypothesis about investor expectations, not a claim that any single factor caused the share-price decline.

DraftKings' Q3 2026 investor update reported revenue growth of 16% year over year and 13% growth in monthly unique payers, but it also described a much larger 2026 Predictions investment and reduced FY2026 Adjusted EBITDA guidance. That tension—growth alongside near-term investment and payoff uncertainty—makes disciplined customer-level incrementality a useful management lever. The prototype is not positioned as a tool that directly moves share price. It creates measurable evidence of whether a lower-cost fan experience can retain users and improve contribution; management can use that evidence to govern spend and communicate execution.

### Stakeholders and relations

| Stakeholder | Relation / fields | Purpose |
| --- | --- | --- |
| Consumers | `fan_segments`: pseudonymous cohort, eligible count, observed interest, retention baseline, lift assumption, value, risk tier, channel | Segment at cohort level; no names, payment details, or inferred sensitive attributes in demo |
| Consumer interaction | `fan_signals`: cohort, consented signal type/count, market, observed week | Aggregate opt-in content views, event browsing, free-play participation, and opt-outs |
| Responsible-play / compliance | `suppression_rules`, `market_rules`: hard block, age verification, market/product status, effective date, source | Block contact or offer where a user is excluded, not eligible, or product is not legally available |
| Suppliers / sponsors | `experience_partners`: sponsor, experience type, funding per eligible fan, cap, contract end, status | Price watch-party access, sports content, merchandise, or ticket experiences; compare sponsor-funded value to delivery cost |
| Competitors | `competitor_benchmarks`: brand, public offer type/value, market, date, source, confidence | Track public-facing offers and product positioning; never collect competitor private or unlawfully obtained data |
| Investors / leadership | `investor_metrics`: period, metric, value, unit, source, as-of date | Tie pilot results to revenue, contribution, adjusted EBITDA, acquisition cost, retention, and payback narratives |
| Experiment owners | `experiment_results`: treatment/holdout sizes, retention, cost, sponsor revenue, market, dates | Estimate causal lift and net contribution before scaling |

These tables are set up with synthetic examples for cohort and suppression data. Supplier, competitor, market, and investor relations are ready for audited inputs. Keep PII in a separately governed system and pass only authorized, minimum-necessary signals into the decision layer.

## Decision logic and success measures

For each eligible fan cohort, estimate `incremental contribution = (measured retention lift × 90-day contribution per retained fan) − experience cost per fan`. Rank by net contribution per dollar; spend only on positive-return cohorts, subject to cohort caps and legal/responsible-play blocks. Run a randomized holdout and compare 30/60/90-day retention, contribution, sponsor funding, promo cost, opt-out rate, complaints, and responsible-play escalations. Stop if treatment fails to beat holdout after cost or any guardrail worsens.

The system serves growth/product leaders, lifecycle marketing, finance, data science, compliance/responsible-gaming teams, and partnership managers. It should support, not automate, offer approval.

## Research notes and sources

- DraftKings Q3 2026 results and FY2026/FY2027 guidance: <https://ir.aboutdraftkings.com/financials/quarterly-results/default.aspx>
- DraftKings 2025 Form 10-K (business mix, customer acquisition/retention approach, marketing expense): <https://www.sec.gov/Archives/edgar/data/1883685/000188368526000013/dkng-20251231.htm>
- Nov. 27, 2026 close: $17.83; Dec. 31, 2025 close: $34.46. Price-only YTD calculation is `(17.83 / 34.46) - 1 = -48.26%` (rounded). The assignment's linked graphic says 49.26%, so it appears to have a one-point typo or uses another basis. Price return is not total return and neither figure explains causation.

## 3-minute video walkthrough script

**0:00–0:25 | Hook and problem**  
“DraftKings is not short on fan attention. The strategic question is whether it can earn repeat attention without paying for every return visit through another bonus. At the November 27 close, DKNG was $17.83. Against $34.46 at year-end 2025, that is about 48.26% down by price. That’s a signal to investigate, not proof of a single cause. Q3 revenue grew 16%, while management also highlighted substantial Predictions investment and lower near-term EBITDA guidance. My proposal is to make each retention dollar prove its incremental value.”

**0:25–0:55 | Introduce the idea**  
“This is FanValue Studio: a fan-economy lab, not another promo engine. It tests experiences—watch-party access, free pick’em, personalized matchup briefs, sponsor-funded moments—that keep people connected even when they are not placing a wager. That gives DraftKings another way to compete for mindshare while preserving the customer relationship and the margin.”

**0:55–1:35 | Show the app**  
“Here are five synthetic cohorts. Sideline Scrollers browse games but wager less; Sunday Returners have lapsed; Stat Scouts repeatedly read sports content; High-Value Regulars are guarded against bigger-bonus escalation. The Quiet Clock cohort is protected and cannot be selected. I can change the budget, tune the assumed retention lift, choose cohorts, and run the scenario. The app ranks cohorts by expected net contribution per dollar and shows the modeled retained fans, cost, and net contribution. These are demo assumptions, not DraftKings results.”

**1:35–2:05 | Explain data and AI**  
“The model needs only the minimum authorized signals: aggregated content interest, event browsing, opt-in status, market eligibility, sponsor funding, and observed treatment-versus-holdout results. We add public competitor offer benchmarks and audited financial metrics for context. In production, an LLM would summarize patterns and draft the next experiment; hard legal and responsible-play suppressions stay deterministic, logged, and impossible for the LLM to override. This demo keeps the scenario calculations deterministic so every estimate is inspectable.”

**2:05–2:35 | Sell the value**  
“This creates a measurable path from fan experience to contribution: randomized holdout, 30/60/90-day retention, incremental value net of cost, sponsor dollars, opt-outs, and responsible-play outcomes. If the experience does not beat holdout after costs, stop it. If it does, scale by market and cohort. Finance gets payback evidence; marketing gets a more precise budget; fans get a reason to return that is not just a wager prompt.”

**2:35–3:00 | Close**  
“I would start with a six-week pilot in one eligible market: Stat Scouts and Sideline Scrollers, sponsor-backed content, no wagering bonus, and a randomized holdout. The goal is not to promise a higher stock price. It is to make profitable growth more demonstrable—one controlled fan experience at a time. That is the FanValue flywheel.”

### Recording cues

Use a 16:9 screen recording with app full-screen, cursor movement slow, microphone close, quiet room, and captions. Pause after the first click; show the protected cohort checkbox disabled, change the budget, click **Run the fan-value scenario**, then linger on the output. Keep the script conversational and under three minutes. If recording in Zoom/PowerPoint/OBS, capture the app window and webcam in a small corner; rehearse once to confirm timing.
