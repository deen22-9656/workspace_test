"""
Data quality validation helpers.

Each validator is a pure function that returns a result without side-effects.
"""

import pandas as pd
from typing import List, Tuple


def validate_no_nulls(
    df: pd.DataFrame, columns: List[str]
) -> Tuple[bool, List[str]]:
    """
    Check that none of the specified columns contain null values.

    Returns
    -------
    (is_valid, columns_with_nulls)
        is_valid             – True when every specified column is null-free
        columns_with_nulls   – list of column names that contain at least one null
    """
    cols_with_nulls = [c for c in columns if df[c].isnull().any()]
    return len(cols_with_nulls) == 0, cols_with_nulls


def validate_positive_values(df: pd.DataFrame, column: str) -> bool:
    """Return True if every value in *column* is strictly greater than zero."""
    return bool((df[column] > 0).all())


def validate_date_format(
    df: pd.DataFrame, date_col: str = "order_date", fmt: str = "%Y-%m-%d"
) -> bool:
    """
    Return True if every value in *date_col* can be parsed with *fmt*.

    Returns False (rather than raising) when any value does not match.
    """
    try:
        pd.to_datetime(df[date_col], format=fmt)
        return True
    except (ValueError, TypeError):
        return False


def validate_allowed_values(
    df: pd.DataFrame, column: str, allowed: List[str]
) -> Tuple[bool, pd.DataFrame]:
    """
    Check that every value in *column* belongs to the *allowed* set.

    Returns
    -------
    (is_valid, invalid_rows)
        is_valid     – True when no out-of-range values are found
        invalid_rows – sub-DataFrame containing only the offending rows
    """
    mask = ~df[column].isin(allowed)
    return not mask.any(), df[mask]


def generate_quality_report(df: pd.DataFrame) -> dict:
    """
    Produce a concise data-quality summary for *df*.

    Keys in the returned dict
    -------------------------
    total_rows         – int
    null_counts        – dict[column -> null count]
    duplicate_order_ids – count of duplicate order_id values (0 if column absent)
    completeness_pct   – float, percentage of non-null cells in the whole frame
    """
    total_cells = df.size
    null_total = int(df.isnull().sum().sum())
    completeness = round((1 - null_total / total_cells) * 100, 2) if total_cells else 100.0

    return {
        "total_rows": len(df),
        "null_counts": df.isnull().sum().to_dict(),
        "duplicate_order_ids": (
            int(df["order_id"].duplicated().sum()) if "order_id" in df.columns else 0
        ),
        "completeness_pct": completeness,
    }
