## Import libraries
from pathlib import Path
from typing import Optional
import duckdb
import pandas as pd  

# Reslove the project root:.../cohort_analysis/
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_SQL_DIR = PROJECT_ROOT / 'sql'

class AnalyticsEngine:
    """
    Decoupled analytical query engine powered by DuckDB.
    Executes version-controlled SQL models against parquet datasets.

    """

    def __init__(self, sql_dir: Optional[Path] = None, connection:
        Optional[duckdb.DuckDBPyConnection] = None):

        """
        Initialize the engine with an optional SQL directory or DuckDB connection
        """
        self.sql_dir = sql_dir or DEFAULT_SQL_DIR

        # If no connection is passed, use a default in-process DuckDB session
    
        self.con = connection or duckdb.connect()

    def _load_sql(self, filename: str) -> str:
        """
        internal helper: Reads a .sq file from the sql_dir.
        """
        sql_path = self.sql_dir / filename
        if not sql_path.exists():
            raise FileNotFoundError(F"SQL model file not found: {sql_path}")
        return sql_path.read_text(encoding="utf-8")

    
    def get_cohort_retention(self) -> pd.DataFrame:
        """
        Executes Model 01: Cohort Logo Retention & Net Dollar Retention (NDR).
        Returns a DataFrame indexed by cohort_month and month_offset
        """
        sql = self._load_sql("01_cohort_retention.sql")
        return self.con.execute(sql).df()

    def get_mrr_waterfall(self) -> pd.DataFrame:
        """
        Executes Model 02: Monthly MRR Movement Waterfall (New, Expansion, Contraction, Churn).
        Returns a DataFrame grouped by billing_month
        """
        sql = self._load_sql("02_mrr_waterfall.sql")
        return self.con.execute(sql).df()

    def get_health_scores(self) -> pd.DataFrame:
        """
        Executes Model 03: 100 point Behavioral Health Scorecard & Churn Risk Tiers.
        Returns a DataFrame of active accounts ranked by chrurn risk.
        """
        sql = self._load_sql("03_health_scoring.sql")
        return self.con.execute(sql).df()



if __name__ == "__main__":
    print("=" * 60)
    print("🚀 Initializing DuckDB SaaS Analytics Engine...")
    print("=" * 60)

    engine = AnalyticsEngine()

    print("\n📊 1. Cohort Retention Matrix Sample:")
    df_cohort = engine.get_cohort_retention()
    print(df_cohort.head(5).to_string(index=False))
    print("\n📈 2. Monthly MRR Waterfall:")
    df_waterfall = engine.get_mrr_waterfall()
    print(df_waterfall.to_string(index=False))
    print("\n⚠️ 3. Top 5 Accounts at Critical Churn Risk:")
    df_health = engine.get_health_scores()
    critical_cols = [
        "account_id",
        "account_name",
        "plan_tier",
        "mrr_usd",
        "composite_health_score",
        "churn_risk_tier",
    ]
    print(df_health[critical_cols].head(5).to_string(index=False))
    print("\n✅ All 3 Analytical Models Executed Successfully!")



