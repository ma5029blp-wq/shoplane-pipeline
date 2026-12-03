# ShopLane data-quality & insights pipeline

Cleans a messy ShopLane orders export (Jan-Jun 2026), writes a data-quality report,
produces charts and findings, and serves a Streamlit dashboard.

## Folder structure
```
data/raw/orders_raw.csv        # original export, never edited (read-only)
data/clean/orders_clean.csv    # made by pipeline.py
data/reference/                # answer key used only by the tests
outputs/                       # quality_report.md, findings.md, charts (.png)
notebooks/                     # step-by-step cleaning and exploration
pipeline.py                    # extract -> clean -> validate -> load
analysis.py                    # charts + findings (numbers computed, not typed)
app.py                         # Streamlit dashboard with filters
tests/test_pipeline.py         # pytest
```

## How to run
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate     Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt

python pipeline.py        # raw -> data/clean/orders_clean.csv + outputs/quality_report.md
python analysis.py        # charts and outputs/findings.md
streamlit run app.py      # dashboard
pytest -q                 # tests
```
Reproducibility check: delete `data/clean/` and run `python pipeline.py` again. The output is identical.

## Cleaning rules (5,120 raw rows -> 5,000 clean rows)
1. Removed 120 duplicate orders (kept first).
2. Standardised `city` (25 spellings -> 8, including KHI/LHR/ISB) and `category` (18 -> 6).
3. Parsed two date formats (`YYYY-MM-DD` and `DD/MM/YYYY`); all 5,000 dates valid.
4. Converted prices like `Rs 2,240` to numbers; 9 unreadable prices left missing.
5. Set impossible values to missing instead of guessing: 5 quantities <= 0, 14 ratings outside 1-5.
6. Added `order_value = quantity x unit_price`.
7. `validate()` stops the pipeline if any check fails.

Missing values that remain are not imputed: rating 755, delivery_days 200, customer_id 38,
unit_price 9, quantity 5. Details in `outputs/quality_report.md`.

## Findings
1. **Electronics is 15.8% of orders but 41.8% of revenue** (n = 4,986 orders with a known value).
2. **Slower deliveries get lower ratings:** 4.29 for 1-2 days (n = 774) vs 2.36 for 7+ days (n = 336).
3. **Peshawar, Multan and Hyderabad wait about twice as long** as Karachi, Lahore and Islamabad: 6.2 days (n = 981) vs 3.2 days (n = 3,073).

Limitations and an extra observation (March has about 1.9x the usual orders) are in `outputs/findings.md`.
Charts: `outputs/*.png`.
