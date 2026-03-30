"""
Integration tests for src/pipeline.py

These tests exercise the full run_pipeline() function end-to-end.
All tests in this file will fail until:
  - The three bugs in transforms.py are fixed (Tasks 1 & 3)
  - The step-ordering bug in pipeline.py is fixed (Task 2)
  - get_customer_tier() is implemented (Task 3)

Run with:  pytest tests/test_pipeline.py -v
"""

import pytest
import pandas as pd

from src.pipeline import run_pipeline


@pytest.fixture
def raw_sales_df():
    """Four clean orders spanning two customers — used for end-to-end assertions."""
    return pd.DataFrame(
        {
            "order_id": ["1001", "1002", "1003", "1004"],
            "customer_id": ["C001", "C002", "C001", "C003"],
            "customer_name": ["Alice", "Bob", "Alice", "Carol"],
            "order_date": ["2024-01-15", "2024-01-16", "2024-01-17", "2024-01-18"],
            "product_id": ["P001", "P002", "P001", "P006"],
            "product_category": ["Electronics", "Clothing", "Electronics", "Books"],
            "quantity": [2, 5, 1, 4],
            "unit_price": [299.99, 49.99, 299.99, 14.99],
            "discount_rate": [0.10, 0.05, 0.20, 0.00],
            "region": ["North", "South", "North", "East"],
        }
    )


class TestRunPipeline:
    # ------------------------------------------------------------------
    # Basic shape / column checks
    # ------------------------------------------------------------------

    def test_returns_a_dataframe(self, raw_sales_df):
        result = run_pipeline(raw_sales_df)
        assert isinstance(result, pd.DataFrame)

    def test_output_has_revenue_column(self, raw_sales_df):
        result = run_pipeline(raw_sales_df)
        assert "revenue" in result.columns

    def test_output_has_discounted_revenue_column(self, raw_sales_df):
        result = run_pipeline(raw_sales_df)
        assert "discounted_revenue" in result.columns

    def test_output_has_customer_tier_column(self, raw_sales_df):
        result = run_pipeline(raw_sales_df)
        assert "customer_tier" in result.columns

    # ------------------------------------------------------------------
    # Value correctness
    # ------------------------------------------------------------------

    def test_revenue_values_are_correct(self, raw_sales_df):
        result = run_pipeline(raw_sales_df)
        row = result[result["order_id"] == "1001"].iloc[0]
        # 2 × 299.99 = 599.98
        assert pytest.approx(row["revenue"], rel=1e-4) == 2 * 299.99

    def test_discounted_revenue_values_are_correct(self, raw_sales_df):
        result = run_pipeline(raw_sales_df)
        row = result[result["order_id"] == "1001"].iloc[0]
        # 599.98 × (1 − 0.10) = 539.982
        assert pytest.approx(row["discounted_revenue"], rel=1e-4) == 2 * 299.99 * 0.90

    def test_zero_discount_order_preserves_revenue(self, raw_sales_df):
        result = run_pipeline(raw_sales_df)
        row = result[result["order_id"] == "1004"].iloc[0]
        # discount_rate = 0.00 → discounted_revenue == revenue
        assert pytest.approx(row["discounted_revenue"], rel=1e-4) == row["revenue"]

    # ------------------------------------------------------------------
    # Date normalisation
    # ------------------------------------------------------------------

    def test_dates_are_iso_strings_after_pipeline(self, raw_sales_df):
        result = run_pipeline(raw_sales_df)
        for date_val in result["order_date"]:
            # This raises ValueError if the format is wrong
            pd.to_datetime(date_val, format="%Y-%m-%d")

    # ------------------------------------------------------------------
    # No nulls in key output columns
    # ------------------------------------------------------------------

    def test_no_nulls_in_key_output_columns(self, raw_sales_df):
        result = run_pipeline(raw_sales_df)
        for col in ["order_id", "revenue", "discounted_revenue", "customer_tier"]:
            null_count = result[col].isnull().sum()
            assert null_count == 0, f"Unexpected nulls in column '{col}'"

    # ------------------------------------------------------------------
    # Deduplication and filtering
    # ------------------------------------------------------------------

    def test_pipeline_deduplicates(self, raw_sales_df):
        df_with_dup = pd.concat(
            [raw_sales_df, raw_sales_df.iloc[[0]]], ignore_index=True
        )
        result = run_pipeline(df_with_dup)
        assert result["order_id"].duplicated().sum() == 0

    def test_pipeline_drops_rows_missing_quantity(self, raw_sales_df):
        df = raw_sales_df.copy()
        df.loc[2, "quantity"] = None
        result = run_pipeline(df)
        assert "1003" not in result["order_id"].values
