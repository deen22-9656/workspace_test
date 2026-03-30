"""
Unit tests for src/transformations/transforms.py

Run with:  pytest tests/test_transforms.py -v
"""

import pytest
import pandas as pd

from src.transformations.transforms import (
    normalize_dates,
    filter_valid_orders,
    calculate_revenue,
    apply_discount,
    deduplicate,
    get_customer_tier,
)


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def sample_orders():
    """A small, clean orders DataFrame used as the base for most tests."""
    return pd.DataFrame(
        {
            "order_id": ["1001", "1002", "1003"],
            "customer_id": ["C001", "C002", "C001"],
            "order_date": ["2024-01-15", "2024-01-16", "2024-01-17"],
            "quantity": [2, 5, 1],
            "unit_price": [299.99, 49.99, 599.99],
            "discount_rate": [0.10, 0.05, 0.15],
            "region": ["North", "South", "East"],
        }
    )


@pytest.fixture
def orders_with_revenue(sample_orders):
    """sample_orders with a pre-computed 'revenue' column added."""
    df = sample_orders.copy()
    df["revenue"] = df["quantity"] * df["unit_price"]
    return df


# ---------------------------------------------------------------------------
# normalize_dates
# ---------------------------------------------------------------------------


class TestNormalizeDates:
    def test_output_format_is_iso(self, sample_orders):
        """Dates should survive as YYYY-MM-DD strings after normalisation."""
        result = normalize_dates(sample_orders)
        assert result["order_date"].iloc[0] == "2024-01-15"
        assert result["order_date"].iloc[1] == "2024-01-16"
        assert result["order_date"].iloc[2] == "2024-01-17"

    def test_all_dates_parseable_after_transform(self, sample_orders):
        """Every value in the output column must be a valid ISO date string."""
        result = normalize_dates(sample_orders)
        # Raises ValueError if any value cannot be parsed — that would be a bug.
        pd.to_datetime(result["order_date"], format="%Y-%m-%d")

    def test_does_not_mutate_input(self, sample_orders):
        original = sample_orders["order_date"].iloc[0]
        normalize_dates(sample_orders)
        assert sample_orders["order_date"].iloc[0] == original


# ---------------------------------------------------------------------------
# filter_valid_orders
# ---------------------------------------------------------------------------


class TestFilterValidOrders:
    def test_removes_row_with_null_quantity(self, sample_orders):
        df = sample_orders.copy()
        df.loc[1, "quantity"] = None
        result = filter_valid_orders(df)
        assert len(result) == 2
        assert "1002" not in result["order_id"].values

    def test_removes_row_with_null_unit_price(self, sample_orders):
        df = sample_orders.copy()
        df.loc[0, "unit_price"] = None
        result = filter_valid_orders(df)
        assert len(result) == 2
        assert "1001" not in result["order_id"].values

    def test_clean_data_passes_through_unchanged(self, sample_orders):
        result = filter_valid_orders(sample_orders)
        assert len(result) == len(sample_orders)

    def test_does_not_mutate_input(self, sample_orders):
        df = sample_orders.copy()
        df.loc[0, "quantity"] = None
        original_len = len(sample_orders)
        filter_valid_orders(df)
        assert len(sample_orders) == original_len


# ---------------------------------------------------------------------------
# calculate_revenue
# ---------------------------------------------------------------------------


class TestCalculateRevenue:
    def test_revenue_column_is_added(self, sample_orders):
        result = calculate_revenue(sample_orders)
        assert "revenue" in result.columns

    def test_revenue_equals_quantity_times_unit_price(self, sample_orders):
        result = calculate_revenue(sample_orders)
        # order 1001: 2 × 299.99 = 599.98
        assert pytest.approx(result["revenue"].iloc[0], rel=1e-4) == 2 * 299.99
        # order 1002: 5 × 49.99 = 249.95
        assert pytest.approx(result["revenue"].iloc[1], rel=1e-4) == 5 * 49.99
        # order 1003: 1 × 599.99 = 599.99
        assert pytest.approx(result["revenue"].iloc[2], rel=1e-4) == 1 * 599.99

    def test_all_revenues_are_positive(self, sample_orders):
        result = calculate_revenue(sample_orders)
        assert (result["revenue"] > 0).all()

    def test_does_not_mutate_input(self, sample_orders):
        calculate_revenue(sample_orders)
        assert "revenue" not in sample_orders.columns


# ---------------------------------------------------------------------------
# apply_discount
# ---------------------------------------------------------------------------


class TestApplyDiscount:
    def test_discounted_revenue_column_is_added(self, orders_with_revenue):
        result = apply_discount(orders_with_revenue)
        assert "discounted_revenue" in result.columns

    def test_discounted_revenue_formula(self, orders_with_revenue):
        """discounted_revenue = revenue × (1 − discount_rate)"""
        result = apply_discount(orders_with_revenue)
        # order 1001: 599.98 × (1 − 0.10) = 539.982
        expected_0 = (2 * 299.99) * (1 - 0.10)
        assert pytest.approx(result["discounted_revenue"].iloc[0], rel=1e-4) == expected_0
        # order 1002: 249.95 × (1 − 0.05) = 237.4525
        expected_1 = (5 * 49.99) * (1 - 0.05)
        assert pytest.approx(result["discounted_revenue"].iloc[1], rel=1e-4) == expected_1

    def test_zero_discount_preserves_revenue(self, orders_with_revenue):
        df = orders_with_revenue.copy()
        df["discount_rate"] = 0.0
        result = apply_discount(df)
        assert pytest.approx(result["discounted_revenue"].tolist()) == df["revenue"].tolist()

    def test_full_discount_yields_zero(self, orders_with_revenue):
        df = orders_with_revenue.copy()
        df["discount_rate"] = 1.0
        result = apply_discount(df)
        assert pytest.approx(result["discounted_revenue"].tolist()) == [0.0, 0.0, 0.0]

    def test_does_not_mutate_input(self, orders_with_revenue):
        apply_discount(orders_with_revenue)
        assert "discounted_revenue" not in orders_with_revenue.columns


# ---------------------------------------------------------------------------
# deduplicate
# ---------------------------------------------------------------------------


class TestDeduplicate:
    def test_removes_duplicate_order_ids(self):
        df = pd.DataFrame({"order_id": ["1001", "1001", "1002"], "quantity": [2, 3, 5]})
        result = deduplicate(df)
        assert len(result) == 2

    def test_keeps_last_occurrence(self):
        df = pd.DataFrame({"order_id": ["1001", "1001"], "quantity": [2, 99]})
        result = deduplicate(df)
        assert result["quantity"].iloc[0] == 99

    def test_no_duplicates_unchanged(self, sample_orders):
        result = deduplicate(sample_orders)
        assert len(result) == len(sample_orders)

    def test_does_not_mutate_input(self):
        df = pd.DataFrame({"order_id": ["1001", "1001"], "quantity": [2, 99]})
        original_len = len(df)
        deduplicate(df)
        assert len(df) == original_len


# ---------------------------------------------------------------------------
# get_customer_tier  (currently raises NotImplementedError — Task 3)
# ---------------------------------------------------------------------------


class TestGetCustomerTier:
    def test_bronze_tier(self):
        """Total discounted revenue < 500 → Bronze."""
        df = pd.DataFrame(
            {
                "customer_id": ["C001", "C001"],
                "discounted_revenue": [150.0, 200.0],  # total = 350
            }
        )
        result = get_customer_tier(df)
        assert "customer_tier" in result.columns
        assert (result["customer_tier"] == "Bronze").all()

    def test_silver_tier(self):
        """500 ≤ total discounted revenue < 1500 → Silver."""
        df = pd.DataFrame(
            {
                "customer_id": ["C002", "C002"],
                "discounted_revenue": [600.0, 600.0],  # total = 1200
            }
        )
        result = get_customer_tier(df)
        assert (result["customer_tier"] == "Silver").all()

    def test_gold_tier(self):
        """Total discounted revenue ≥ 1500 → Gold."""
        df = pd.DataFrame(
            {
                "customer_id": ["C003", "C003"],
                "discounted_revenue": [1000.0, 600.0],  # total = 1600
            }
        )
        result = get_customer_tier(df)
        assert (result["customer_tier"] == "Gold").all()

    def test_multiple_customers_tiered_independently(self):
        """Each customer is tiered based on their own total, not the global total."""
        df = pd.DataFrame(
            {
                "customer_id": ["C001", "C001", "C002", "C002"],
                "discounted_revenue": [100.0, 200.0, 800.0, 800.0],
                # C001 total = 300  → Bronze
                # C002 total = 1600 → Gold
            }
        )
        result = get_customer_tier(df)
        c001_tiers = result.loc[result["customer_id"] == "C001", "customer_tier"].unique()
        c002_tiers = result.loc[result["customer_id"] == "C002", "customer_tier"].unique()
        assert list(c001_tiers) == ["Bronze"]
        assert list(c002_tiers) == ["Gold"]

    def test_does_not_mutate_input(self):
        df = pd.DataFrame(
            {"customer_id": ["C001"], "discounted_revenue": [100.0]}
        )
        get_customer_tier(df)
        assert "customer_tier" not in df.columns
