-- Synthetic prototype schema for Supabase (PostgreSQL).
-- Enable Row Level Security before storing any real customer data.
create table if not exists public.fan_segments (
  segment_id text primary key,
  segment_name text not null,
  eligible_fans integer not null check (eligible_fans >= 0),
  signal_label text not null,
  experience_name text not null,
  baseline_retention numeric(5,4) not null check (baseline_retention between 0 and 1),
  retention_lift numeric(5,4) not null check (retention_lift between 0 and 1),
  contribution_per_retained_fan numeric(8,2) not null check (contribution_per_retained_fan >= 0),
  experience_cost_per_fan numeric(8,2) not null check (experience_cost_per_fan >= 0),
  risk_tier text not null check (risk_tier in ('Low','Guarded','Protected')),
  channel text not null,
  legal_rule text not null,
  updated_at timestamptz not null default now()
);

create table if not exists public.experiment_results (
  experiment_id uuid primary key default gen_random_uuid(),
  segment_id text not null references public.fan_segments(segment_id),
  treatment text not null,
  holdout_size integer not null check (holdout_size > 0),
  treatment_size integer not null check (treatment_size > 0),
  treatment_retention numeric(5,4) not null check (treatment_retention between 0 and 1),
  holdout_retention numeric(5,4) not null check (holdout_retention between 0 and 1),
  sponsor_revenue numeric(12,2) not null default 0,
  incentive_cost numeric(12,2) not null default 0,
  market_code text not null,
  started_at date not null,
  ended_at date,
  created_at timestamptz not null default now()
);

create table if not exists public.suppression_rules (
  rule_id text primary key,
  description text not null,
  status text not null check (status in ('active','inactive')),
  hard_block boolean not null default true
);

insert into public.fan_segments values
('sideline','The Sideline Scrollers',18400,'High event browsing · low wagering','Sponsor-backed Watch Party Pass',0.2400,0.0900,96.00,2.20,'Low','In-app + opt-in email','Eligible markets only',now()),
('returners','The Sunday Returners',12600,'Lapsed 30–60 days · strong past tenure','Free Pick''em + highlights bundle',0.3100,0.0700,96.00,3.60,'Low','Push, if opted in','Suppress self-excluded users',now()),
('scouts','The Stat Scouts',9200,'Repeated stats/content sessions','Personalized matchup brief',0.3800,0.0600,96.00,1.10,'Low','In-app','No wager prompt required',now()),
('high_value','The High-Value Regulars',4300,'Consistent activity · rising promo reliance','Recognition, not a bigger bonus',0.7200,0.0200,150.00,4.00,'Guarded','Service-led','Exclude risky play signals',now()),
('cooldown','The Quiet Clock',3100,'Play intensity or harm indicators elevated','No marketing · support resources',0.0000,0.0000,0.00,0.00,'Protected','None','Hard suppression',now())
on conflict (segment_id) do update set
  segment_name=excluded.segment_name, eligible_fans=excluded.eligible_fans,
  signal_label=excluded.signal_label, experience_name=excluded.experience_name,
  baseline_retention=excluded.baseline_retention, retention_lift=excluded.retention_lift,
  contribution_per_retained_fan=excluded.contribution_per_retained_fan,
  experience_cost_per_fan=excluded.experience_cost_per_fan, risk_tier=excluded.risk_tier,
  channel=excluded.channel, legal_rule=excluded.legal_rule, updated_at=now();

insert into public.suppression_rules(rule_id,description,status,hard_block) values
('self_exclusion','Suppress all promotional targeting for self-excluded users','active',true),
('age_market','Require verified age and legal market eligibility','active',true),
('risk_cooldown','Suppress elevated-risk activity cohort from marketing','active',true)
on conflict (rule_id) do update set description=excluded.description,status=excluded.status,hard_block=excluded.hard_block;


-- Related synthetic signal/partner context. Keep raw PII out of this prototype.
create table if not exists public.fan_signals (
  signal_id uuid primary key default gen_random_uuid(),
  segment_id text not null references public.fan_segments(segment_id),
  signal_type text not null check (signal_type in ('content_interest','event_browse','free_play','opt_in','cooldown')),
  signal_count integer not null default 0 check (signal_count >= 0),
  consented boolean not null default true,
  market_code text not null,
  observed_week date not null
);

create table if not exists public.experience_partners (
  partner_id text primary key,
  partner_name text not null,
  experience_type text not null,
  sponsor_funding_per_eligible_fan numeric(8,2) not null default 0,
  audience_limit integer not null default 0,
  contract_end date,
  status text not null check (status in ('active','pilot','paused'))
);

create table if not exists public.competitor_benchmarks (
  benchmark_id uuid primary key default gen_random_uuid(),
  brand text not null,
  market_code text not null,
  observation_date date not null,
  public_offer_type text not null,
  public_offer_value numeric(8,2),
  source_url text,
  confidence text not null check (confidence in ('high','medium','low'))
);

create table if not exists public.market_rules (
  market_code text primary key,
  market_name text not null,
  sportsbook_status text not null check (sportsbook_status in ('allowed','restricted','not_live','review')),
  prediction_market_status text not null check (prediction_market_status in ('allowed','restricted','not_live','review')),
  age_verified_required boolean not null default true,
  effective_date date not null,
  source_url text
);

create table if not exists public.investor_metrics (
  metric_id uuid primary key default gen_random_uuid(),
  period_label text not null,
  metric_name text not null,
  metric_value numeric(16,2) not null,
  unit text not null,
  source_url text not null,
  as_of date not null
);
