import random
from datetime import date, timedelta
from typing import List, Dict, Any
from faker import Faker
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import os

from src.schemas import (
    SubscriptionRecord,
    ProductEventRecord,
    SupportTicketRecord,
    PlanTier,
    Status,
    TicketPriority,
    TicketStatus,
)

# Seed for 100% reproducibility across all machines
fake = Faker()
Faker.seed(42)
random.seed(42)


def generate_account_profiles(num_accounts: int = 500) -> List[Dict[str, Any]]:
    accounts = []
    start_date = date(2025, 1, 1)

    for i in range(1, num_accounts + 1):
        account_id = f"ACC-{i:04d}"
        account_name = fake.company()

        # 1. Plan Tier Distribution
        plan_tier = random.choices(
            [PlanTier.STARTER, PlanTier.GROWTH, PlanTier.ENTERPRISE],
            weights=[0.60, 0.30, 0.10],  # 60% Starter, 30% Growth, 10% Enterprise
        )[0]

        # 2. Seats and MRR based on tier
        if plan_tier == PlanTier.STARTER:
            contracted_seats = random.randint(3, 10)
            seat_price = 29.0
        elif plan_tier == PlanTier.GROWTH:
            contracted_seats = random.randint(11, 30)
            seat_price = 22.0
        else:
            contracted_seats = random.randint(31, 100)
            seat_price = 15.0

        mrr_usd = round(contracted_seats * seat_price, 2)

        # 3. Behavioral Persona
        persona = random.choices(
            ["healthy", "silent_churn", "friction_churn"],
            weights=[0.65, 0.20, 0.15],
        )[0]

        # 4. Signup date spread across 2025
        signup_date = start_date + timedelta(days=random.randint(0, 300))

        # 5. Lifespan (churners cancel after 3 to 8 months)
        lifespan_months = random.randint(3, 8) if persona != "healthy" else None

        accounts.append({
            "account_id": account_id,
            "account_name": account_name,
            "plan_tier": plan_tier,
            "contracted_seats": contracted_seats,
            "mrr_usd": mrr_usd,
            "persona": persona,
            "signup_date": signup_date,
            "lifespan_months": lifespan_months,
        })

    return accounts


def generate_subscriptions(accounts: List[Dict[str, Any]]) -> List[SubscriptionRecord]:
    subscription_records = []
    # Simulate through the end of 2025 (12 Months: Jan to Dec 2025)
    months_2025 = [date(2025, m, 1) for m in range(1, 13)]

    for acc in accounts:
        # Initial signup month
        signup_month = date(acc["signup_date"].year, acc["signup_date"].month, 1)
        active_months_count = 0
        has_churned = False

        for current_month in months_2025:
            # 1. Skip months before the account even signed up
            if current_month < signup_month:
                continue

            # 2. Logic to check if account has reached its churn lifespan
            if acc["lifespan_months"] is not None and active_months_count >= acc["lifespan_months"]:
                has_churned = True

            # 3. Determine status, MRR, and failed payments
            if has_churned:
                status = Status.CHURNED
                mrr_usd = 0.0
                failed_payments = 0
            else:
                status = Status.ACTIVE
                mrr_usd = acc["mrr_usd"]

                # Friction churners get failed payment retries before churn
                if acc["persona"] == "friction_churn" and active_months_count == (acc["lifespan_months"] - 1):
                    failed_payments = random.choice([1, 2, 3])
                else:
                    failed_payments = 0

                active_months_count += 1

            # 4. Validate through Pydantic
            record = SubscriptionRecord(
                account_id=acc["account_id"],
                account_name=acc["account_name"],
                plan_tier=acc["plan_tier"],
                signup_date=acc["signup_date"],
                billing_month=current_month,
                mrr_usd=mrr_usd,
                contracted_seats=acc["contracted_seats"],
                failed_payment_count=failed_payments,
                status=status,
            )
            subscription_records.append(record)

            # If they churned, record the churn month snapshot and stop generating further months
            if has_churned:
                break

    return subscription_records



def generate_product_events(accounts: List[Dict[str, Any]]) -> List[ProductEventRecord]:
    event_records = []
    end_date = date(2025, 12, 31)

    for acc in accounts:
        signup_date = acc["signup_date"]
        seats = acc["contracted_seats"]
        persona = acc["persona"]

        # If churned, activity ends on their churn date
        if acc["lifespan_months"] is not None:
            account_end_date = signup_date + timedelta(days=acc["lifespan_months"] * 30)
            account_end_date = min(account_end_date, end_date)
        else:
            account_end_date = end_date

        total_days = (account_end_date - signup_date).days
        if total_days <= 0:
            continue

        for day_offset in range(total_days + 1):
            current_date = signup_date + timedelta(days=day_offset)
            is_weekend = current_date.weekday() >= 5
            days_before_end = total_days - day_offset

            # 1. Base Active Users
            if persona == "healthy":
                base_rate = random.uniform(0.65, 0.90)
            elif persona == "friction_churn":
                base_rate = random.uniform(0.40, 0.70)
            else:  # silent_churn
                # If within the last 35 days, apply steep decay!
                if days_before_end <= 35:
                    base_rate = random.uniform(0.05, 0.25)
                else:
                    base_rate = random.uniform(0.55, 0.80)

            # Adjust for weekends (less office usage)
            if is_weekend:
                base_rate *= 0.15

            # 2. Determine how many users are active
            active_users = max(0, min(seats, round(seats * base_rate)))

            # 3. Logins and Clicks
            if active_users == 0:
                login_count = 0
                feature_clicks = 0
            else:
                login_count = active_users * random.randint(1, 3)
                feature_clicks = active_users * random.randint(5, 25)

            # 4. Pydantic Validation
            event_records.append(
                ProductEventRecord(
                    account_id=acc["account_id"],
                    event_date=current_date,
                    active_users=active_users,
                    login_count=login_count,
                    feature_clicks=feature_clicks,
                )
            )

    return event_records


def generate_support_tickets(accounts: List[Dict[str, Any]]) -> List[SupportTicketRecord]:
    ticket_records = []
    ticket_counter = 1

    for acc in accounts:
        persona = acc["persona"]
        signup_date = acc["signup_date"]

        # 1. Silent churners never file tickets
        if persona == "silent_churn":
            continue

        # 2. Determine ticket volume
        if persona == "healthy":
            num_tickets = random.choice([0, 1, 2])
        else:  # friction_churn
            num_tickets = random.randint(3, 7)

        for _ in range(num_tickets):
            ticket_id = f"TCK-{ticket_counter:05d}"
            ticket_counter += 1

            # Ticket created between signup and end of active period
            lifespan_days = acc["lifespan_months"] * 30 if acc["lifespan_months"] else 300
            created_offset = random.randint(5, max(6, lifespan_days))
            created_date = signup_date + timedelta(days=created_offset)

            if persona == "healthy":
                priority = random.choices(
                    [TicketPriority.LOW, TicketPriority.MEDIUM],
                    weights=[0.70, 0.30]
                )[0]
                resolution_hours = round(random.uniform(2.0, 18.0), 1)
                status = random.choice([TicketStatus.RESOLVED, TicketStatus.CLOSED])
            else:  # friction_churn
                priority = random.choices(
                    [TicketPriority.HIGH, TicketPriority.URGENT],
                    weights=[0.60, 0.40]
                )[0]
                # 30% chance the urgent ticket is still OPEN
                if random.random() < 0.30:
                    resolution_hours = None
                    status = TicketStatus.OPEN
                else:
                    resolution_hours = round(random.uniform(48.0, 120.0), 1)
                    status = TicketStatus.RESOLVED

            ticket_records.append(
                SupportTicketRecord(
                    ticket_id=ticket_id,
                    account_id=acc["account_id"],
                    created_date=created_date,
                    priority=priority,
                    resolution_hours=resolution_hours,
                    status=status,
                )
            )

    return ticket_records


def generate_all_datasets(num_accounts: int = 500, output_dir: str = "data/sample") -> None:
    os.makedirs(output_dir, exist_ok=True)
    print(f"\n🚀 Simulating {num_accounts} B2B SaaS accounts...")

    # 1. Generate master accounts
    accounts = generate_account_profiles(num_accounts)

    # 2. Generate the 3 canonical tables
    subs = generate_subscriptions(accounts)
    events = generate_product_events(accounts)
    tickets = generate_support_tickets(accounts)

    # 3. Convert to Pandas DataFrames (Enums to strings)
    df_subs = pd.DataFrame([r.model_dump(mode="python") for r in subs])
    df_events = pd.DataFrame([r.model_dump(mode="python") for r in events])
    df_tickets = pd.DataFrame([r.model_dump(mode="python") for r in tickets])

    # Convert Enum objects to clean string values for Parquet & CSV compatibility
    df_subs["plan_tier"] = df_subs["plan_tier"].apply(lambda x: x.value if hasattr(x, "value") else str(x))
    df_subs["status"] = df_subs["status"].apply(lambda x: x.value if hasattr(x, "value") else str(x))
    df_tickets["priority"] = df_tickets["priority"].apply(lambda x: x.value if hasattr(x, "value") else str(x))
    df_tickets["status"] = df_tickets["status"].apply(lambda x: x.value if hasattr(x, "value") else str(x))

    # 4. Save to Parquet and CSV
    print(f"📦 Writing datasets to {output_dir}/...")
    
    # Subscriptions
    df_subs.to_parquet(f"{output_dir}/subscriptions.parquet", index=False)
    df_subs.to_csv(f"{output_dir}/subscriptions.csv", index=False)
    print(f"  ✓ subscriptions: {len(df_subs):,} rows (.parquet & .csv)")

    # Product Events
    df_events.to_parquet(f"{output_dir}/product_events.parquet", index=False)
    df_events.to_csv(f"{output_dir}/product_events.csv", index=False)
    print(f"  ✓ product_events: {len(df_events):,} rows (.parquet & .csv)")

    # Support Tickets
    df_tickets.to_parquet(f"{output_dir}/support_tickets.parquet", index=False)
    df_tickets.to_csv(f"{output_dir}/support_tickets.csv", index=False)
    print(f"  ✓ support_tickets: {len(df_tickets):,} rows (.parquet & .csv)")

    print("\n All synthetic benchmark datasets generated successfully!")


if __name__ == "__main__":
    generate_all_datasets(500)