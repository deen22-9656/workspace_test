import pandas as pd
from pathlib import Path


def load_csv(filepath: str) -> pd.DataFrame:
    """Load a CSV file from disk into a DataFrame."""
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Data file not found: {filepath}")
    return pd.read_csv(filepath)


def load_sales_data(filepath: str) -> pd.DataFrame:
    """
    Load raw sales data and coerce key identifier columns to strings.

    Expects a CSV with at minimum the columns:
        order_id, customer_id, order_date, product_id,
        product_category, quantity, unit_price, discount_rate, region
    """
    df = load_csv(filepath)

    for col in ("order_id", "customer_id", "product_id"):
        if col in df.columns:
            df[col] = df[col].astype(str)

    return df
