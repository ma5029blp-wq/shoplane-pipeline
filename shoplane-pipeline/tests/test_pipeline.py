import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
import pipeline  # noqa: E402


@pytest.fixture(scope="module")
def clean():
    return pipeline.run()


def test_row_count_after_dedupe(clean):
    assert len(clean) == 5000


def test_ids_unique(clean):
    assert clean["order_id"].is_unique


def test_city_and_category_standardised(clean):
    assert clean["city"].nunique() == 8
    assert clean["category"].nunique() == 6
    assert "Karachi" in set(clean["city"])


def test_price_parsing():
    df = pd.DataFrame({"unit_price": ["Rs 2,240", "510", None]})
    assert pipeline.parse_prices(df)["unit_price"].tolist()[:2] == [2240, 510]


def test_bad_values_become_missing():
    df = pd.DataFrame({"quantity": [-1, 2], "rating": [9.0, 4.0]})
    out = pipeline.fix_invalid_numbers(df)
    assert pd.isna(out["quantity"][0]) and pd.isna(out["rating"][0])
    assert out["quantity"][1] == 2 and out["rating"][1] == 4.0


def test_matches_answer_key(clean):
    truth = ROOT / "data" / "reference" / "orders_truth.csv"
    if not truth.exists():
        pytest.skip("reference file not present")
    t = pd.read_csv(truth, parse_dates=["order_date"])
    m = clean.merge(t, on="order_id", suffixes=("", "_t"))
    for col in ["order_date", "city", "category", "payment", "unit_price", "order_value"]:
        assert ((m[col] != m[col + "_t"]) & m[col].notna()).sum() == 0, col
