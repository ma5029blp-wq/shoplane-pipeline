# Data-quality report

- Raw rows: **5,120**
- Duplicate rows removed: **120**
- Clean rows: **5,000**

## Cleaning rules applied
1. Removed exact duplicate rows and repeated `order_id`s (kept first).
2. Trimmed whitespace and fixed case in `city` and `category`; expanded KHI/LHR/ISB.
3. Parsed two date formats (YYYY-MM-DD and DD/MM/YYYY).
4. Converted `unit_price` text such as `Rs 2,240` to numbers.
5. Quantities <= 0 and ratings outside 1-5 set to missing (not guessed).
6. Added `order_value = quantity x unit_price`.

## Missing values left in the clean data (not imputed)
| Column | Missing | % |
|---|---|---|
| customer_id | 38 | 0.8% |
| quantity | 5 | 0.1% |
| unit_price | 9 | 0.2% |
| delivery_days | 200 | 4.0% |
| rating | 755 | 15.1% |
| order_value | 14 | 0.3% |

Missing ratings mean the customer did not rate; missing delivery_days, customer_id and prices are source gaps that cannot be recovered from this file.
