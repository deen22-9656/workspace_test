"""
Unit tests for src/validation/validators.py

These tests should all pass from the start — validators.py has no bugs.
Run with:  pytest tests/test_validators.py -v
"""

import pytest
import pandas as pd

from src.validation.validators import (
    validate_no_nulls,
    validate_positive_values,
    validate_date_format,
    validate_allowed_values,
    generate_quality_report,
)


@pytest.fixture
def clean_df():
    return pd.DataFrame(
        {
            "order_id": ["1001", "1002", "1003"],
            "revenue": [599.98, 249.95, 599.99],
            "order_date": ["2024-01-15", "2024-01-16", "2024-01-17"],
            "region": ["North", "South", "East"],
        }
    )


# ---------------------------------------------------------------------------
# validate_no_nulls
# ---------------------------------------------------------------------------


class TestValidateNoNulls:
    def test_passes_on_clean_data(self, clean_df):
        is_valid, bad_cols = validate_no_nulls(clean_df, ["order_id", "revenue"])
        assert is_valid is True
        assert bad_cols == []

    def test_detects_null_in_revenue(self, clean_df):
        clean_df.loc[1, "revenue"] = None
        is_valid, bad_cols = validate_no_nulls(clean_df, ["order_id", "revenue"])
        assert is_valid is False
        assert "revenue" in bad_cols

    def test_only_flags_columns_with_nulls(self, clean_df):
        clean_df.loc[0, "revenue"] = None
        _, bad_cols = validate_no_nulls(clean_df, ["order_id", "revenue"])
        assert "order_id" not in bad_cols


# ---------------------------------------------------------------------------
# validate_positive_values
# ---------------------------------------------------------------------------


class TestValidatePositiveValues:
    def test_all_positive(self, clean_df):
        assert validate_positive_values(clean_df, "revenue") is True

    def test_fails_on_zero(self, clean_df):
        clean_df.loc[0, "revenue"] = 0.0
        assert validate_positive_values(clean_df, "revenue") is False

    def test_fails_on_negative(self, clean_df):
        clean_df.loc[0, "revenue"] = -10.0
        assert validate_positive_values(clean_df, "revenue") is False


# ---------------------------------------------------------------------------
# validate_date_format
# ---------------------------------------------------------------------------


class TestValidateDateFormat:
    def test_valid_iso_dates_pass(self, clean_df):
        assert validate_date_format(clean_df, "order_date") is True

    def test_wrong_format_fails(self):
        bad_df = pd.DataFrame({"order_date": ["15/01/2024", "16/01/2024"]})
        assert validate_date_format(bad_df, "order_date") is False

    def test_mixed_formats_fail(self):
        mixed_df = pd.DataFrame({"order_date": ["2024-01-15", "15/01/2024"]})
        assert validate_date_format(mixed_df, "order_date") is False


# ---------------------------------------------------------------------------
# validate_allowed_values
# ---------------------------------------------------------------------------


class TestValidateAllowedValues:
    def test_all_values_allowed(self, clean_df):
        is_valid, invalid = validate_allowed_values(
            clean_df, "region", ["North", "South", "East", "West"]
        )
        assert is_valid is True
        assert len(invalid) == 0

    def test_detects_disallowed_value(self, clean_df):
        is_valid, invalid = validate_allowed_values(
            clean_df, "region", ["North", "South"]
        )
        assert is_valid is False
        assert "East" in invalid["region"].values


# ---------------------------------------------------------------------------
# generate_quality_report
# ---------------------------------------------------------------------------


class TestGenerateQualityReport:
    def test_report_has_expected_keys(self, clean_df):
        report = generate_quality_report(clean_df)
        for key in ("total_rows", "null_counts", "completeness_pct", "duplicate_order_ids"):
            assert key in report

    def test_total_rows_correct(self, clean_df):
        assert generate_quality_report(clean_df)["total_rows"] == 3

    def test_completeness_100_for_clean_data(self, clean_df):
        assert generate_quality_report(clean_df)["completeness_pct"] == 100.0

    def test_completeness_below_100_when_nulls_present(self, clean_df):
        clean_df.loc[0, "revenue"] = None
        report = generate_quality_report(clean_df)
        assert report["completeness_pct"] < 100.0

    def test_duplicate_detection(self):
        df = pd.DataFrame(
            {
                "order_id": ["1001", "1001", "1002"],
                "revenue": [100.0, 100.0, 200.0],
            }
        )
        report = generate_quality_report(df)
        assert report["duplicate_order_ids"] == 1
