-- Anchor rolling windows dynamically to the latest event date in the dataset
WITH event_anchor AS (
    SELECT MAX(event_date)::DATE AS anchor_date
    FROM product_events
),

-- Calculating Usage Metrics
usage_metrics AS (
    SELECT
        pe.account_id,
        -- Total Interactions = logins + feature clicks
        -- Window 1: Recent (Last 14 days)
        ROUND(SUM(CASE WHEN pe.event_date >= ea.anchor_date - INTERVAL '14 days' THEN (pe.login_count + pe.feature_clicks) ELSE 0 END) / 14.0, 2) AS recent_daily_events,
        -- Window 2: Baseline (Days 15 to 45 ago)
        ROUND(SUM(CASE WHEN pe.event_date BETWEEN ea.anchor_date - INTERVAL '45 days' AND ea.anchor_date - INTERVAL '15 days' THEN (pe.login_count + pe.feature_clicks) ELSE 0 END) / 31.0, 2) AS baseline_daily_events
    FROM
        product_events pe
    CROSS JOIN
        event_anchor ea
    GROUP BY
        pe.account_id
),

-- Step 2: Customer Frustration and Support SLA Breaches (30 Points)
support_friction AS (
    SELECT
        account_id,
        -- Count of open urgent/high priority tickets
        SUM(CASE WHEN status IN ('Open', 'Pending') AND priority IN ('High', 'Urgent') THEN 1 ELSE 0 END) AS urgent_open_tickets,
        -- Count of tickets exceeding 48 hours to resolve
        SUM(CASE WHEN resolution_hours > 48.0 THEN 1 ELSE 0 END) AS sla_breached_tickets
    FROM
        support_tickets
        GROUP BY account_id
),

latest_subscription AS (
    SELECT
        *,
        CASE
            WHEN failed_payment_count = 0 THEN 30
            WHEN failed_payment_count = 1 THEN 15
            ELSE 0
        END AS billing_score
    FROM
        subscriptions
    WHERE billing_month = (SELECT MAX(billing_month) FROM subscriptions
    )
      AND status = 'Active'
),

-- Step 4: Join all 3 pillars and compute individual sub-scores
scored_accounts AS (
    SELECT
        ls.account_id,
        ls.account_name,
        ls.plan_tier,
        ls.signup_date,
        ls.mrr_usd,
        ls.contracted_seats,
        ls.billing_score,

        -- 1. Usage Velocity Score (0 to 40)
        COALESCE(
            CASE 
                -- Brand new account with no baseline but active recently
                WHEN um.baseline_daily_events = 0 THEN 
                    CASE WHEN um.recent_daily_events > 0 THEN 40 ELSE 0 END
                -- Healthy activity (>= 80% of baseline maintained)
                WHEN (um.recent_daily_events / um.baseline_daily_events) >= 0.80 THEN 40
                -- Mild decay (50% to 79%)
                WHEN (um.recent_daily_events / um.baseline_daily_events) >= 0.50 THEN 25
                -- Severe silent decay (20% to 49%)
                WHEN (um.recent_daily_events / um.baseline_daily_events) >= 0.20 THEN 10
                -- Abandoned / Ghost account (< 20%)
                ELSE 0
            END,
            0
        ) AS usage_score,

        -- 2. Support Friction Score (0 to 30)
        GREATEST(
            0,
            30 
            - (COALESCE(sf.urgent_open_tickets, 0) * 10) 
            - (COALESCE(sf.sla_breached_tickets, 0) * 5)
        ) AS support_score,

        -- Keep raw metrics visible for Customer Success drill-downs
        COALESCE(um.recent_daily_events, 0.0) AS recent_daily_events,
        COALESCE(um.baseline_daily_events, 0.0) AS baseline_daily_events,
        COALESCE(sf.urgent_open_tickets, 0) AS urgent_open_tickets

    FROM latest_subscription ls
    LEFT JOIN usage_metrics um ON ls.account_id = um.account_id
    LEFT JOIN support_friction sf ON ls.account_id = sf.account_id
)

-- FINAL OUTPUT: Executive Early-Warning Health Scorecard
SELECT
    account_id,
    account_name,
    plan_tier,
    mrr_usd,
    contracted_seats,
    usage_score,
    support_score,
    billing_score,
    -- Composite 0 to 100 Score
    (usage_score + support_score + billing_score) AS composite_health_score,
    -- Churn Risk Tier
    CASE
        WHEN (usage_score + support_score + billing_score) >= 80 THEN 'Healthy'
        WHEN (usage_score + support_score + billing_score) >= 50 THEN 'At-Risk'
        ELSE 'Critical'
    END AS churn_risk_tier,
    recent_daily_events,
    baseline_daily_events,
    urgent_open_tickets
FROM scored_accounts
-- Float highest revenue, lowest health accounts to the very top!
ORDER BY composite_health_score ASC, mrr_usd DESC;