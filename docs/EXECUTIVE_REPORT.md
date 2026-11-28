# ⚡ PulseFlow Analytics — FY2025 Executive Retention & Churn Intelligence Report

**Prepared For:** Executive Leadership, Revenue Operations, and Customer Success  
**Platform:** PulseFlow Analytics (B2B Product Observability & Telemetry SaaS)  
**Reporting Period:** FY2025 (January 2025 – December 2025)  
**Data Source:** DuckDB SQL Analytical Models (`01_cohort_retention.sql`, `02_mrr_waterfall.sql`, `03_health_scoring.sql`)

---

## 1. Executive Summary

PulseFlow Analytics closed FY2025 with **\$130,999.00 in Ending MRR** (**\$1,571,988.00 Annualized Run Rate / ARR**) across **381 active corporate accounts** and **6,196 contracted seats** (average ARPU: **\$343.83/mo**).

While overall portfolio health remains strong (**95.4 / 100** average composite score), two structural risks require immediate operational attention:
1. **Q4 Net Contraction:** After peaking at **\$145,188.00 MRR in October 2025**, new bookings paused in November–December while churn accelerated (**-\$5,690** in Nov, **-\$8,499** in Dec), erasing **\$14,189** of MRR in 60 days.
2. **\$12,060.00 MRR (\$144,720 ARR) Currently at Risk:** **38 active accounts** (33 At-Risk, 5 Critical) show active behavioral decay, unpaid invoice retries, or unresolved urgent support escalations.

---

## 2. FY2025 MRR Movement Waterfall

| Metric | FY2025 Total | Share / Notes |
| :--- | ---: | :--- |
| **Gross New MRR** | +\$169,651.00 | Driven by 10 monthly acquisition cohorts (Jan–Oct) |
| **Expansion MRR** | \$0.00 | No net seat/tier upgrades recorded in active base |
| **Contraction MRR** | \$0.00 | No partial downgrades recorded |
| **Churned MRR** | -\$38,652.00 | **22.8%** of gross new MRR lost to cancellations |
| **Net MRR Change (Ending MRR)** | **+\$130,999.00** | Peak of **\$145,188.00** reached in October 2025 |

### Key Financial Finding
Because **Expansion MRR is \$0.00**, PulseFlow relies 100% on net-new logo acquisition to offset churn. Any slowdown in top-of-funnel signups (as seen in Nov–Dec) immediately turns overall MRR growth negative.

---

## 3. Cohort Retention & Lifecycle Decay

Across all 10 monthly signup cohorts in FY2025, retention follows a distinct **90-day cliff**:

| Lifecycle Age | Cohorts Observed | Avg Logo Retention | Avg Net Dollar Retention (NDR) |
| :---: | :---: | :---: | :---: |
| **Month 0 – Month 2** | 10 | **100.0%** | **100.0%** |
| **Month 3** | 9 | 95.6% | 95.1% |
| **Month 6** | 6 | 78.4% | 81.3% |
| **Month 9** | 3 | 63.0% | 66.5% |
| **Month 11** | 1 | 66.7% | 57.5% |

### Key Cohort Finding
* **Zero Early Churn (M0–M2):** Onboarding is effective during the first 90 days (**100% retention** across every cohort).
* **Month 3–6 Drop-off:** Attrition begins at **Month 3** and steepens through **Month 8 (64.6% logo retention)**, indicating post-onboarding adoption decay rather than initial setup failure.

---

## 4. Portfolio Health & Churn Early-Warning Segmentation

Using the **100-Point Composite Health Index** (40 pts Usage Velocity + 30 pts Support SLA + 30 pts Billing Hygiene):

| Risk Tier | Active Accounts | % of Accounts | Total MRR | % of MRR | Avg Health Score |
| :--- | ---: | ---: | ---: | ---: | :---: |
| **Healthy (80–100)** | 343 | 90.0% | \$118,939.00 | 90.8% | 98.9 |
| **At-Risk (50–79)** | 33 | 8.7% | \$10,600.00 | 8.1% | 68.0 |
| **Critical (<50)** | 5 | 1.3% | \$1,460.00 | 1.1% | 40.0 |
| **Total Active** | **381** | **100.0%** | **\$130,999.00** | **100.0%** | **95.4** |

### Exposure by Subscription Plan Tier
* **Growth Tier:** **\$4,576.00 MRR** at risk (10 At-Risk = \$4,180; 1 Critical = \$396) — *highest dollar exposure*.
* **Starter Tier:** **\$4,379.00 MRR** at risk (20 At-Risk = \$3,915; 3 Critical = \$464) — *highest account volume (23 accounts)*.
* **Enterprise Tier:** **\$3,105.00 MRR** at risk (3 At-Risk = \$2,505; 1 Critical = \$600).

---

## 5. Immediate Triage: Top 5 Critical Accounts

All 5 Critical accounts share **failed payment retries (`billing_score = 0`)** paired with **unresolved urgent support tickets**:

| Account ID | Customer Name | Plan Tier | MRR | Health Score | Urgent Tickets | Primary Drivers |
| :--- | :--- | :--- | ---: | :---: | :---: | :--- |
| `ACC-0265` | **Tran Inc** | Enterprise | \$600 | **30 / 100** | 1 | Billing overdue (`0/30`), Support (`5/30`), Usage dropped (334.6 $\rightarrow$ 230.1 ev/d) |
| `ACC-0340` | **Wood, Ramos and Sampson** | Starter | \$290 | **40 / 100** | 3 | Billing overdue (`0/30`), 3 Urgent open tickets (`0/30` support) |
| `ACC-0220` | **Terry-Martinez** | Starter | \$87 | **40 / 100** | 3 | Billing overdue (`0/30`), 3 Urgent open tickets (`0/30` support) |
| `ACC-0470` | **Hughes Inc** | Growth | \$396 | **45 / 100** | 1 | Billing overdue (`0/30`), 1 Urgent open ticket (`5/30` support) |
| `ACC-0194` | **Reid-Poole** | Starter | \$87 | **45 / 100** | 2 | Billing overdue (`0/30`), 2 Urgent open tickets (`5/30` support) |

---

## 6. Recommended Actions for Customer Success & RevOps

1. **Same-Day Critical Rescue (`$1,460/mo`):** Assign senior Support + Billing outreach to **Tran Inc (`ACC-0265`)** and **Hughes Inc (`ACC-0470`)** today to resolve open urgent tickets and clear failed payment retries.
2. **90-Day Adoption Check-In (Month 2–3):** Introduce an automated Customer Success health check at Day 60–75 to catch **Silent Churn** usage velocity drops before the Month 3 retention cliff.
3. **Launch Expansion Playbook:** With **343 Healthy accounts (avg score 98.9)** generating **\$118,939/mo** and **\$0 Expansion MRR**, target high-utilization Growth/Starter accounts for seat add-ons and tier upgrades to push NDR above 100%.
