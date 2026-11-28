"""Integration tests for the pluggable CSV/Parquet ingestion adapter."""

from io import BytesIO

import pandas as pd
import pytest

from src.adapters.file_loader import load_and_validate


def test_missing_required_columns_fails_fast(tmp_path) -> None:
    """Uploading a CSV missing mandatory columns must raise ValueError immediately."""
    bad_csv = tmp_path / "missing_mrr.csv"
    bad_csv.write_text("account_id,account_name\nACC-1,Acme\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Missing required columns"):
        load_and_validate(bad_csv, "subscriptions")


def test_unsupported_extension_raises_value_error(tmp_path) -> None:
    """Only .csv and .parquet are supported; other extensions must fail cleanly."""
    xlsx_path = tmp_path / "data.xlsx"
    xlsx_path.write_text("dummy", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported file format"):
        load_and_validate(xlsx_path, "subscriptions")


def test_quarantine_isolates_bad_rows_without_crashing() -> None:
    """
    Verify partial-success quarantine: valid rows pass through while invalid rows
    are isolated into errors_df with diagnostic messages.
    """
    csv_content = (
        "account_id,account_name,plan_tier,signup_date,billing_month,mrr_usd,contracted_seats,failed_payment_count,status\n"
        "ACC-1,Alpha Co,Starter,2025-01-05,2025-01-01,87,3,0,Active\n"
        "ACC-2,Broken Co,Enterprise,2025-01-10,2025-01-01,-250,10,0,Active\n"
        "ACC-3,Beta Co,Growth,2025-01-12,2025-01-01,396,8,1,Active\n"
    )
    # Use BytesIO with a .csv name to simulate Streamlit's in-memory UploadedFile stream
    stream = BytesIO(csv_content.encode("utf-8"))
    result = load_and_validate(stream, "subscriptions", filename="upload.csv")

    assert result.total_rows == 3
    assert result.valid_count == 2
    assert result.error_count == 1
    assert list(result.valid_df["account_id"]) == ["ACC-1", "ACC-3"]
    assert int(result.errors_df.iloc[0]["row_index"]) == 1
    assert "mrr_usd" in result.errors_df.iloc[0]["validation_error"]


def test_nan_resolution_hours_normalizes_to_none_for_support_tickets() -> None:
    """
    Pandas reads empty CSV cells as NaN; verify file_loader normalizes NaN -> None
    so Optional[float] validates cleanly for open tickets.
    """
    csv_content = (
        "ticket_id,account_id,created_date,priority,resolution_hours,status\n"
        "TKT-1,ACC-1,2025-05-01,Urgent,,Open\n"
        "TKT-2,ACC-1,2025-05-02,Low,4.5,Resolved\n"
    )
    stream = BytesIO(csv_content.encode("utf-8"))
    result = load_and_validate(stream, "support_tickets", filename="tickets.csv")

    assert result.valid_count == 2
    assert result.error_count == 0
    assert pd.isna(result.valid_df.iloc[0]["resolution_hours"])
