"""Synthetic data generator for LoyaltyCo (a FICTIONAL gift card & loyalty platform).

Produces raw "source system" extracts as Parquet in data/raw/ (what lands in the
Databricks bronze layer) plus a hidden ground-truth file in data/ground_truth/ that
is NOT loaded into the warehouse. Ground truth records each merchant's renewal
outcomes so the health score / renewal-risk model can be back-tested honestly.

Planted churn patterns (the story the pipeline should rediscover):
  1. Slow time-to-value: merchants whose first gift card sale comes > 45 days after
     signup churn far more often at renewal.
  2. Manual (non-POS-integrated) setups and the Starter tier churn more.
  3. Pre-churn decay: in the ~120 days before a renewal the merchant will not renew,
     gift card sales and portal logins fade, support tickets rise (billing / bug /
     integration), CSAT drops, and many file a cancellation request.
  4. Expansion is concentrated in Enterprise / Growth accounts adding locations,
     which is what pushes NRR above GRR.

Run:  python generator/generate_loyaltyco.py --merchants 400 --seed 42
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

ROOT = Path(__file__).resolve().parents[1]

AS_OF = pd.Timestamp("2026-11-01")  # data is complete through 2026-10-31
FIRST_SIGNUP = pd.Timestamp("2023-07-01")
LAST_SIGNUP = pd.Timestamp("2026-09-30")
DECLINE_WINDOW_DAYS = 120

INDUSTRIES = {
    # name: (weight, churn logit effect, avg gift card value, name suffixes)
    "Restaurant": (0.28, 0.40, 45, ["Bistro", "Kitchen", "Grill", "Eatery"]),
    "Cafe": (0.16, 0.30, 25, ["Coffee", "Cafe", "Roasters", "Bakehouse"]),
    "Retail": (0.20, 0.00, 60, ["Boutique", "Outfitters", "Goods", "Market"]),
    "Salon & Spa": (0.14, 0.10, 80, ["Salon", "Spa", "Studio", "Wellness"]),
    "Fitness": (0.12, 0.50, 70, ["Fitness", "Gym", "Yoga", "Athletics"]),
    "Entertainment": (0.10, -0.20, 50, ["Lanes", "Cinema", "Arcade", "Escape Rooms"]),
}
REGIONS = {"Ontario": 0.38, "Quebec": 0.20, "British Columbia": 0.16, "Alberta": 0.12,
           "Prairies": 0.07, "Atlantic": 0.07}
TIERS = {"Starter": 0.50, "Growth": 0.35, "Enterprise": 0.15}
TIER_RISK = {"Starter": 0.70, "Growth": 0.0, "Enterprise": -0.80}
SEASONALITY = {1: 0.80, 2: 1.10, 3: 0.95, 4: 0.95, 5: 1.20, 6: 1.00, 7: 0.95,
               8: 0.95, 9: 1.00, 10: 1.00, 11: 1.40, 12: 2.60}
WEEKDAY = np.array([0.85, 0.90, 0.95, 1.00, 1.20, 1.35, 0.75])  # Mon..Sun
PORTAL_FEATURES = ["campaigns", "reports", "gift_card_designer", "loyalty_rules", "settings"]


@dataclass
class Merchant:
    merchant_id: str
    name: str
    industry: str
    region: str
    tier: str
    locations: int
    pos_integration: str
    signup_date: pd.Timestamp
    account_manager: str
    ttv_days: int
    risk_logit: float
    base_mrr: float
    contracts: list = field(default_factory=list)   # dicts
    churn_date: pd.Timestamp | None = None           # effective end of service
    decline_start: pd.Timestamp | None = None        # when pre-churn decay begins
    decline_end: pd.Timestamp | None = None


def sigmoid(x: float) -> float:
    return 1.0 / (1.0 + np.exp(-x))


def build_merchants(n: int, rng: np.random.Generator, fake: Faker) -> list[Merchant]:
    account_managers = [fake.unique.name() for _ in range(8)]
    ind_names = list(INDUSTRIES)
    ind_w = np.array([INDUSTRIES[i][0] for i in ind_names])
    span = (LAST_SIGNUP - FIRST_SIGNUP).days
    # growth curve: more signups in recent periods
    offsets = np.sort((rng.beta(1.6, 1.0, size=n) * span).astype(int))
    merchants = []
    used_names = set()
    for i, off in enumerate(offsets):
        industry = rng.choice(ind_names, p=ind_w / ind_w.sum())
        tier = rng.choice(list(TIERS), p=list(TIERS.values()))
        if tier == "Starter":
            locations = 1
            base_mrr = float(rng.choice([99, 149, 199]))
        elif tier == "Growth":
            locations = int(rng.integers(1, 6))
            base_mrr = float(299 + 60 * (locations - 1) + rng.choice([0, 50, 100]))
        else:
            locations = int(rng.integers(5, 41))
            base_mrr = float(round(900 + 45 * locations, -1))
        p_integrated = {"Starter": 0.45, "Growth": 0.65, "Enterprise": 0.90}[tier]
        integration = "pos_integrated" if rng.random() < p_integrated else "manual"
        # time to value (signup -> first gift card sale)
        mu = np.log(12) if integration == "pos_integrated" else np.log(38)
        ttv = int(min(180, max(1, rng.lognormal(mu, 0.65))))
        logit = (-2.3 + TIER_RISK[tier] + INDUSTRIES[industry][1]
                 + (0.5 if integration == "manual" else 0.0)
                 + (1.2 if ttv > 45 else 0.0)
                 + rng.normal(0, 0.5))
        while True:
            name = f"{fake.last_name()} {rng.choice(INDUSTRIES[industry][3])}"
            if name not in used_names:
                used_names.add(name)
                break
        merchants.append(Merchant(
            merchant_id=f"M{i + 1:04d}", name=name, industry=industry,
            region=rng.choice(list(REGIONS), p=list(REGIONS.values())),
            tier=tier, locations=locations, pos_integration=integration,
            signup_date=FIRST_SIGNUP + pd.Timedelta(days=int(off)),
            account_manager=rng.choice(account_managers), ttv_days=ttv,
            risk_logit=float(logit), base_mrr=base_mrr,
        ))
    return merchants


def simulate_contracts(m: Merchant, rng: np.random.Generator, truth: list[dict]) -> None:
    """Annual contracts; churn can only happen at renewal (end of term)."""
    start, mrr, term, logit = m.signup_date, m.base_mrr, 1, m.risk_logit
    while True:
        end = start + pd.DateOffset(years=1)
        p_churn = sigmoid(logit)
        churns = rng.random() < p_churn
        truth.append({"merchant_id": m.merchant_id, "contract_term": term,
                      "renewal_date": end.date(), "churn_probability": round(p_churn, 4),
                      "will_churn": bool(churns), "renewal_in_future": bool(end >= AS_OF)})
        contract = {"contract_id": f"C-{m.merchant_id}-{term:02d}", "merchant_id": m.merchant_id,
                    "contract_term": term, "contract_start_date": start.date(),
                    "contract_end_date": end.date(), "contracted_mrr": round(mrr, 2)}
        if end >= AS_OF:
            contract["contract_status"] = "active"
            m.contracts.append(contract)
            if churns:  # destined to churn at upcoming renewal -> decay is visible already
                m.decline_start = end - pd.Timedelta(days=DECLINE_WINDOW_DAYS)
                m.decline_end = end
            return
        if churns:
            contract["contract_status"] = "cancelled"
            m.contracts.append(contract)
            m.churn_date = end
            m.decline_start = end - pd.Timedelta(days=DECLINE_WINDOW_DAYS)
            m.decline_end = end
            return
        contract["contract_status"] = "renewed"
        m.contracts.append(contract)
        # renewal pricing: healthy accounts expand, shaky ones downgrade
        r = rng.random()
        p_expand = {"Starter": 0.12, "Growth": 0.30, "Enterprise": 0.45}[m.tier]
        if r < p_expand and logit < -1.0:
            mrr *= rng.uniform(1.10, 1.40)
        elif r > 0.88 and logit > -1.5:
            mrr *= rng.uniform(0.60, 0.85)
        start, term, logit = end, term + 1, logit - 0.4  # tenure lowers risk


def decline_multiplier(m: Merchant, dates: pd.DatetimeIndex) -> np.ndarray:
    mult = np.ones(len(dates))
    if m.decline_start is None:
        return mult
    progress = ((dates - m.decline_start).days / DECLINE_WINDOW_DAYS).to_numpy()
    in_window = (progress >= 0) & (dates < m.decline_end)
    mult[in_window] = 1.0 - 0.65 * np.clip(progress[in_window], 0, 1)
    return mult


def build_invoices(m: Merchant, rng: np.random.Generator) -> list[dict]:
    """One invoice per month of service (billed monthly on the annual contract)."""
    rows = []
    first_month = m.signup_date.to_period("M").to_timestamp()
    end = min(m.churn_date, AS_OF) if m.churn_date is not None else AS_OF
    end_month = end.to_period("M").to_timestamp()
    month, k, mid_term_bump = first_month, 0, 1.0
    while month < end_month:
        contract = m.contracts[min(k // 12, len(m.contracts) - 1)]
        if k % 12 == 0:
            mid_term_bump = 1.0  # renewal resets price to the new contracted MRR
        if m.tier == "Enterprise" and m.risk_logit < -1.5 and rng.random() < 0.02:
            mid_term_bump *= rng.uniform(1.05, 1.15)  # added locations mid-term
        amount = round(contract["contracted_mrr"] * mid_term_bump, 2)
        rows.append({"invoice_id": f"INV-{m.merchant_id}-{month:%Y%m}", "merchant_id": m.merchant_id,
                     "invoice_month": month.date(), "mrr_amount": amount,
                     "currency": "CAD", "issued_at": (month + pd.Timedelta(hours=6)).to_pydatetime()})
        month, k = month + pd.DateOffset(months=1), k + 1
    return rows


def build_daily_activity(m: Merchant, rng: np.random.Generator) -> pd.DataFrame:
    first_sale = m.signup_date + pd.Timedelta(days=m.ttv_days)
    end = min(m.churn_date, AS_OF) if m.churn_date is not None else AS_OF
    if first_sale >= end:
        return pd.DataFrame()
    dates = pd.date_range(first_sale, end - pd.Timedelta(days=1), freq="D")
    base = {"Starter": 1.5, "Growth": 3.0 * np.sqrt(m.locations),
            "Enterprise": 4.0 * m.locations ** 0.8}[m.tier]
    ramp = np.clip((np.arange(len(dates)) + 1) / 60, 0.25, 1.0)
    season = np.array([SEASONALITY[x] for x in dates.month])
    lam = base * ramp * season * WEEKDAY[dates.day_of_week] * decline_multiplier(m, dates)
    lam *= rng.lognormal(0, 0.15, size=len(dates))
    sold = rng.poisson(lam)
    sold[0] = max(sold[0], 1)  # first sale defines time-to-value
    avg_value = INDUSTRIES[m.industry][2]
    sales_amt = np.round(sold * avg_value * rng.lognormal(0, 0.2, size=len(dates)), 2)
    redeemed = rng.poisson(np.roll(lam, 21) * 0.75)
    redeemed[:21] = rng.poisson(lam[:21] * 0.2)
    return pd.DataFrame({
        "merchant_id": m.merchant_id, "activity_date": dates.date,
        "gift_cards_sold": sold, "gift_card_sales_amount": sales_amt,
        "gift_card_redemptions": redeemed,
        "gift_card_redeemed_amount": np.round(redeemed * avg_value * 0.9, 2),
        "loyalty_enrollments": rng.poisson(lam * 0.6),
        "loyalty_visits": rng.poisson(lam * 3.0),
    })


def build_portal_sessions(m: Merchant, rng: np.random.Generator, fake: Faker) -> list[dict]:
    end = min(m.churn_date, AS_OF) if m.churn_date is not None else AS_OF
    weeks = pd.date_range(m.signup_date, end - pd.Timedelta(days=7), freq="7D")
    if len(weeks) == 0:
        return []
    rate = {"Starter": 1.0, "Growth": 2.5, "Enterprise": 6.0}[m.tier]
    engagement = np.exp(-0.25 * (m.risk_logit + 2.3))  # risky merchants log in less
    mult = decline_multiplier(m, weeks) ** 1.5
    counts = rng.poisson(rate * engagement * mult)
    users = [fake.user_name() for _ in range(max(1, min(m.locations, 5)))]
    rows = []
    for week, c in zip(weeks, counts):
        for _ in range(c):
            ts = week + pd.Timedelta(minutes=int(rng.integers(0, 7 * 24 * 60)))
            if ts >= end:
                continue
            rows.append({"merchant_id": m.merchant_id, "portal_user": rng.choice(users),
                         "session_started_at": ts.to_pydatetime(),
                         "duration_minutes": int(max(1, rng.lognormal(2.2, 0.6))),
                         "feature_used": rng.choice(PORTAL_FEATURES, p=[0.3, 0.3, 0.15, 0.15, 0.1])})
    return rows


def build_support_tickets(m: Merchant, rng: np.random.Generator) -> list[dict]:
    end = min(m.churn_date, AS_OF) if m.churn_date is not None else AS_OF
    months = pd.date_range(m.signup_date, end, freq="30D")
    base_rate = {"Starter": 0.3, "Growth": 0.6, "Enterprise": 1.5}[m.tier]
    rows = []
    for mstart in months:
        days_since_signup = (mstart - m.signup_date).days
        in_decline = (m.decline_start is not None and m.decline_start <= mstart < m.decline_end)
        rate = base_rate * (2.0 if days_since_signup < 60 else 1.0) * (2.5 if in_decline else 1.0)
        if m.pos_integration == "manual" and days_since_signup < 90:
            rate *= 1.5
        for _ in range(rng.poisson(rate)):
            created = mstart + pd.Timedelta(minutes=int(rng.integers(0, 30 * 24 * 60)))
            if created >= end:
                continue
            if in_decline:
                cat = rng.choice(["billing", "bug", "integration", "how_to"], p=[0.35, 0.3, 0.2, 0.15])
                csat_mu = 2.6
            elif days_since_signup < 60:
                cat = rng.choice(["integration", "how_to", "billing", "bug"], p=[0.45, 0.35, 0.1, 0.1])
                csat_mu = 4.0 if m.ttv_days <= 45 else 3.2
            else:
                cat = rng.choice(["how_to", "billing", "bug", "integration", "feature_request"],
                                 p=[0.35, 0.2, 0.2, 0.1, 0.15])
                csat_mu = 4.3
            rows.append(_ticket(m, rng, created, cat, csat_mu))
    # cancellation request shortly before a non-renewal
    if m.decline_end is not None and rng.random() < 0.6:
        created = m.decline_end - pd.Timedelta(days=int(rng.integers(20, 61)))
        if created < AS_OF:
            rows.append(_ticket(m, rng, created, "cancellation_request", 2.0, priority="high"))
    return rows


def _ticket(m, rng, created, category, csat_mu, priority=None) -> dict:
    resolved = (created + pd.Timedelta(hours=float(rng.exponential(30)))).floor("s")
    if resolved >= AS_OF:
        resolved = None
    csat = None
    if resolved is not None and rng.random() < 0.55:
        csat = int(np.clip(round(rng.normal(csat_mu, 0.8)), 1, 5))
    return {"merchant_id": m.merchant_id, "created_at": created.to_pydatetime(),
            "resolved_at": resolved.to_pydatetime() if resolved is not None else None,
            "category": category,
            "priority": priority or rng.choice(["low", "normal", "high"], p=[0.3, 0.55, 0.15]),
            "csat_score": csat}


def write(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # microsecond timestamps: Spark cannot read nanosecond Parquet timestamps
    df.to_parquet(path, index=False, coerce_timestamps="us", allow_truncated_timestamps=True)
    print(f"  wrote {path.relative_to(ROOT)}  ({len(df):,} rows)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--merchants", type=int, default=400)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", type=Path, default=ROOT / "data")
    args = ap.parse_args()

    rng = np.random.default_rng(args.seed)
    fake = Faker("en_CA")
    Faker.seed(args.seed)

    merchants = build_merchants(args.merchants, rng, fake)
    truth: list[dict] = []
    for m in merchants:
        simulate_contracts(m, rng, truth)

    invoices, sessions, tickets, activity = [], [], [], []
    for m in merchants:
        invoices += build_invoices(m, rng)
        sessions += build_portal_sessions(m, rng, fake)
        tickets += build_support_tickets(m, rng)
        activity.append(build_daily_activity(m, rng))

    merchants_df = pd.DataFrame([{
        "merchant_id": m.merchant_id, "merchant_name": m.name, "industry": m.industry,
        "region": m.region, "plan_tier": m.tier, "locations_count": m.locations,
        "pos_integration": m.pos_integration, "signup_date": m.signup_date.date(),
        "account_manager": m.account_manager,
    } for m in merchants])
    contracts_df = pd.DataFrame([c for m in merchants for c in m.contracts])
    sessions_df = pd.DataFrame(sessions).sort_values("session_started_at").reset_index(drop=True)
    sessions_df.insert(0, "session_id", [f"S{i:07d}" for i in range(1, len(sessions_df) + 1)])
    tickets_df = pd.DataFrame(tickets).sort_values("created_at").reset_index(drop=True)
    tickets_df.insert(0, "ticket_id", [f"T{i:06d}" for i in range(1, len(tickets_df) + 1)])
    tickets_df["csat_score"] = tickets_df["csat_score"].astype("Int64")
    activity_df = pd.concat([a for a in activity if not a.empty], ignore_index=True)

    raw = args.out / "raw"
    print(f"LoyaltyCo synthetic data (seed={args.seed}, as of {AS_OF.date()}):")
    write(merchants_df, raw / "merchants.parquet")
    write(contracts_df, raw / "contracts.parquet")
    write(pd.DataFrame(invoices), raw / "invoices.parquet")
    write(activity_df, raw / "daily_activity.parquet")
    write(sessions_df, raw / "portal_sessions.parquet")
    write(tickets_df, raw / "support_tickets.parquet")
    write(pd.DataFrame(truth), args.out / "ground_truth" / "renewal_outcomes.parquet")


if __name__ == "__main__":
    main()
