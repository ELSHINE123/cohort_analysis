"""Regression and financial-invariant tests for DuckDB SQL models via AnalyticsEngine."""

from datetime import date

import pandas as pd
import pytest

from src.engine.analytics import AnalyticsEngine


@pytest.fixture(scope="module")
def engine() -> AnalyticsEngine:
    """Provide a shared AnalyticsEngine bound to the default sample Parquet data."""
    return AnalyticsEngine()


def test_cohort_retention_month_zero_baseline(engine: AnalyticsEngine) -> None:
    """Every cohort's Month 0 (signup month) must start at exactly 100.0% retention."""
    df_cohort = engine.get_cohort_retention()
    assert not df_cohort.empty

    m0 = df_cohort[df_cohort["month_offset"] == 0]
    assert not m0.empty
    assert (m0["logo_retention_rate"] == 100.0).all()
    assert (m0["net_active_dollar_retention_rate"] == 100.0).all()
    assert (df_cohort["logo_retention_rate"] >= 0.0).all()


def test_mrr_waterfall_accounting_balance_invariant(engine: AnalyticsEngine) -> None:
    """
    Verify the fundamental SaaS MRR accounting identity across all 12 months:
      1) net_mrr_change == new + expansion + contraction + churn
      2) ending_mrr[t] == ending_mrr[t-1] + net_mrr_change[t]
    """
    df_wf = engine.get_mrr_waterfall()
    assert len(df_wf) == 12

    # Identity 1: sum of movement components equals net change
    computed_net = (
        df_wf["new_mrr"]
        + df_wf["expansion_mrr"]
        + df_wf["contraction_mrr"]
        + df_wf["churn_mrr"]
    )
    assert (computed_net.round(2) == df_wf["net_mrr_change"].round(2)).all()

    # Identity 2: cumulative stock reconciles month-over-month
    prior_ending = df_wf["ending_mrr"].shift(1, fill_value=0.0)
    expected_ending = (prior_ending + df_wf["net_mrr_change"]).round(2)
    assert (expected_ending == df_wf["ending_mrr"].round(2)).all()


def test_health_scoring_bounds_and_tier_thresholds(engine: AnalyticsEngine) -> None:
    """Verify 3-pillar scores sum accurately, stay within [0, 100], and map to tiers."""
    df_health = engine.get_health_scores()
    assert not df_health.empty

    pillar_sum = (
        df_health["usage_score"]
        + df_health["support_score"]
        + df_health["billing_score"]
    )
    assert (pillar_sum == df_health["composite_health_score"]).all()
    assert df_health["composite_health_score"].between(0, 100).all()

    # Verify Risk Tier classification boundaries
    for _, row in df_health.iterrows():
        score = row["composite_health_score"]
        tier = row["churn_risk_tier"]
        if score >= 80:
            assert tier == "Healthy"
        elif score >= 50:
            assert tier == "At-Risk"
        else:
            assert tier == "Critical"


def test_dynamic_dataframe_swap_and_reset() -> None:
    """
    Verify register_dataframe() replaces DuckDB views in memory without touching disk,
    and reset_to_default_sources() cleanly restores the sample dataset.
    """
    local_engine = AnalyticsEngine()
    default_mrr = float(local_engine.get_mrr_waterfall()["ending_mrr"].iloc[-1])

    # Swap in a tiny 1-account custom subscription dataset
    custom_subs = pd.DataFrame([
        {
            "account_id": "CUSTOM-1",
            "account_name": "Custom Co",
            "plan_tier": "Enterprise",
            "signup_date": date(2026, 1, 1),
            "billing_month": date(2026, 1, 1),
            "mrr_usd": 2500.0,
            "contracted_seats": 20,
            "failed_payment_count": 0,
            "status": "Active",
        }
    ])
    local_engine.register_dataframe("subscriptions", custom_subs)
    custom_wf = local_engine.get_mrr_waterfall()
    assert len(custom_wf) == 1
    assert float(custom_wf["ending_mrr"].iloc[0]) == 2500.0

    # Reset must restore the original sample portfolio MRR
    local_engine.reset_to_default_sources()
    restored_mrr = float(local_engine.get_mrr_waterfall()["ending_mrr"].iloc[-1])
    assert restored_mrr == default_mrr
