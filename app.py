import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from src.engine.analytics import AnalyticsEngine

# ==============================================================================
# 1. PAGE CONFIGURATION & THEME STYLING
# ==============================================================================
st.set_page_config(
    page_title="SaaS Retention & Churn Intelligence",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for crisp card metrics and executive aesthetics
st.markdown("""
<style>
    div[data-testid="stMetricValue"] {
        font-size: 1.8rem;
        font-weight: 700;
    }
    div[data-testid="stMetricLabel"] {
        font-size: 0.9rem;
        font-weight: 600;
        color: #888888;
    }
    .metric-container {
        border-radius: 8px;
        padding: 12px;
        background-color: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.08);
    }
</style>
""", unsafe_allow_html=True)


# ==============================================================================
# 2. CACHED ANALYTICS ENGINE & DATA PRE-LOADING
# ==============================================================================
@st.cache_resource
def get_engine() -> AnalyticsEngine:
    return AnalyticsEngine()

engine = get_engine()

# Fetch analytical datasets from DuckDB
df_waterfall = engine.get_mrr_waterfall()
df_health = engine.get_health_scores()
df_cohort = engine.get_cohort_retention()

# Ensure proper date sorting and formatting
df_waterfall["billing_month"] = pd.to_datetime(df_waterfall["billing_month"])
df_cohort["cohort_month"] = pd.to_datetime(df_cohort["cohort_month"]).dt.strftime("%Y-%m")


# ==============================================================================
# 3. EXECUTIVE 6-METRIC KPI RIBBON
# ==============================================================================
latest_month = df_waterfall.iloc[-1]
total_mrr = float(latest_month["ending_mrr"])
annual_run_rate = total_mrr * 12
net_change = float(latest_month["net_mrr_change"])

active_accounts = len(df_health)
arpu = total_mrr / active_accounts if active_accounts > 0 else 0.0
total_seats = int(df_health["contracted_seats"].sum())

critical_accounts = len(df_health[df_health["churn_risk_tier"] == "Critical"])
at_risk_revenue = float(df_health[df_health["churn_risk_tier"].isin(["Critical", "At-Risk"])]["mrr_usd"].sum())
avg_health = float(df_health["composite_health_score"].mean())

# Header
st.title("🚀 SaaS Cohort Retention & Churn Early-Warning System")
st.caption("Powered by DuckDB In-Process OLAP • Vectorized SQL Window Functions • Multi-Factor Behavioral Scoring")

# KPI Ribbon
kpi1, kpi2, kpi3, kpi4, kpi5, kpi6 = st.columns(6)
kpi1.metric("Annual Run Rate (ARR)", f"${annual_run_rate / 1_000_000:.2f}M")
kpi2.metric("Current Ending MRR", f"${total_mrr:,.2f}", delta=f"${net_change:,.2f} MoM")
kpi3.metric("Average ARPU", f"${arpu:,.2f} / mo")
kpi4.metric("Active Accounts", f"{active_accounts:,}", delta=f"{total_seats:,} Seats")
kpi5.metric("Revenue at Risk", f"${at_risk_revenue:,.2f}", delta=f"{critical_accounts} Critical", delta_color="inverse")
kpi6.metric("Avg Health Score", f"{avg_health:.1f} / 100")

st.divider()


# ==============================================================================
# 4. SIDEBAR CONTROLS (GLOBAL FILTERS)
# ==============================================================================
with st.sidebar:
    st.header("🎛️ Control Panel")
    st.caption("Filter and simulate early-warning triggers across portfolio accounts.")

    selected_tiers = st.multiselect(
        "Filter by Risk Tier:",
        options=["Critical", "At-Risk", "Healthy"],
        default=["Critical", "At-Risk", "Healthy"]
    )

    selected_plans = st.multiselect(
        "Filter by Plan Tier:",
        options=["Enterprise", "Growth", "Starter"],
        default=["Enterprise", "Growth", "Starter"]
    )

    min_mrr = st.slider(
        "Minimum Account MRR ($):",
        min_value=0,
        max_value=int(df_health["mrr_usd"].max()),
        value=0,
        step=50
    )

    st.markdown("---")
    st.markdown("**Engine Specifications:**")
    st.markdown("• **DuckDB:** In-Memory Vectorized C++")
    st.markdown("• **Storage:** Apache Parquet (Snappy)")
    st.markdown("• **Scoring:** 14d vs 45d Velocity Decay")


# ==============================================================================
# 5. CORE ANALYTICAL TABS
# ==============================================================================
tab1, tab2, tab3 = st.tabs([
    "📊 Cohort Retention Matrix", 
    "📈 MRR Movement Waterfall", 
    "🚨 Churn Early-Warning CRM"
])


# ------------------------------------------------------------------------------
# TAB 1: COHORT RETENTION HEATMAP
# ------------------------------------------------------------------------------
with tab1:
    st.subheader("Cohort Lifecycle Retention Matrix")
    st.markdown(
        "Analyze customer retention across signup cohorts over normalized month offsets ($M_0$ to $M_{11}$). "
        "Select between **Logo Retention Rate** (customer count) and **Net Dollar Retention** (revenue expansion vs contraction)."
    )

    metric_choice = st.radio(
        "Select Retention Metric:",
        options=["Logo Retention Rate (%)", "Net Dollar Retention (NDR) (%)"],
        horizontal=True
    )

    target_col = "logo_retention_rate" if "Logo" in metric_choice else "net_active_dollar_retention_rate"
    color_scale = "Blues" if "Logo" in metric_choice else "Tealgrn"

    # Pivot DataFrame into the triangular matrix
    pivot_df = df_cohort.pivot(index="cohort_month", columns="month_offset", values=target_col)
    pivot_df.sort_index(ascending=True, inplace=True)

    # Plotly Triangular Heatmap
    fig_heatmap = px.imshow(
        pivot_df,
        labels=dict(x="Month Offset (Elapsed Age)", y="Signup Cohort Month", color=metric_choice),
        x=[f"M{col}" for col in pivot_df.columns],
        y=pivot_df.index,
        color_continuous_scale=color_scale,
        aspect="auto",
        text_auto=".1f"
    )
    fig_heatmap.update_layout(
        height=480,
        margin=dict(l=20, r=20, t=30, b=20),
        xaxis_title="Lifecycle Age (M0 = Signup Month, M1 = +1 Month)",
        yaxis_title="Cohort Month",
        coloraxis_colorbar=dict(title=metric_choice)
    )
    st.plotly_chart(fig_heatmap, use_container_width=True)

    # Retention Curves Line Chart
    st.markdown("#### Retention Decay Curves Over Time")
    fig_lines = px.line(
        df_cohort,
        x="month_offset",
        y=target_col,
        color="cohort_month",
        markers=True,
        labels={"month_offset": "Month Offset", target_col: metric_choice, "cohort_month": "Cohort Month"}
    )
    fig_lines.update_layout(
        height=380,
        margin=dict(l=20, r=20, t=20, b=20),
        xaxis=dict(tickmode="linear", tick0=0, dtick=1),
        yaxis=dict(title=metric_choice)
    )
    st.plotly_chart(fig_lines, use_container_width=True)


# ------------------------------------------------------------------------------
# TAB 2: MRR MOVEMENT WATERFALL
# ------------------------------------------------------------------------------
with tab2:
    st.subheader("Monthly Revenue Movement Waterfall")
    st.markdown(
        "Understand **how** recurring revenue moves between months. "
        "Revenue expands through **New** signups and **Expansion**, and decays through **Contraction** and **Churn**."
    )

    # Plotly Grouped Bar Chart for Movement Breakdown
    fig_waterfall = go.Figure()
    months_str = df_waterfall["billing_month"].dt.strftime("%Y-%m")

    fig_waterfall.add_trace(go.Bar(
        x=months_str,
        y=df_waterfall["new_mrr"],
        name="New MRR",
        marker_color="#2ecc71"
    ))
    fig_waterfall.add_trace(go.Bar(
        x=months_str,
        y=df_waterfall["churn_mrr"],
        name="Churn MRR",
        marker_color="#e74c3c"
    ))
    fig_waterfall.add_trace(go.Scatter(
        x=months_str,
        y=df_waterfall["ending_mrr"],
        name="Ending MRR (Total)",
        mode="lines+markers",
        line=dict(color="#3498db", width=3),
        yaxis="y2"
    ))

    fig_waterfall.update_layout(
        height=480,
        barmode="relative",
        margin=dict(l=20, r=20, t=30, b=20),
        xaxis_title="Billing Month",
        yaxis=dict(title="Monthly MRR Movement ($)"),
        yaxis2=dict(title="Total Ending MRR ($)", overlaying="y", side="right"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_waterfall, use_container_width=True)

    with st.expander("🔍 View Complete Monthly Financial Reconciliation Table"):
        display_waterfall = df_waterfall.copy()
        display_waterfall["billing_month"] = display_waterfall["billing_month"].dt.strftime("%Y-%m-%d")
        st.dataframe(
            display_waterfall.style.format({
                "new_mrr": "${:,.2f}",
                "expansion_mrr": "${:,.2f}",
                "contraction_mrr": "${:,.2f}",
                "churn_mrr": "${:,.2f}",
                "net_mrr_change": "${:,.2f}",
                "ending_mrr": "${:,.2f}"
            }),
            use_container_width=True
        )


# ------------------------------------------------------------------------------
# TAB 3: CHURN EARLY-WARNING CRM
# ------------------------------------------------------------------------------
with tab3:
    st.subheader("Customer Success Health & Churn Early-Warning CRM")
    st.markdown(
        "Accounts ranked by the **100-Point Composite Health Index**: "
        "🟢 **Healthy (80–100)** • 🟡 **At-Risk (50–79)** • 🔴 **Critical (<50)**"
    )

    # Apply Sidebar Filters
    filtered_df = df_health[
        (df_health["churn_risk_tier"].isin(selected_tiers)) &
        (df_health["plan_tier"].isin(selected_plans)) &
        (df_health["mrr_usd"] >= min_mrr)
    ].copy()

    # Visual Distribution Charts
    c1, c2 = st.columns([1, 2])
    with c1:
        tier_counts = filtered_df["churn_risk_tier"].value_counts().reset_index()
        tier_counts.columns = ["Risk Tier", "Account Count"]
        fig_donut = px.pie(
            tier_counts,
            values="Account Count",
            names="Risk Tier",
            hole=0.55,
            color="Risk Tier",
            color_discrete_map={"Healthy": "#2ecc71", "At-Risk": "#f39c12", "Critical": "#e74c3c"}
        )
        fig_donut.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig_donut, use_container_width=True)

    with c2:
        tier_revenue = filtered_df.groupby("churn_risk_tier")["mrr_usd"].sum().reset_index()
        tier_revenue.columns = ["Risk Tier", "Total MRR"]
        fig_bar = px.bar(
            tier_revenue,
            x="Risk Tier",
            y="Total MRR",
            color="Risk Tier",
            color_discrete_map={"Healthy": "#2ecc71", "At-Risk": "#f39c12", "Critical": "#e74c3c"},
            text_auto="$.2s"
        )
        fig_bar.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig_bar, use_container_width=True)

    # CRM Action Table
    st.markdown(f"#### Filtered Customer Accounts ({len(filtered_df):,} accounts matching filters)")

    # Format dataframe for display
    display_cols = [
        "account_id",
        "account_name",
        "plan_tier",
        "mrr_usd",
        "contracted_seats",
        "composite_health_score",
        "churn_risk_tier",
        "usage_score",
        "support_score",
        "billing_score",
        "recent_daily_events",
        "baseline_daily_events",
        "urgent_open_tickets"
    ]

    st.dataframe(
        filtered_df[display_cols],
        column_config={
            "account_id": "ID",
            "account_name": "Customer Name",
            "plan_tier": "Tier",
            "mrr_usd": st.column_config.NumberColumn("MRR", format="$%.2f"),
            "contracted_seats": "Seats",
            "composite_health_score": st.column_config.ProgressColumn(
                "Health Index",
                min_value=0,
                max_value=100,
                format="%d / 100"
            ),
            "churn_risk_tier": "Risk Tier",
            "usage_score": "Usage (40)",
            "support_score": "Support (30)",
            "billing_score": "Billing (30)",
            "recent_daily_events": st.column_config.NumberColumn("Recent Events/d", format="%.1f"),
            "baseline_daily_events": st.column_config.NumberColumn("Baseline Events/d", format="%.1f"),
            "urgent_open_tickets": "Urgent Tickets"
        },
        use_container_width=True,
        hide_index=True
    )

    # Export to CSV for Customer Success team
    csv_data = filtered_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Download Filtered Accounts for Customer Success (CSV)",
        data=csv_data,
        file_name="at_risk_accounts.csv",
        mime="text/csv"
    )

df_cohort = engine.get_cohort_retention()

# Ensure proper date sorting and formatting
df_waterfall["billing_month"] = pd.to_datetime(df_waterfall["billing_month"])
df_cohort["cohort_month"] = pd.to_datetime(df_cohort["cohort_month"]).dt.strftime("%Y-%m")


# ==============================================================================
# 3. EXECUTIVE 6-METRIC KPI RIBBON
# ==============================================================================
latest_month = df_waterfall.iloc[-1]
total_mrr = float(latest_month["ending_mrr"])
annual_run_rate = total_mrr * 12
net_change = float(latest_month["net_mrr_change"])

active_accounts = len(df_health)
arpu = total_mrr / active_accounts if active_accounts > 0 else 0.0
total_seats = int(df_health["contracted_seats"].sum())

critical_accounts = len(df_health[df_health["churn_risk_tier"] == "Critical"])
at_risk_revenue = float(df_health[df_health["churn_risk_tier"].isin(["Critical", "At-Risk"])]["mrr_usd"].sum())
avg_health = float(df_health["composite_health_score"].mean())

# Header
st.title("🚀 SaaS Cohort Retention & Churn Early-Warning System")
st.caption("Powered by DuckDB In-Process OLAP • Vectorized SQL Window Functions • Multi-Factor Behavioral Scoring")

# KPI Ribbon
kpi1, kpi2, kpi3, kpi4, kpi5, kpi6 = st.columns(6)
kpi1.metric("Annual Run Rate (ARR)", f"${annual_run_rate / 1_000_000:.2f}M")
kpi2.metric("Current Ending MRR", f"${total_mrr:,.2f}", delta=f"${net_change:,.2f} MoM")
kpi3.metric("Average ARPU", f"${arpu:,.2f} / mo")
kpi4.metric("Active Accounts", f"{active_accounts:,}", delta=f"{total_seats:,} Seats")
kpi5.metric("Revenue at Risk", f"${at_risk_revenue:,.2f}", delta=f"{critical_accounts} Critical", delta_color="inverse")
kpi6.metric("Avg Health Score", f"{avg_health:.1f} / 100")

st.divider()


# ==============================================================================
# 4. SIDEBAR CONTROLS (GLOBAL FILTERS)
# ==============================================================================
with st.sidebar:
    st.header("🎛️ Control Panel")
    st.caption("Filter and simulate early-warning triggers across portfolio accounts.")

    selected_tiers = st.multiselect(
        "Filter by Risk Tier:",
        options=["Critical", "At-Risk", "Healthy"],
        default=["Critical", "At-Risk", "Healthy"]
    )

    selected_plans = st.multiselect(
        "Filter by Plan Tier:",
        options=["Enterprise", "Growth", "Starter"],
        default=["Enterprise", "Growth", "Starter"]
    )

    min_mrr = st.slider(
        "Minimum Account MRR ($):",
        min_value=0,
        max_value=int(df_health["mrr_usd"].max()),
        value=0,
        step=50
    )

    st.markdown("---")
    st.markdown("**Engine Specifications:**")
    st.markdown("• **DuckDB:** In-Memory Vectorized C++")
    st.markdown("• **Storage:** Apache Parquet (Snappy)")
    st.markdown("• **Scoring:** 14d vs 45d Velocity Decay")


# ==============================================================================
# 5. CORE ANALYTICAL TABS
# ==============================================================================
tab1, tab2, tab3 = st.tabs([
    "📊 Cohort Retention Matrix", 
    "📈 MRR Movement Waterfall", 
    "🚨 Churn Early-Warning CRM"
])


# ------------------------------------------------------------------------------
# TAB 1: COHORT RETENTION HEATMAP
# ------------------------------------------------------------------------------
with tab1:
    st.subheader("Cohort Lifecycle Retention Matrix")
    st.markdown(
        "Analyze customer retention across signup cohorts over normalized month offsets ($M_0$ to $M_{11}$). "
        "Select between **Logo Retention Rate** (customer count) and **Net Dollar Retention** (revenue expansion vs contraction)."
    )

    metric_choice = st.radio(
        "Select Retention Metric:",
        options=["Logo Retention Rate (%)", "Net Dollar Retention (NDR) (%)"],
        horizontal=True
    )

    target_col = "logo_retention_rate" if "Logo" in metric_choice else "net_active_dollar_retention_rate"
    color_scale = "Blues" if "Logo" in metric_choice else "Tealgrn"

    # Pivot DataFrame into the triangular matrix
    pivot_df = df_cohort.pivot(index="cohort_month", columns="month_offset", values=target_col)
    pivot_df.sort_index(ascending=True, inplace=True)

    # Plotly Triangular Heatmap
    fig_heatmap = px.imshow(
        pivot_df,
        labels=dict(x="Month Offset (Elapsed Age)", y="Signup Cohort Month", color=metric_choice),
        x=[f"M{col}" for col in pivot_df.columns],
        y=pivot_df.index,
        color_continuous_scale=color_scale,
        aspect="auto",
        text_auto=".1f"
    )
    fig_heatmap.update_layout(
        height=480,
        margin=dict(l=20, r=20, t=30, b=20),
        xaxis_title="Lifecycle Age (M0 = Signup Month, M1 = +1 Month)",
        yaxis_title="Cohort Month",
        coloraxis_colorbar=dict(title=metric_choice)
    )
    st.plotly_chart(fig_heatmap, use_container_width=True)

    # Retention Curves Line Chart
    st.markdown("#### Retention Decay Curves Over Time")
    fig_lines = px.line(
        df_cohort,
        x="month_offset",
        y=target_col,
        color="cohort_month",
        markers=True,
        labels={"month_offset": "Month Offset", target_col: metric_choice, "cohort_month": "Cohort Month"}
    )
    fig_lines.update_layout(
        height=380,
        margin=dict(l=20, r=20, t=20, b=20),
        xaxis=dict(tickmode="linear", tick0=0, dtick=1),
        yaxis=dict(title=metric_choice)
    )
    st.plotly_chart(fig_lines, use_container_width=True)


# ------------------------------------------------------------------------------
# TAB 2: MRR MOVEMENT WATERFALL
# ------------------------------------------------------------------------------
with tab2:
    st.subheader("Monthly Revenue Movement Waterfall")
    st.markdown(
        "Understand **how** recurring revenue moves between months. "
        "Revenue expands through **New** signups and **Expansion**, and decays through **Contraction** and **Churn**."
    )

    # Plotly Grouped Bar Chart for Movement Breakdown
    fig_waterfall = go.Figure()
    months_str = df_waterfall["billing_month"].dt.strftime("%Y-%m")

    fig_waterfall.add_trace(go.Bar(
        x=months_str,
        y=df_waterfall["new_mrr"],
        name="New MRR",
        marker_color="#2ecc71"
    ))
    fig_waterfall.add_trace(go.Bar(
        x=months_str,
        y=df_waterfall["churn_mrr"],
        name="Churn MRR",
        marker_color="#e74c3c"
    ))
    fig_waterfall.add_trace(go.Scatter(
        x=months_str,
        y=df_waterfall["ending_mrr"],
        name="Ending MRR (Total)",
        mode="lines+markers",
        line=dict(color="#3498db", width=3),
        yaxis="y2"
    ))

    fig_waterfall.update_layout(
        height=480,
        barmode="relative",
        margin=dict(l=20, r=20, t=30, b=20),
        xaxis_title="Billing Month",
        yaxis=dict(title="Monthly MRR Movement ($)"),
        yaxis2=dict(title="Total Ending MRR ($)", overlaying="y", side="right"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_waterfall, use_container_width=True)

    with st.expander("🔍 View Complete Monthly Financial Reconciliation Table"):
        display_waterfall = df_waterfall.copy()
        display_waterfall["billing_month"] = display_waterfall["billing_month"].dt.strftime("%Y-%m-%d")
        st.dataframe(
            display_waterfall.style.format({
                "new_mrr": "${:,.2f}",
                "expansion_mrr": "${:,.2f}",
                "contraction_mrr": "${:,.2f}",
                "churn_mrr": "${:,.2f}",
                "net_mrr_change": "${:,.2f}",
                "ending_mrr": "${:,.2f}"
            }),
            use_container_width=True
        )


# ------------------------------------------------------------------------------
# TAB 3: CHURN EARLY-WARNING CRM
# ------------------------------------------------------------------------------
with tab3:
    st.subheader("Customer Success Health & Churn Early-Warning CRM")
    st.markdown(
        "Accounts ranked by the **100-Point Composite Health Index**: "
        "🟢 **Healthy (80–100)** • 🟡 **At-Risk (50–79)** • 🔴 **Critical (<50)**"
    )

    # Apply Sidebar Filters
    filtered_df = df_health[
        (df_health["churn_risk_tier"].isin(selected_tiers)) &
        (df_health["plan_tier"].isin(selected_plans)) &
        (df_health["mrr_usd"] >= min_mrr)
    ].copy()

    # Visual Distribution Charts
    c1, c2 = st.columns([1, 2])
    with c1:
        tier_counts = filtered_df["churn_risk_tier"].value_counts().reset_index()
        tier_counts.columns = ["Risk Tier", "Account Count"]
        fig_donut = px.pie(
            tier_counts,
            values="Account Count",
            names="Risk Tier",
            hole=0.55,
            color="Risk Tier",
            color_discrete_map={"Healthy": "#2ecc71", "At-Risk": "#f39c12", "Critical": "#e74c3c"}
        )
        fig_donut.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig_donut, use_container_width=True)

    with c2:
        tier_revenue = filtered_df.groupby("churn_risk_tier")["mrr_usd"].sum().reset_index()
        tier_revenue.columns = ["Risk Tier", "Total MRR"]
        fig_bar = px.bar(
            tier_revenue,
            x="Risk Tier",
            y="Total MRR",
            color="Risk Tier",
            color_discrete_map={"Healthy": "#2ecc71", "At-Risk": "#f39c12", "Critical": "#e74c3c"},
            text_auto="$.2s"
        )
        fig_bar.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig_bar, use_container_width=True)

    # CRM Action Table
    st.markdown(f"#### Filtered Customer Accounts ({len(filtered_df):,} accounts matching filters)")

    # Format dataframe for display
    display_cols = [
        "account_id",
        "account_name",
        "plan_tier",
        "mrr_usd",
        "contracted_seats",
        "composite_health_score",
        "churn_risk_tier",
        "usage_score",
        "support_score",
        "billing_score",
        "recent_daily_events",
        "baseline_daily_events",
        "urgent_open_tickets"
    ]

    st.dataframe(
        filtered_df[display_cols],
        column_config={
            "account_id": "ID",
            "account_name": "Customer Name",
            "plan_tier": "Tier",
            "mrr_usd": st.column_config.NumberColumn("MRR", format="$%.2f"),
            "contracted_seats": "Seats",
            "composite_health_score": st.column_config.ProgressColumn(
                "Health Index",
                min_value=0,
                max_value=100,
                format="%d / 100"
            ),
            "churn_risk_tier": "Risk Tier",
            "usage_score": "Usage (40)",
            "support_score": "Support (30)",
            "billing_score": "Billing (30)",
            "recent_daily_events": st.column_config.NumberColumn("Recent Events/d", format="%.1f"),
            "baseline_daily_events": st.column_config.NumberColumn("Baseline Events/d", format="%.1f"),
            "urgent_open_tickets": "Urgent Tickets"
        },
        use_container_width=True,
        hide_index=True
    )

    # Export to CSV for Customer Success team
    csv_data = filtered_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Download Filtered Accounts for Customer Success (CSV)",
        data=csv_data,
        file_name="at_risk_accounts.csv",
        mime="text/csv"
    )