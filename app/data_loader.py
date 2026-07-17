"""
External Data Loader Module
============================
Allows users to upload and import external datasets (CSV, Excel, JSON, Parquet)
instead of using the synthetic data generator.

Features:
- Supports CSV, Excel (.xlsx/.xls), JSON, Parquet formats
- Auto-detects and maps columns using common naming variations
- Validates required columns (date, cost, provider) and data types
- Shows preview of uploaded data
- Falls back to synthetic data if no file is uploaded
"""

import pandas as pd
import numpy as np
from io import StringIO, BytesIO
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# ---------------------------------------------------------------------------
# Column Mapping Dictionary
# Maps common column name variations to the expected field names used by the app
# ---------------------------------------------------------------------------
COLUMN_MAPPINGS = {
    "date": ["date", "timestamp", "day", "time", "datetime", "event_date", "record_date", "period", "billing_date", "invoice_date", "start_date", "usage_date"],
    "provider": ["provider", "cloud", "cloud_provider", "vendor", "service_provider", "platform"],
    "service": ["service", "resource_type", "type", "product", "service_name", "resource", "sku", "meter_category"],
    "cost": ["cost", "spend", "amount", "total_cost", "price", "charge", "total_spend", "net_cost", "effective_cost", "billed_cost", "pretax_cost", "usage_cost"],
    "region": ["region", "location", "zone", "geography", "area", "datacenter", "data_center"],
    "environment": ["environment", "env", "tier", "stage", "deployment", "environment_type"],
    "department": ["department", "dept", "team", "business_unit", "division", "org", "organization", "cost_center", "project"],
    "usage_quantity": ["usage", "quantity", "units", "hours", "usage_quantity", "consumed_quantity", "volume"],
    "usage_unit": ["usage_unit", "unit", "measure", "uom", "unit_of_measure", "metric"],
    "cpu_utilization_pct": ["cpu", "cpu_utilization", "cpu_pct", "cpu_usage", "cpu_utilization_percent", "avg_cpu"],
    "memory_utilization_pct": ["memory", "memory_utilization", "memory_pct", "memory_usage", "memory_utilization_percent", "avg_memory"],
    "resource_id": ["resource_id", "resourceid", "id", "instance_id", "instanceid", "vm_id", "vm_name", "name"],
    "monthly_cost": ["monthly_cost", "monthlycost", "monthly_spend", "monthly_charge"],
    "status": ["status", "state", "power_state", "instance_state", "vm_state"]
}

# ---------------------------------------------------------------------------
# Required columns — the minimum needed for the dashboard to work
# ---------------------------------------------------------------------------
REQUIRED_COLUMNS = ["date", "provider", "cost"]

# ---------------------------------------------------------------------------
# All supported file formats and their pandas readers
# ---------------------------------------------------------------------------
SUPPORTED_FORMATS = {
    ".csv": "CSV",
    ".xlsx": "Excel",
    ".xls": "Excel",
    ".json": "JSON",
    ".parquet": "Parquet",
    ".pq": "Parquet",
}


def detect_file_format(filename: str) -> str:
    """
    Detect the file format from the filename extension.

    Args:
        filename: Name of the uploaded file

    Returns:
        Format name: 'CSV', 'Excel', 'JSON', 'Parquet', or None if unsupported
    """
    import os
    ext = os.path.splitext(filename)[1].lower()
    return SUPPORTED_FORMATS.get(ext, None)


def auto_map_columns(df: pd.DataFrame) -> dict:
    """
    Automatically map dataframe columns to expected field names.

    For each expected field, checks all known name variations against the
    actual dataframe columns (case-insensitive match).

    Args:
        df: Input dataframe from uploaded file

    Returns:
        Dictionary mapping expected field -> actual column name (or None if not found)
    """
    actual_cols_lower = {c.lower().strip(): c for c in df.columns}
    mapping = {}

    for expected, variants in COLUMN_MAPPINGS.items():
        found = None
        for v in variants:
            if v.lower() in actual_cols_lower:
                found = actual_cols_lower[v.lower()]
                break
        mapping[expected] = found

    return mapping


def validate_dataframe(df: pd.DataFrame, column_map: dict) -> tuple:
    """
    Validate the dataframe has the required columns and proper data types.

    Args:
        df: Input dataframe
        column_map: Dictionary mapping expected -> actual column names

    Returns:
        Tuple of (is_valid: bool, errors: list, warnings: list)
    """
    errors = []
    warnings = []

    # Check for required columns
    for req in REQUIRED_COLUMNS:
        if column_map.get(req) is None:
            errors.append(
                f"Required column '{req}' not found. "
                f"We need a column named one of: {', '.join(COLUMN_MAPPINGS[req])}"
            )

    if errors:
        return False, errors, warnings

    # Validate date column is parseable
    date_col = column_map["date"]
    try:
        # Try to parse the date column; coerce errors to NaT
        parsed_dates = pd.to_datetime(df[date_col], errors="coerce")
        null_count = parsed_dates.isna().sum()
        if null_count > 0:
            warnings.append(
                f"Could not parse {null_count} of {len(df)} date values "
                f"in column '{date_col}'. These rows will be dropped."
            )
    except Exception as e:
        errors.append(f"Cannot parse date column '{date_col}': {str(e)}")

    # Validate cost column is numeric
    cost_col = column_map["cost"]
    try:
        df[cost_col] = pd.to_numeric(df[cost_col], errors="coerce")
        null_count = df[cost_col].isna().sum()
        if null_count > 0:
            warnings.append(
                f"Could not convert {null_count} of {len(df)} cost values "
                f"in column '{cost_col}' to numbers. These rows will be dropped."
            )
    except Exception as e:
        errors.append(f"Cannot parse cost column '{cost_col}': {str(e)}")

    return len(errors) == 0, errors, warnings


def read_uploaded_file(uploaded_file) -> pd.DataFrame:
    """
    Read an uploaded file into a pandas DataFrame.

    Args:
        uploaded_file: Streamlit UploadedFile object (or any file-like with .name and .read())

    Returns:
        Parsed DataFrame, or raises ValueError on failure
    """
    fmt = detect_file_format(uploaded_file.name)
    if fmt is None:
        raise ValueError(
            f"Unsupported file format: '{uploaded_file.name}'. "
            f"Supported formats: {', '.join(SUPPORTED_FORMATS.keys())}"
        )

    # Read the file bytes
    file_bytes = uploaded_file.read()
    uploaded_file.seek(0)  # Reset for potential re-read

    try:
        if fmt == "CSV":
            # Try utf-8 first, then common encodings
            try:
                df = pd.read_csv(StringIO(file_bytes.decode("utf-8")))
            except UnicodeDecodeError:
                df = pd.read_csv(StringIO(file_bytes.decode("latin-1")))
        elif fmt == "Excel":
            df = pd.read_excel(BytesIO(file_bytes))
        elif fmt == "JSON":
            df = pd.read_json(BytesIO(file_bytes))
        elif fmt == "Parquet":
            df = pd.read_parquet(BytesIO(file_bytes))
        else:
            raise ValueError(f"Unsupported format: {fmt}")

        return df

    except Exception as e:
        raise ValueError(f"Error reading file '{uploaded_file.name}': {str(e)}")


def normalize_dataframe(
    df: pd.DataFrame,
    column_map: dict,
    drop_invalid_dates: bool = True,
    drop_invalid_costs: bool = True
) -> pd.DataFrame:
    """
    Normalize the uploaded dataframe to the app's standard column names and types.

    - Renames columns using the mapping
- Drops rows with invalid dates and costs (optional)
    - Fills in defaults for optional columns

    Args:
        df: Input dataframe
        column_map: Mapping from expected -> actual column names
        drop_invalid_dates: If True, drop rows with NaT dates
        drop_invalid_costs: If True, drop rows with NaN costs

    Returns:
        Normalized DataFrame with standard column names
    """
    norm = df.copy()

    # Rename columns to standard names
    rename = {v: k for k, v in column_map.items() if v is not None}
    norm.rename(columns=rename, inplace=True)

    # Parse date column
    if "date" in norm.columns:
        norm["date"] = pd.to_datetime(norm["date"], errors="coerce")
        if drop_invalid_dates:
            before = len(norm)
            norm.dropna(subset=["date"], inplace=True)
            if len(norm) < before:
                pass  # handled by validate warnings

    # Convert cost to numeric
    if "cost" in norm.columns:
        norm["cost"] = pd.to_numeric(norm["cost"], errors="coerce")
        if drop_invalid_costs:
            before = len(norm)
            norm.dropna(subset=["cost"], inplace=True)
            if len(norm) < before:
                pass  # handled by validate warnings

    # Fill defaults for optional columns if missing
    if "region" not in norm.columns:
        norm["region"] = "Unspecified"
    if "environment" not in norm.columns:
        norm["environment"] = "Production"
    if "department" not in norm.columns:
        norm["department"] = "Engineering"
    if "usage_quantity" not in norm.columns:
        norm["usage_quantity"] = 1.0
    if "usage_unit" not in norm.columns:
        norm["usage_unit"] = "units"
    if "service" not in norm.columns:
        norm["service"] = "General"

    return norm.reset_index(drop=True)


def parse_uploaded_data(uploaded_file) -> dict:
    """
    Complete pipeline: read -> map -> validate -> normalize an uploaded file.

    This is the main entry point for the dashboard to use.

    Args:
        uploaded_file: Streamlit UploadedFile object

    Returns:
        Dictionary with keys:
            - 'success': bool
            - 'df': normalized DataFrame (if success)
            - 'column_map': auto-detected column mapping (if success)
            - 'preview': first 5 rows as dict (for display)
            - 'errors': list of error messages (if not success)
            - 'warnings': list of warning messages
            - 'original_columns': list of original column names
    """
    result = {"success": False, "df": None, "column_map": None,
              "preview": None, "errors": [], "warnings": [],
              "original_columns": []}

    try:
        # 1. Read the file
        df = read_uploaded_file(uploaded_file)
        result["original_columns"] = list(df.columns)

        # 2. Auto-map columns
        column_map = auto_map_columns(df)
        result["column_map"] = column_map

        # 3. Validate
        is_valid, errors, warnings = validate_dataframe(df, column_map)
        result["errors"] = errors
        result["warnings"] = warnings

        if not is_valid:
            return result

        # 4. Normalize
        normalized = normalize_dataframe(df, column_map)

        # 5. Create preview
        preview = normalized.head(5).copy()
        if "date" in preview.columns:
            preview["date"] = preview["date"].dt.strftime("%Y-%m-%d")
        result["preview"] = preview.to_dict("records")
        result["columns_preview"] = list(preview.columns)

        result["df"] = normalized
        result["success"] = True

        return result

    except Exception as e:
        result["errors"].append(str(e))
        return result


def generate_sample_template() -> str:
    """
    Generate a sample CSV template that users can download to understand the
    expected data format.

    Returns:
        CSV string of sample data
    """
    import io

    sample = pd.DataFrame({
        "date": pd.date_range(start="2025-01-01", periods=10, freq="D").strftime("%Y-%m-%d"),
        "provider": ["AWS", "AWS", "Azure", "Azure", "GCP", "GCP", "AWS", "Azure", "GCP", "AWS"],
        "service": ["EC2", "S3", "Virtual Machines", "Blob Storage",
                    "Compute Engine", "Cloud Storage", "Lambda",
                    "SQL Database", "BigQuery", "RDS"],
        "cost": [150.25, 45.00, 230.10, 67.80, 189.50, 23.40, 12.75, 312.00, 98.60, 55.30],
        "region": ["us-east-1", "us-west-2", "eastus", "westeurope",
                   "us-central1", "europe-west1", "eu-west-1",
                   "southeastasia", "us-east4", "ap-southeast-2"],
        "environment": ["Production", "Staging", "Production", "Development",
                        "Production", "QA", "Staging", "Production", "Development", "Production"],
        "department": ["Engineering", "Data Science", "DevOps", "Marketing",
                       "Engineering", "Finance", "Data Science", "DevOps", "Engineering", "Marketing"],
        "usage_quantity": [100, 500, 200, 1000, 300, 150, 50, 400, 250, 80],
        "usage_unit": ["hours", "GB", "hours", "GB-months",
                       "hours", "GB", "requests", "hours", "GB", "hours"]
    })

    buf = StringIO()
    sample.to_csv(buf, index=False)
    return buf.getvalue()