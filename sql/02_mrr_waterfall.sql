-- Model 02: Saas Monthly MRR Movement Waterfall Analysis using CTEs and Window functions

WITH account_lags AS (
    SELECT
        account_id,
        account_name,
        plan_tier,
        billing_month,
        mrr_usd AS current_mrr,
        status,
        -- Use Window Function to calculate lags fir reusability
        LAG(mrr_usd, 1, 0.0) OVER (
            PARTITION BY account_id
            ORDER BY billing_month
        ) AS prior_mrr
        FROM read_parquet('data/sample/subscriptions.parquet')
),

-- Step 2: Reuse all columns from step 1, and append the movement calculations

mrr_deltas AS (
    SELECT
        *,
        ROUND(current_mrr - prior_mrr, 2) AS mrr_change,
        CASE
            WHEN prior_mrr = 0.0 AND current_mrr > 0 THEN 'New'
            WHEN current_mrr > prior_mrr AND prior_mrr > 0 THEN 'Expansion'
            WHEN current_mrr < prior_mrr AND current_mrr > 0 THEN 'Contraction'
            WHEN current_mrr = 0.0 AND prior_mrr > 0 THEN 'Churn'
            ELSE 'Retained'
        END AS movement_type
    FROM account_lags
)


-- FINAL OUTPUT: Monthly Saa S MRR WaterFall Rollup (Executive View)

SELECT
    billing_month,
    --1. New Revenue from fresh signups
    ROUND(SUM(CASE WHEN movement_type = 'New' THEN current_mrr ELSE 0 END), 2) AS new_mrr,
    -- 2. Upgrades & Seat Expansions
    ROUND(SUM(CASE WHEN movement_type = 'Expansion' THEN mrr_change ELSE 0 END), 2) AS expansion_mrr,
    -- 3. Downgrades or contractions
    ROUND(SUM(CASE WHEN movement_type = 'Contraction' THEN mrr_change ELSE 0 END), 2) AS contraction_mrr,
    -- 4. Cancellations or Churn
    ROUND(SUM(CASE WHEN movement_type = 'Churn' THEN mrr_change ELSE 0 END), 2) AS churn_mrr,
    -- 5. Net month-over-month Change
    ROUND(SUM(mrr_change), 2) AS net_mrr_change,
    --6. Total Ending MRR for the Month
    ROUND(SUM(CASE WHEN status = 'Active' THEN current_mrr ELSE 0 END), 2) AS ending_mrr
FROM 
    mrr_deltas
GROUP BY
    billing_month
ORDER BY
    billing_month;
