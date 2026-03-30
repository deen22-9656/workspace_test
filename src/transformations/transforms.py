"""
Core transformation functions for the sales pipeline.

Each function is pure: it accepts a DataFrame, returns a *new* DataFrame
with the transformation applied, and never mutates its input.
"""

import pandas as pd
from typing import List


def normalize_dates(df: pd.DataFrame, date_col: str = "order_date") -> pd.DataFrame:
    """
    Parse the date column and re-format it as an ISO 8601 string (YYYY-MM-DD).

    Input dates arrive from the source system in YYYY-MM-DD format.
    The output column should also be a string in YYYY-MM-DD format.
    """
    df = df.copy()
    # BUG 1: the format string is wrong — the source data uses '%Y-%m-%d',
    # not '%d-%m-%Y'.  This causes a ValueError / ParserError at runtime.
    df[date_col] = pd.to_datetime(df[date_col], format="%d-%m-%Y")
    df[date_col] = df[date_col].dt.strftime("%Y-%m-%d")
    return df


def filter_valid_orders(df: pd.DataFrame) -> pd.DataFrame:
    """
    Drop rows that have a null value in any of the critical columns:
        order_id, customer_id, quantity, unit_price
    """
    df = df.copy()
    required = ["order_id", "customer_id", "quantity", "unit_price"]
    return df.dropna(subset=required).reset_index(drop=True)


def calculate_revenue(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add a 'revenue' column: revenue = quantity × unit_price.

    The source column containing the per-unit price is 'unit_price'.
    """
    df = df.copy()
    # BUG 2: 'selling_price' does not exist in the DataFrame.
    # The correct column name is 'unit_price'.
    df["revenue"] = df["quantity"] * df["selling_price"]
    return df


def apply_discount(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add a 'discounted_revenue' column by applying the order's discount rate.

    Formula:  discounted_revenue = revenue × (1 − discount_rate)

    A discount_rate of 0.10 means a 10 % discount, so the customer pays 90 %
    of the gross revenue.  Requires the 'revenue' column to already exist
    (run calculate_revenue first).
    """
    df = df.copy()
    # BUG 3: multiplying by discount_rate gives the *discount amount*, not the
    # amount the customer actually pays.  The correct formula is
    # revenue * (1 - discount_rate).
    df["discounted_revenue"] = df["revenue"] * df["discount_rate"]
    return df


def deduplicate(df: pd.DataFrame, subset: List[str] = None) -> pd.DataFrame:
    """
    Remove duplicate rows, keeping the *last* occurrence of each duplicate key.

    Default dedup key: ['order_id']
    """
    df = df.copy()
    if subset is None:
        subset = ["order_id"]
    return df.drop_duplicates(subset=subset, keep="last").reset_index(drop=True)


def get_customer_tier(df: pd.DataFrame) -> pd.DataFrame:
    """
    Assign a tier to every row based on that customer's *total* discounted revenue
    across all their orders in the DataFrame.

    Tier definitions
    ----------------
    Bronze : total discounted revenue  <  500
    Silver : 500 <= total discounted revenue  < 1500
    Gold   : total discounted revenue >= 1500

    Adds:
        customer_tier (str) — one of 'Bronze', 'Silver', 'Gold'

    Requires the 'discounted_revenue' column to exist (run apply_discount first).
    """
    raise NotImplementedError("TODO: implement get_customer_tier")
