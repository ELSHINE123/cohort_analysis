## Import libraries
from pathlib import Path
from typing import Optional
import duckdb
import pandas as pd  

# Resolve the project root: .../cohort_analysis/
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_SQL_DIR = PROJECT_ROOT / "sql"
DEFAULT_DATA_DIR = PROJECT_ROOT / "data" / "sample"
CANONICAL_TABLES = ("subscriptions", "product_events", "support_tickets")


class AnalyticsEngine:
    """
    Decoupled analytical query engine powered by DuckDB.
    Executes version-controlled SQL models against registered Parquet views
    or in-memory validated DataFrames.
    """

    def __init__(
        self,
        sql_dir: Optional[Path] = None,
        data_dir: Optional[Path] = None,
        connection: Optional[duckdb.DuckDBPyConnection] = None,
    ):
        """
        Initialize the engine with optional SQL/data directories or DuckDB connection.
        """
        self.sql_dir = sql_dir or DEFAULT_SQL_DIR
        self.data_dir = data_dir or DEFAULT_DATA_DIR

        # If no connection is passed, use a default in-process DuckDB session
        self.con = connection or duckdb.connect()
        self.reset_to_default_sources()

    def reset_to_default_sources(self) -> None:
        """Bind canonical logical views to the default sample Parquet files."""
        for table_name in CANONICAL_TABLES:
            parquet_path = self.data_dir / f"{table_name}.parquet"
            if not parquet_path.exists():
                raise FileNotFoundError(f"Default dataset not found: {parquet_path}")
            self.con.execute(
                f"CREATE OR REPLACE VIEW {table_name} AS "
                f"SELECT * FROM read_parquet('{parquet_path.as_posix()}')"
            )

    def register_dataframe(self, table_name: str, df: pd.DataFrame) -> None:
        """
        Swap a canonical logical view in DuckDB with an in-memory DataFrame.
        """
        if table_name not in CANONICAL_TABLES:
            allowed = ", ".join(CANONICAL_TABLES)
            raise ValueError(f"Invalid table '{table_name}'. Must be one of: {allowed}")

        temp_name = f"_uploaded_{table_name}"
        self.con.register(temp_name, df)
        self.con.execute(
            f"CREATE OR REPLACE VIEW {table_name} AS SELECT * FROM {temp_name}"
        )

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



