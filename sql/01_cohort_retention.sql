-- STEP 1: Assign each account to their initial signup Cohort Month (Month O)

WITH account_cohorts AS (
    SELECT
        account_id,
        account_name,
        plan_tier,
        signup_date,
        DATE_TRUNC('month', signup_date)::DATE AS cohort_month
    FROM read_parquet('data/sample/subscriptions.parquet')
    GROUP BY
        account_id,
        account_name,
        plan_tier,
        signup_date
),

-- Step 2: Calculate Month 0 baseline size (starting accounts & starting MRR)

    cohort_starting_sizes AS (
        SELECT
            ac.cohort_month,
            -- Count uniqie starting accounts (logos) at Month 0
            COUNT(DISTINCT s.account_id) AS starting_acc,
            -- Sum total starting revenue (MRR) at Month O
            ROUND(SUM(s.mrr_usd)) AS starting_mrr
        FROM read_parquet('data/sample/subscriptions.parquet') s
        JOIN account_cohorts ac ON s.account_id = ac.account_id
        -- Filter for the signup month (Month 0)
        WHERE s.billing_month = ac.cohort_month
        GROUP BY ac.cohort_month
),

-- Step 3: Measure active accounts and active MRR at each month offset

    monthly_activity AS (
        SELECT
            ac.cohort_month,
            -- Calculate the lifecycle age (Month 0, Month 1, Month 1....)
            DATE_DIFF('month', ac.cohort_month, s.billing_month) AS month_offset,
            -- Count only accounts actively billed in this month offset
            COUNT(DISTINCT CASE WHEN s.status = 'Active' THEN s.account_id END) AS active_accounts,
            -- Sum revenue from actively billed accounts
            ROUND(SUM(CASE WHEN s.status = 'Active' THEN s.mrr_usd ELSE 0 END), 2) AS active_mrr
            FROM read_parquet('data/sample/subscriptions.parquet') s
            JOIN account_cohorts ac ON s.account_id = ac.account_id
            GROUP BY
                ac.cohort_month,
                month_offset
)

--- FINAL OUTPUT: SaaS Cohort Retention & Net Dollar Retention (NDR) Table

SELECT
    ma.cohort_month,
    ma.month_offset,
    cs.starting_acc AS starting_acc,
    ma.active_accounts,
    -- 1. Logo Retention Rate (%) = ( Active \ Starting) * 100
    ROUND((ma.active_accounts * 100.0) / cs.starting_acc, 1) AS logo_retention_rate,
    cs.starting_mrr,
    ma.active_mrr,
    --2 Net Dollar Retention (%) = ( Active MRR / Starting MRR) * 100
    ROUND((ma.active_mrr * 100) / cs.starting_mrr, 1) AS net_active_dollar_retention_rate
    FROM monthly_activity ma
    JOIN cohort_starting_sizes cs ON ma.cohort_month = cs.cohort_month
    ORDER BY
    ma.cohort_month,
    ma.month_offset;