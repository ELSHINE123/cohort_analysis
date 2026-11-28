"""Pluggable file ingestion and Pydantic edge-validation adapter."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, IO, Union

import pandas as pd
from pydantic import BaseModel, ValidationError

from src.schemas import (
    ProductEventRecord,
    SubscriptionRecord,
    SupportTicketRecord,
)

SCHEMA_REGISTRY: dict[str, type[BaseModel]] = {
    "subscriptions": SubscriptionRecord,
    "product_events": ProductEventRecord,
    "support_tickets": SupportTicketRecord,
}


@dataclass
class IngestionResult:
    """Container for validated records and quarantined validation errors."""

    dataset_type: str
    valid_df: pd.DataFrame
    errors_df: pd.DataFrame
    total_rows: int
    valid_count: int
    error_count: int


def _read_tabular_source(
    file_source: Union[str, Path, IO[bytes]],
    filename: str | None = None,
) -> pd.DataFrame:
    """Read a CSV or Parquet file path or binary stream into a DataFrame."""
    # Streamlit's UploadedFile is an in-memory stream (no disk path), so check .name to detect extension
    resolved_name = filename or getattr(file_source, "name", None) or str(file_source)
    suffix = Path(resolved_name).suffix.lower()

    if suffix == ".csv":
        return pd.read_csv(file_source)
    if suffix == ".parquet":
        return pd.read_parquet(file_source)

    raise ValueError(
        f"Unsupported file format '{suffix}'. Expected '.csv' or '.parquet'."
    )


def _validate_required_columns(
    df: pd.DataFrame,
    model_cls: type[BaseModel],
    dataset_type: str,
) -> None:
    """Fail fast if required schema columns are missing from the uploaded file."""
    # Pull mandatory columns directly from Pydantic so schemas.py stays the single source of truth
    required_cols = {
        name
        for name, field in model_cls.model_fields.items()
        if field.is_required()
    }
    # Set subtraction immediately surfaces missing headers before iterating thousands of rows
    missing = sorted(required_cols - set(df.columns))
    if missing:
        raise ValueError(
            f"Missing required columns for '{dataset_type}': {', '.join(missing)}"
        )


def load_and_validate(
    file_source: Union[str, Path, IO[bytes]],
    dataset_type: str,
    filename: str | None = None,
) -> IngestionResult:
    """
    Ingest a CSV/Parquet source and validate every row against a canonical Pydantic schema.

    Valid rows are normalized into `valid_df`; invalid rows are isolated into
    `errors_df` with diagnostic messages so partial bad data never crashes ingestion.
    """
    if dataset_type not in SCHEMA_REGISTRY:
        supported = ", ".join(SCHEMA_REGISTRY.keys())
        raise ValueError(f"Unknown dataset_type '{dataset_type}'. Choose from: {supported}")

    model_cls = SCHEMA_REGISTRY[dataset_type]
    raw_df = _read_tabular_source(file_source, filename=filename)
    _validate_required_columns(raw_df, model_cls, dataset_type)

    # Convert Pandas NaN/NaT values to Python None so Optional fields validate cleanly.
    normalized_df = raw_df.astype(object).where(pd.notnull(raw_df), None)

    valid_records: list[dict[str, Any]] = []
    error_records: list[dict[str, Any]] = []

    for row_idx, row in enumerate(normalized_df.to_dict(orient="records")):
        try:
            # Unpack row dict as keyword args to enforce types, enums, and numeric bounds
            record = model_cls(**row)
            valid_records.append(record.model_dump())
        except ValidationError as exc:
            # Quarantine bad rows with diagnostics instead of crashing the whole upload
            error_msg = "; ".join(
                f"{'.'.join(str(loc) for loc in err['loc'])}: {err['msg']}"
                for err in exc.errors()
            )
            error_records.append({
                "row_index": row_idx,
                "validation_error": error_msg,
                **row,
            })

    valid_df = (
        pd.DataFrame(valid_records)
        if valid_records
        else pd.DataFrame(columns=list(model_cls.model_fields.keys()))
    )
    errors_df = pd.DataFrame(error_records)

    return IngestionResult(
        dataset_type=dataset_type,
        valid_df=valid_df,
        errors_df=errors_df,
        total_rows=len(raw_df),
        valid_count=len(valid_records),
        error_count=len(error_records),
    )


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent.parent
    sample_dir = project_root / "data" / "sample"

    print("=" * 60)
    print("🧪 Testing Pluggable Ingestion Adapter on Sample CSVs...")
    print("=" * 60)

    for ds_name in SCHEMA_REGISTRY:
        csv_path = sample_dir / f"{ds_name}.csv"
        result = load_and_validate(csv_path, ds_name)
        print(
            f"• {ds_name:<16} | Total: {result.total_rows:>6,} | "
            f"Valid: {result.valid_count:>6,} | Quarantined: {result.error_count}"
        )
