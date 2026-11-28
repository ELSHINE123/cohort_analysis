import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from src.adapters.file_loader import load_and_validate
from src.engine.analytics import AnalyticsEngine

# ==============================================================================
# 1. PAGE CONFIGURATION & THEME STYLING
# ==============================================================================
st.set_page_config(
    page_title="PulseFlow Analytics • Revenue & Retention Control Center",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for crisp card metrics and executive aesthetics
st.markdown("""
<style>
    /* Compact, elegant title that does not overflow */
    h1 {
        font-size: 1.75rem !important;
        font-weight: 800 !important;
        padding-top: 0rem !important;
        margin-bottom: 0.2rem !important;
        letter-spacing: -0.5px !important;
        color: #F8FAFC !important;
    }
    
    /* Beautiful bordered KPI Cards with EXACT equal height & flexbox alignment */
    div[data-testid="stMetric"] {
        background-color: #1E293B !important;
        border: 1px solid #334155 !important;
        padding: 14px 16px !important;
        border-radius: 10px !important;
        height: 115px !important;
        min-height: 115px !important;
        display: flex !important;
        flex-direction: column !important;
        justify-content: space-between !important;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.25) !important;
        transition: transform 0.15s ease, border-color 0.15s ease;
    }
    div[data-testid="stMetric"]:hover {
        border-color: #6366F1 !important;
        transform: translateY(-2px);
    }

    /* KPI Value formatting */
    div[data-testid="stMetricValue"] {
        font-size: 1.35rem !important;
        font-weight: 700 !important;
        line-height: 1.25 !important;
        color: #F8FAFC !important;
        white-space: nowrap !important;
    }
    
    /* KPI Label formatting */
    div[data-testid="stMetricLabel"] {
        font-size: 0.72rem !important;
        font-weight: 700 !important;
        color: #94A3B8 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.8px !important;
        margin-bottom: 2px !important;
    }

    /* KPI Delta formatting */
    div[data-testid="stMetricDelta"] {
        font-size: 0.75rem !important;
        font-weight: 600 !important;
    }

    /* Tab styling */
    button[data-baseweb="tab"] {
        font-weight: 600 !important;
        font-size: 0.95rem !important;
    }

    /* High-contrast, bold Download Button */
    div.stDownloadButton > button {
        background-color: #6366F1 !important;
        color: #FFFFFF !important;
        font-weight: 700 !important;
        font-size: 0.95rem !important;
        padding: 10px 24px !important;
        border-radius: 8px !important;
        border: 1px solid #818CF8 !important;
        box-shadow: 0 4px 12px rgba(99, 102, 241, 0.35) !important;
        transition: all 0.2s ease !important;
    }
    div.stDownloadButton > button:hover {
        background-color: #4F46E5 !important;
        border-color: #A5B4FC !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 16px rgba(99, 102, 241, 0.5) !important;
    }
</style>
""", unsafe_allow_html=True)


# ==============================================================================
# 2. SESSION-ISOLATED ANALYTICS ENGINE & PLUGGABLE DATA INGESTION
# ==============================================================================
# Store DuckDB engine per user session (not @st.cache_resource) so one user's
# uploaded CSV never leaks into another user's dashboard view.
if "analytics_engine" not in st.session_state:
    st.session_state["analytics_engine"] = AnalyticsEngine()
if "uploaded_signatures" not in st.session_state:
    st.session_state["uploaded_signatures"] = {}
if "ingestion_reports" not in st.session_state:
    st.session_state["ingestion_reports"] = {}

engine: AnalyticsEngine = st.session_state["analytics_engine"]

with st.sidebar:
    st.markdown("## ⚡ **PulseFlow**")
    st.caption("Enterprise Telemetry & Revenue Intelligence")

    with st.expander("🏢 Company Profile", expanded=False):
        st.markdown("**PulseFlow Analytics, Inc.**")
        st.markdown("• **Industry:** B2B Product Observability")
        st.markdown("• **Stage:** Series B • $1.57M ARR")
        st.markdown("• **Model:** Tiered Seats (Starter, Growth, Enterprise)")
        st.markdown("• **Portfolio:** 381 Active Accounts • 3,450+ Seats")
        st.markdown("• **HQ:** San Francisco, CA")

    with st.expander("📤 Upload Custom Data (CSV / Parquet)", expanded=False):
        st.caption("Upload custom tables validated at the edge by Pydantic.")
        for ds_key, ds_label in (
            ("subscriptions", "Subscriptions Table"),
            ("product_events", "Product Events Table"),
            ("support_tickets", "Support Tickets Table"),
        ):
            uploaded_file = st.file_uploader(
                ds_label,
                type=["csv", "parquet"],
                key=f"uploader_{ds_key}",
            )
            if uploaded_file is not None:
                # Cache (name, size) signature so Streamlit reruns (sliders/tabs) don't re-validate every row
                sig = (uploaded_file.name, uploaded_file.size)
                if st.session_state["uploaded_signatures"].get(ds_key) != sig:
                    try:
                        res = load_and_validate(uploaded_file, ds_key, filename=uploaded_file.name)
                        if res.valid_count > 0:
                            # Swap only the DuckDB logical view in memory; original Parquet files stay untouched
                            engine.register_dataframe(ds_key, res.valid_df)
                        st.session_state["uploaded_signatures"][ds_key] = sig
                        st.session_state["ingestion_reports"][ds_key] = res
                    except ValueError as err:
                        st.error(f"{ds_label}: {err}")

            report = st.session_state["ingestion_reports"].get(ds_key)
            if report is not None:
                st.caption(
                    f"✅ {report.valid_count:,} valid • ⚠️ {report.error_count:,} quarantined"
                )
                if report.error_count > 0:
                    st.download_button(
                        label=f"⬇️ {ds_key} Errors (CSV)",
                        data=report.errors_df.to_csv(index=False).encode("utf-8"),
                        file_name=f"{ds_key}_quarantined_rows.csv",
                        mime="text/csv",
                        key=f"dl_err_{ds_key}",
                    )

        if st.session_state["uploaded_signatures"]:
            if st.button("🔄 Reset to Sample Data", key="btn_reset_sample_data"):
                engine.reset_to_default_sources()
                st.session_state["uploaded_signatures"] = {}
                st.session_state["ingestion_reports"] = {}
                st.rerun()

    st.markdown("---")

# Fetch analytical datasets from DuckDB
df_waterfall = engine.get_mrr_waterfall()
df_health = engine.get_health_scores()
df_cohort = engine.get_cohort_retention()

if df_waterfall.empty or df_health.empty:
    st.warning("⚠️ Active dataset produced no analytical rows. Check uploaded files or reset to sample data.")
    st.stop()

# Ensure proper date sorting and formatting
df_waterfall["billing_month"] = pd.to_datetime(df_waterfall["billing_month"])
df_cohort["cohort_month"] = pd.to_datetime(df_cohort["cohort_month"]).dt.strftime("%Y-%m")


# ==============================================================================
# 3. EXECUTIVE 6-METRIC KPI RIBBON (EQUAL HEIGHT CARDS)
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
st.title("⚡ PulseFlow Analytics • Revenue & Retention Control Center")
st.caption("Portfolio Revenue Health, Lifecycle Cohort Retention & Churn Early-Warning Intelligence")

# KPI Ribbon (All 6 cards guaranteed identical height & style)
kpi1, kpi2, kpi3, kpi4, kpi5, kpi6 = st.columns(6)
kpi1.metric("Annual ARR", f"${annual_run_rate / 1_000_000:.2f}M")
kpi2.metric("Ending MRR", f"${total_mrr:,.0f}", delta=f"${net_change:,.0f} MoM")
kpi3.metric("Average ARPU", f"${arpu:.0f} / mo")
kpi4.metric("Active Accounts", f"{active_accounts:,}", delta=f"{total_seats:,} Seats")
kpi5.metric("Revenue at Risk", f"${at_risk_revenue:,.0f}", delta=f"{critical_accounts} Critical", delta_color="inverse")
kpi6.metric("Portfolio Health", f"{avg_health:.1f} / 100")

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
        default=["Critical", "At-Risk", "Healthy"],
        key="filter_risk_tiers"
    )

    selected_plans = st.multiselect(
        "Filter by Plan Tier:",
        options=["Enterprise", "Growth", "Starter"],
        default=["Enterprise", "Growth", "Starter"],
        key="filter_plan_tiers"
    )

    min_mrr = st.slider(
        "Minimum Account MRR ($):",
        min_value=0,
        max_value=int(df_health["mrr_usd"].max()),
        value=0,
        step=50,
        key="filter_min_mrr"
    )

    st.markdown("---")
    with st.expander("ℹ️ System Architecture", expanded=False):
        st.caption("Underlying Data Engineering Stack")
        st.markdown("• **Engine:** DuckDB Vectorized In-Memory OLAP")
        st.markdown("• **Storage:** Columnar Apache Parquet")
        st.markdown("• **Scoring:** 14d vs 45d Velocity Decay Ratios")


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
        horizontal=True,
        key="cohort_metric_choice"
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
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#CBD5E1"),
        xaxis=dict(title="Lifecycle Age (M0 = Signup Month, M1 = +1 Month)", gridcolor="rgba(255,255,255,0.06)"),
        yaxis=dict(title="Cohort Month", gridcolor="rgba(255,255,255,0.06)"),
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
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#CBD5E1"),
        xaxis=dict(tickmode="linear", tick0=0, dtick=1, gridcolor="rgba(255,255,255,0.06)"),
        yaxis=dict(title=metric_choice, gridcolor="rgba(255,255,255,0.06)")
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

    # Plotly Grouped Bar Chart with Fintech Color Tokens
    fig_waterfall = go.Figure()
    months_str = df_waterfall["billing_month"].dt.strftime("%Y-%m")

    # Emerald Green for New MRR
    fig_waterfall.add_trace(go.Bar(
        x=months_str,
        y=df_waterfall["new_mrr"],
        name="New MRR",
        marker_color="#10B981"
    ))
    # Crimson Rose for Churn MRR
    fig_waterfall.add_trace(go.Bar(
        x=months_str,
        y=df_waterfall["churn_mrr"],
        name="Churn MRR",
        marker_color="#F43F5E"
    ))
    # Electric Indigo for Total Ending MRR line
    fig_waterfall.add_trace(go.Scatter(
        x=months_str,
        y=df_waterfall["ending_mrr"],
        name="Ending MRR (Total)",
        mode="lines+markers",
        line=dict(color="#6366F1", width=3),
        marker=dict(size=7, color="#818CF8"),
        yaxis="y2"
    ))

    fig_waterfall.update_layout(
        height=480,
        barmode="relative",
        margin=dict(l=65, r=65, t=40, b=50),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#CBD5E1"),
        xaxis=dict(
            title=dict(text="<b>Billing Month</b>", font=dict(color="#F8FAFC", size=13)),
            tickfont=dict(size=12, color="#F8FAFC", family="Arial Black"),
            gridcolor="rgba(255,255,255,0.06)"
        ),
        yaxis=dict(
            title=dict(text="<b>Monthly MRR Movement ($)</b>", font=dict(color="#F8FAFC", size=13)),
            tickfont=dict(size=11, color="#CBD5E1"),
            tickprefix="$",
            gridcolor="rgba(255,255,255,0.06)"
        ),
        yaxis2=dict(
            title=dict(text="<b>Total Ending MRR ($)</b>", font=dict(color="#818CF8", size=13)),
            tickfont=dict(size=11, color="#818CF8"),
            tickprefix="$",
            overlaying="y",
            side="right",
            gridcolor="rgba(255,255,255,0.06)"
        ),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_waterfall, use_container_width=True)

    with st.expander("🔍 View Complete Monthly Financial Reconciliation Table", expanded=True):
        st.caption("📅 **Complete Fiscal Year View**: Showing all 12 billing periods (2025-01 through 2025-12) + FY 2025 Reconciliation Total.")
        
        display_waterfall = df_waterfall.copy()
        display_waterfall["billing_month"] = display_waterfall["billing_month"].dt.strftime("%Y-%m")
        
        # Append FY 2025 Total reconciliation row
        total_row = pd.DataFrame([{
            "billing_month": "FY 2025 TOTAL",
            "new_mrr": display_waterfall["new_mrr"].sum(),
            "expansion_mrr": display_waterfall["expansion_mrr"].sum(),
            "contraction_mrr": display_waterfall["contraction_mrr"].sum(),
            "churn_mrr": display_waterfall["churn_mrr"].sum(),
            "net_mrr_change": display_waterfall["net_mrr_change"].sum(),
            "ending_mrr": display_waterfall["ending_mrr"].iloc[-1]
        }])
        reconciliation_df = pd.concat([display_waterfall, total_row], ignore_index=True)

        st.dataframe(
            reconciliation_df,
            column_config={
                "billing_month": st.column_config.TextColumn("Billing Period", width="medium"),
                "new_mrr": st.column_config.NumberColumn("New MRR", format="$%.2f"),
                "expansion_mrr": st.column_config.NumberColumn("Expansion MRR", format="$%.2f"),
                "contraction_mrr": st.column_config.NumberColumn("Contraction MRR", format="$%.2f"),
                "churn_mrr": st.column_config.NumberColumn("Churn MRR", format="$%.2f"),
                "net_mrr_change": st.column_config.NumberColumn("Net Change", format="$%.2f"),
                "ending_mrr": st.column_config.NumberColumn("Ending MRR", format="$%.2f")
            },
            height=505,
            use_container_width=True,
            hide_index=True
        )


# ------------------------------------------------------------------------------
# TAB 3: CHURN EARLY-WARNING CRM
# ------------------------------------------------------------------------------
with tab3:
    st.subheader("PulseFlow Customer Success Health & Churn Early-Warning CRM")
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
        
        # Programmatically explode the Critical slice (pull = 0.22) and At-Risk (pull = 0.06)
        pull_map = {"Critical": 0.22, "At-Risk": 0.06, "Healthy": 0.0}
        pull_values = [pull_map.get(tier, 0.0) for tier in tier_counts["Risk Tier"]]
        # Palette B: High-Tech Neon (Magenta for Critical, Cyan for At-Risk, Emerald for Healthy)
        color_palette = {"Healthy": "#10B981", "At-Risk": "#06B6D4", "Critical": "#EC4899"}
        slice_colors = [color_palette.get(tier, "#94A3B8") for tier in tier_counts["Risk Tier"]]

        critical_count = int(tier_counts[tier_counts["Risk Tier"] == "Critical"]["Account Count"].sum()) if "Critical" in tier_counts["Risk Tier"].values else 0

        # Build Exploded Donut Chart
        fig_donut = go.Figure(
            data=[
                go.Pie(
                    labels=tier_counts["Risk Tier"],
                    values=tier_counts["Account Count"],
                    hole=0.62,
                    pull=pull_values,
                    marker=dict(colors=slice_colors, line=dict(color="#0B0F19", width=2)),
                    textinfo="label+percent",
                    textposition="outside",
                    hoverinfo="label+value+percent"
                )
            ]
        )

        # Center hole KPI badge
        fig_donut.add_annotation(
            text=f"<b>{critical_count}</b><br><span style='font-size:10px;color:#EC4899;font-weight:700;'>CRITICAL</span>",
            x=0.5,
            y=0.5,
            font_size=16,
            font_color="#F8FAFC",
            showarrow=False
        )

        fig_donut.update_layout(
            title=dict(text="<b>Account Distribution by Risk Tier</b>", font=dict(size=14, color="#F8FAFC")),
            height=320, 
            margin=dict(l=30, r=30, t=50, b=30),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#CBD5E1"),
            showlegend=False
        )
        st.plotly_chart(fig_donut, use_container_width=True)

    with c2:
        # Focus specifically on revenue at danger (At-Risk & Critical)
        risk_df = filtered_df[filtered_df["churn_risk_tier"].isin(["Critical", "At-Risk"])]
        display_chart_df = risk_df if len(risk_df) > 0 else filtered_df

        plan_mrr = display_chart_df.groupby(["plan_tier", "churn_risk_tier"])["mrr_usd"].sum().reset_index()
        plan_mrr.columns = ["Plan Tier", "Risk Tier", "Total MRR"]

        # Calculate dynamic headroom so outside labels never clip
        max_bar_val = float(plan_mrr["Total MRR"].max()) if len(plan_mrr) > 0 else 5000.0

        # Side-by-side grouped bars with Palette B (Cyan & Magenta)
        fig_bar = px.bar(
            plan_mrr,
            x="Plan Tier",
            y="Total MRR",
            color="Risk Tier",
            barmode="group",
            color_discrete_map={"At-Risk": "#06B6D4", "Critical": "#EC4899", "Healthy": "#10B981"},
            category_orders={
                "Plan Tier": ["Enterprise", "Growth", "Starter"],
                "Risk Tier": ["Critical", "At-Risk"]
            },
            title="<b>Revenue at Risk Exposure by Plan Tier ($)</b>"
        )
        # Floating outside labels: 100% visible above every bar
        fig_bar.update_traces(
            texttemplate="<b>$%{y:,.0f}</b>",
            textposition="outside",
            textfont=dict(size=12, color="#F8FAFC", family="Arial Black")
        )
        fig_bar.update_layout(
            height=320, 
            margin=dict(l=65, r=20, t=50, b=50),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#CBD5E1"),
            xaxis=dict(
                title=dict(text="<b>Subscription Plan Tier</b>", font=dict(color="#F8FAFC", size=13)),
                tickfont=dict(size=13, color="#F8FAFC", family="Arial Black"),
                gridcolor="rgba(255,255,255,0.06)"
            ),
            yaxis=dict(
                title=dict(text="<b>At-Risk Revenue ($)</b>", font=dict(color="#F8FAFC", size=13)),
                tickfont=dict(size=12, color="#CBD5E1"),
                tickprefix="$",
                range=[0, max_bar_val * 1.25],
                gridcolor="rgba(255,255,255,0.06)"
            ),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    # --------------------------------------------------------------------------
    # CRM Action Table: High-Density Interactive Grid (Zero Horizontal Scrolling)
    # --------------------------------------------------------------------------
    st.markdown(f"#### Filtered Customer Accounts ({len(filtered_df):,} accounts matching filters)")
    st.caption("💡 **Interactive Table**: Click any column header to sort (e.g. by lowest Health or highest MRR), drag borders to resize, or hover to search.")

    # Prepare Consolidated High-Density Columns
    crm_df = filtered_df.copy()
    
    # 1. Customer Column: Name + ID
    crm_df["customer"] = crm_df["account_name"] + " (" + crm_df["account_id"] + ")"
    
    # 2. Plan & Seats Column
    crm_df["plan_and_seats"] = crm_df["plan_tier"] + " • " + crm_df["contracted_seats"].astype(str) + " seats"
    
    # 3. Usage Velocity (14-day recent vs 45-day baseline daily events per seat)
    crm_df["usage_velocity"] = crm_df.apply(
        lambda r: f"{r['recent_daily_events']:.1f} / {r['baseline_daily_events']:.1f} ev/d", axis=1
    )
    
    # 4. Root Cause Risk Driver
    def determine_root_cause(row):
        if row["urgent_open_tickets"] > 0:
            return f"🚨 {int(row['urgent_open_tickets'])} Urgent Ticket" + ("s" if row["urgent_open_tickets"] > 1 else "")
        elif row["billing_score"] < 30:
            return f"💳 Billing Overdue ({int(row['billing_score'])}/30)"
        elif row["baseline_daily_events"] > 0 and (row["recent_daily_events"] / row["baseline_daily_events"]) < 0.7:
            drop_pct = int((1.0 - (row["recent_daily_events"] / row["baseline_daily_events"])) * 100)
            return f"📉 Usage Dropped {drop_pct}%"
        else:
            return "✅ Healthy Engagement"

    crm_df["primary_risk_driver"] = crm_df.apply(determine_root_cause, axis=1)

    executive_cols = [
        "customer",
        "plan_and_seats",
        "mrr_usd",
        "composite_health_score",
        "churn_risk_tier",
        "usage_velocity",
        "primary_risk_driver"
    ]

    # Render Interactive Table with zero horizontal scrolling
    st.dataframe(
        crm_df[executive_cols],
        column_config={
            "customer": st.column_config.TextColumn("Customer", width="medium"),
            "plan_and_seats": st.column_config.TextColumn("Plan & Seats", width="small"),
            "mrr_usd": st.column_config.NumberColumn("MRR", format="$%.0f", width="small"),
            "composite_health_score": st.column_config.ProgressColumn(
                "Health Index",
                min_value=0,
                max_value=100,
                format="%d / 100",
                width="small"
            ),
            "churn_risk_tier": st.column_config.TextColumn("Risk Tier", width="small"),
            "usage_velocity": st.column_config.TextColumn(
                "Usage Velocity",
                help="Recent 14-day daily events/seat vs Baseline 45-day daily events/seat. A steep drop indicates declining engagement.",
                width="small"
            ),
            "primary_risk_driver": st.column_config.TextColumn(
                "Root Cause / Status",
                help="Identifies the primary operational trigger: open urgent tickets, billing issues, or product usage drops.",
                width="medium"
            )
        },
        use_container_width=True,
        hide_index=True
    )

    # Optional deep-dive drawer for raw engineering metrics
    with st.expander("🔍 View Raw Analytical Telemetry (All 13 Columns)"):
        st.dataframe(
            filtered_df,
            use_container_width=True,
            hide_index=True
        )

    # Export to CSV for Customer Success team
    csv_data = filtered_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Download Filtered Accounts for PulseFlow CS Team (CSV)",
        data=csv_data,
        file_name="pulseflow_at_risk_accounts.csv",
        mime="text/csv",
        key="btn_download_csv"
    )
