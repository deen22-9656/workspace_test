"""
Sales pipeline orchestrator.

Wires together ingestion, transformation, and validation into a single
end-to-end flow.
"""

import pandas as pd

from src.ingestion.loader import load_sales_data
from src.transformations.transforms import (
    deduplicate,
    filter_valid_orders,
    normalize_dates,
    calculate_revenue,
    apply_discount,
    get_customer_tier,
)
from src.validation.validators import generate_quality_report


def run_pipeline(df: pd.DataFrame) -> pd.DataFrame:
    """
    Execute the full sales transformation pipeline on an in-memory DataFrame.

    Intended step order
    -------------------
    1. Deduplicate            – remove duplicate order_id rows (keep last)
    2. Filter invalid orders  – drop rows missing critical fields
    3. Normalize dates         – standardise order_date to YYYY-MM-DD strings
    4. Calculate revenue       – add  revenue = quantity × unit_price
    5. Apply discount          – add  discounted_revenue = revenue × (1 − discount_rate)
    6. Assign customer tier    – add  customer_tier based on per-customer totals

    Returns the fully transformed DataFrame.
    """
    # Step 1 – deduplicate
    df = deduplicate(df)

    # Step 2 – drop incomplete rows
    df = filter_valid_orders(df)

    # Step 3 – normalise dates
    df = normalize_dates(df)

    # BUG 4: apply_discount is called BEFORE calculate_revenue.
    # apply_discount requires the 'revenue' column, which does not exist yet.
    # Steps 4 and 5 are in the wrong order.

    # Step 4 (wrong) – discount applied before revenue exists → KeyError
    df = apply_discount(df)

    # Step 5 (wrong) – revenue calculated too late
    df = calculate_revenue(df)

    # Step 6 – customer tiers
    df = get_customer_tier(df)

    return df


def run_pipeline_from_file(filepath: str) -> pd.DataFrame:
    """Load raw sales data from *filepath* and run the full pipeline."""
    df = load_sales_data(filepath)
    report = generate_quality_report(df)
    print(
        f"[Pipeline] Loaded {report['total_rows']} rows. "
        f"Completeness: {report['completeness_pct']}%"
    )
    return run_pipeline(df)
