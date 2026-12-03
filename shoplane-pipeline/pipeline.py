"""ShopLane pipeline: raw orders CSV -> clean CSV + data-quality report.

Run:  python pipeline.py
Reads data/raw/orders_raw.csv (never edited) and writes
  data/clean/orders_clean.csv
  outputs/quality_report.md
"""
import logging
import sys
from pathlib import Path

import pandas as pd

# ---- Config ---------------------------------------------------------------
ROOT = Path(__file__).parent
RAW_PATH = ROOT / "data" / "raw" / "orders_raw.csv"
CLEAN_PATH = ROOT / "data" / "clean" / "orders_clean.csv"
REPORT_PATH = ROOT / "outputs" / "quality_report.md"

CITY_ALIASES = {"khi": "Karachi", "lhr": "Lahore", "isb": "Islamabad"}
VALID_RATING = (1, 5)
EXPECTED_CITIES = 8
EXPECTED_CATEGORIES = 6

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("pipeline")


# ---- Extract --------------------------------------------------------------
def load_raw(path: Path = RAW_PATH) -> pd.DataFrame:
    df = pd.read_csv(path)
    log.info("loaded raw: %d rows", len(df))
    return df


# ---- Transform: one cleaning rule per function ------------------------------
def drop_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    out = df.drop_duplicates().drop_duplicates(subset="order_id", keep="first")
    log.info("drop duplicates: %d -> %d rows", len(df), len(out))
    return out


def clean_text(df: pd.DataFrame) -> pd.DataFrame:
    """Trim spaces, fix case, expand city codes (KHI/LHR/ISB)."""
    df = df.copy()
    df["city"] = df["city"].str.strip().str.lower().replace(CITY_ALIASES).str.title()
    df["category"] = df["category"].str.strip().str.title()
    log.info("text: %d cities, %d categories", df["city"].nunique(), df["category"].nunique())
    return df


def parse_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Two formats exist: YYYY-MM-DD and DD/MM/YYYY (day first)."""
    df = df.copy()
    iso = df["order_date"].str.match(r"^\d{4}-\d{2}-\d{2}$")
    parsed = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    parsed[iso] = pd.to_datetime(df.loc[iso, "order_date"], format="%Y-%m-%d")
    parsed[~iso] = pd.to_datetime(df.loc[~iso, "order_date"], format="%d/%m/%Y", errors="coerce")
    df["order_date"] = parsed
    log.info("dates: %d unparseable", df["order_date"].isna().sum())
    return df


def parse_prices(df: pd.DataFrame) -> pd.DataFrame:
    """'Rs 2,240' -> 2240. Unreadable values become NaN (errors='coerce')."""
    df = df.copy()
    txt = df["unit_price"].astype("string").str.replace(r"[Rs,\s]", "", regex=True)
    df["unit_price"] = pd.to_numeric(txt, errors="coerce")
    log.info("prices: %d missing/unreadable", df["unit_price"].isna().sum())
    return df


def fix_invalid_numbers(df: pd.DataFrame) -> pd.DataFrame:
    """Impossible values are set to missing, not guessed."""
    df = df.copy()
    bad_qty = df["quantity"] <= 0
    bad_rating = df["rating"].notna() & ~df["rating"].between(*VALID_RATING)
    df.loc[bad_qty, "quantity"] = pd.NA
    df.loc[bad_rating, "rating"] = pd.NA
    log.info("invalid: %d quantities, %d ratings set to missing", bad_qty.sum(), bad_rating.sum())
    return df


def add_order_value(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["order_value"] = df["quantity"] * df["unit_price"]
    return df


def set_types(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["quantity"] = df["quantity"].astype("Int64")
    df["delivery_days"] = df["delivery_days"].astype("Int64")
    df["order_value"] = df["order_value"].astype("Int64")
    df["unit_price"] = df["unit_price"].astype("Int64")
    return df.sort_values("order_id").reset_index(drop=True)


# ---- Validate -------------------------------------------------------------
def validate(df: pd.DataFrame) -> None:
    """Stop the pipeline if the cleaned data breaks a rule."""
    checks = {
        "order_id unique": df["order_id"].is_unique,
        f"{EXPECTED_CITIES} cities": df["city"].nunique() == EXPECTED_CITIES,
        f"{EXPECTED_CATEGORIES} categories": df["category"].nunique() == EXPECTED_CATEGORIES,
        "dates parsed": df["order_date"].notna().all(),
        "ratings in 1-5": df["rating"].dropna().between(*VALID_RATING).all(),
        "quantity > 0": (df["quantity"].dropna() > 0).all(),
        "delivery_days > 0": (df["delivery_days"].dropna() > 0).all(),
    }
    for name, ok in checks.items():
        log.info("check %-18s %s", name, "PASS" if ok else "FAIL")
    if not all(checks.values()):
        sys.exit("Validation failed - pipeline stopped.")


# ---- Report ---------------------------------------------------------------
def quality_report(raw: pd.DataFrame, clean: pd.DataFrame) -> str:
    miss = clean.isna().sum()
    lines = [
        "# Data-quality report", "",
        f"- Raw rows: **{len(raw):,}**",
        f"- Duplicate rows removed: **{len(raw) - len(clean):,}**",
        f"- Clean rows: **{len(clean):,}**", "",
        "## Cleaning rules applied",
        "1. Removed exact duplicate rows and repeated `order_id`s (kept first).",
        "2. Trimmed whitespace and fixed case in `city` and `category`; expanded KHI/LHR/ISB.",
        "3. Parsed two date formats (YYYY-MM-DD and DD/MM/YYYY).",
        "4. Converted `unit_price` text such as `Rs 2,240` to numbers.",
        "5. Quantities <= 0 and ratings outside 1-5 set to missing (not guessed).",
        "6. Added `order_value = quantity x unit_price`.", "",
        "## Missing values left in the clean data (not imputed)",
        "| Column | Missing | % |", "|---|---|---|",
    ]
    for col, n in miss[miss > 0].items():
        lines.append(f"| {col} | {n:,} | {n / len(clean):.1%} |")
    lines += ["", "Missing ratings mean the customer did not rate; missing delivery_days, "
              "customer_id and prices are source gaps that cannot be recovered from this file."]
    return "\n".join(lines) + "\n"


# ---- Load -----------------------------------------------------------------
def run() -> pd.DataFrame:
    raw = load_raw()
    df = (raw.pipe(drop_duplicates).pipe(clean_text).pipe(parse_dates).pipe(parse_prices)
             .pipe(fix_invalid_numbers).pipe(add_order_value).pipe(set_types))
    validate(df)
    CLEAN_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_PATH, index=False)
    REPORT_PATH.write_text(quality_report(raw, df), encoding="utf-8")
    log.info("wrote %s (%d rows) and %s", CLEAN_PATH.name, len(df), REPORT_PATH.name)
    return df


if __name__ == "__main__":
    run()
