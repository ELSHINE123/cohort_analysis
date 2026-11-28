"""Unit tests for canonical Pydantic edge contracts in src/schemas.py."""

from datetime import date

import pytest
from pydantic import ValidationError

from src.schemas import (
    PlanTier,
    ProductEventRecord,
    Status,
    SubscriptionRecord,
    SupportTicketRecord,
    TicketPriority,
    TicketStatus,
)


def test_subscription_valid_record() -> None:
    """Verify a well-formed subscription record passes edge validation."""
    record = SubscriptionRecord(
        account_id="ACC-0001",
        account_name="Acme Corp",
        plan_tier="Enterprise",
        signup_date="2025-01-15",
        billing_month="2025-02-01",
        mrr_usd=1200.0,
        contracted_seats=10,
        failed_payment_count=0,
        status="Active",
    )
    assert record.plan_tier == PlanTier.ENTERPRISE
    assert record.status == Status.ACTIVE
    assert record.signup_date == date(2025, 1, 15)


@pytest.mark.parametrize(
    "overrides",
    [
        {"mrr_usd": -1.0},          # Negative revenue must fail ge=0 guard
        {"contracted_seats": 0},    # Zero-seat accounts break per-seat velocity division
        {"plan_tier": "Ultimate"},  # Unknown tier outside PlanTier enum
        {"status": "Paused"},       # Unknown status outside Status enum
        {"failed_payment_count": -2},
    ],
)
def test_subscription_rejects_invalid_values(overrides: dict) -> None:
    """Verify Pydantic rejects boundary and enum violations on SubscriptionRecord."""
    payload = {
        "account_id": "ACC-0001",
        "account_name": "Acme Corp",
        "plan_tier": "Growth",
        "signup_date": "2025-01-01",
        "billing_month": "2025-01-01",
        "mrr_usd": 396.0,
        "contracted_seats": 5,
        "failed_payment_count": 0,
        "status": "Active",
        **overrides,
    }
    with pytest.raises(ValidationError):
        SubscriptionRecord(**payload)


def test_product_event_rejects_negative_counts() -> None:
    """Verify negative telemetry counts are rejected before reaching SQL."""
    with pytest.raises(ValidationError):
        ProductEventRecord(
            account_id="ACC-0001",
            event_date="2025-03-10",
            active_users=-1,
            login_count=4,
            feature_clicks=12,
        )


def test_support_ticket_allows_null_resolution_for_open_tickets() -> None:
    """Open tickets have not been resolved yet, so resolution_hours=None must pass."""
    ticket = SupportTicketRecord(
        ticket_id="TKT-100",
        account_id="ACC-0001",
        created_date="2025-04-01",
        priority=TicketPriority.URGENT,
        resolution_hours=None,
        status=TicketStatus.OPEN,
    )
    assert ticket.resolution_hours is None

    # Negative resolution latency is physically impossible and must fail
    with pytest.raises(ValidationError):
        SupportTicketRecord(
            ticket_id="TKT-101",
            account_id="ACC-0001",
            created_date="2025-04-01",
            priority=TicketPriority.HIGH,
            resolution_hours=-5.0,
            status=TicketStatus.RESOLVED,
        )
