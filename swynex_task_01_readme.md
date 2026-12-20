# SWYNEX Data Analyst Internship — Task 01: Clean Transaction Records

A reproducible data-cleaning workflow for a simulated retail profitability project using the supplied synthetic dataset (`retail-sales-raw.csv`, 525 records, 8 fields). This repository preserves the raw input untouched, removes exact duplicates, standardizes category and region labels, quarantines invalid-date and missing-price records into an auditable quality log, calculates profitability metrics for valid orders, and documents three passing validation tests.

> **Disclaimer:** All inputs and test fixtures are fictional synthetic practice datasets supplied for the SWYNEX Data Analyst Internship (Task 01). No real customer data, credentials, or production systems are used.

---

## Repository Structure

| File | Description |
| :--- | :--- |
| `retail-sales-raw.csv` | Original supplied input (525 rows, 8 columns) — **untouched** |
| `data-dictionary.xlsx` | Supplied dataset schema and field definitions |
| `validation-template.csv` | Original blank validation template supplied by SWYNEX |
| `retail-sales-clean.csv` | **Clean output** — 483 validated, deduplicated records with calculated revenue, cost, and profit |
| `data-quality-log.csv` | **Audit log** — 42 excluded rows (25 exact duplicates removed + 17 quarantined records) with source row numbers and reasons |
| `retail-sales-quarantined.csv` | Isolated view of the 17 unique records failing strict date or `unit_price` validation |
| `validation-results.csv` | Completed validation test table documenting T01, T02, and T03 (`PASS`) |
| `clean_transactions.py` | *(Optional)* Reproducible Python/pandas script that runs the cleaning workflow and validation checks |

---

## Cleaning Workflow

1. **Preserve raw input:** Load `retail-sales-raw.csv` without modifying the original file.
2. **Exact duplicate removal:** Remove exact duplicate rows while keeping the first occurrence (`keep='first'`). Do not drop distinct transactions solely because amounts match.
3. **Label standardization:** Trim leading/trailing whitespace and standardize casing to Title Case on `category` and `region` (e.g., `home ` → `Home`, `electronics ` → `Electronics`).
4. **Strict date & price validation:** Parse `date` strictly as `YYYY-MM-DD`. Quarantine any row with an invalid date or missing `unit_price` instead of imputing values.
5. **Profitability calculation & reconciliation:**
   - For valid non-returned records (`returned == 0`):
     - `gross_revenue = quantity * unit_price`
     - `gross_cost = quantity * unit_cost`
     - `gross_profit = gross_revenue - gross_cost`
   - For returned records (`returned == 1`), set `gross_revenue`, `gross_cost`, and `gross_profit` to `0.00`.
   - Reconcile: `accepted (483) + duplicates (25) + quarantined (17) = 525` raw rows.

---

## Data Reconciliation Summary

| Stage / Category | Row Count | Notes |
| :--- | ---: | :--- |
| **Raw Input (`retail-sales-raw.csv`)** | **525** | 8 fields |
| Exact Duplicates Removed | 25 | First occurrence retained; logged as `duplicate_removed` |
| **Post-Deduplication Rows** | **500** | 8 category labels trimmed/standardized to Title Case |
| Quarantined — `invalid_date` only | 9 | Failed strict `YYYY-MM-DD` parsing (`invalid-date`) |
| Quarantined — `missing_unit_price` only | 7 | Null `unit_price` |
| Quarantined — both | 1 | `ORD-0086` had both `invalid-date` and null `unit_price` |
| **Total Quarantined** | **17** | Excluded from clean profitability output |
| **Accepted Clean Rows** | **483** | 444 non-returned (`returned=0`), 39 returned (`returned=1`) |
| **Reconciliation Check** | **525** | $483 + 25 + 17 = 525$ (matches raw input) |

### Clean Non-Returned Profitability (`returned = 0`, 444 orders)
- **Total Gross Revenue:** `699,180.00`
- **Total Gross Cost:** `454,517.12`
- **Total Gross Profit:** `244,662.88` (**34.99%** gross margin)

---

## Validation Evidence (`validation-results.csv`)

| Test ID | Test Case | Expected Result | Observed Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| **T01** | Normal input (`retail-sales-raw.csv`) | 525 raw = 25 duplicates + 17 quarantined + 483 accepted; unique `order_id`; no null `unit_price`; Title Case categories | 525 raw = 25 duplicates + 17 quarantined + 483 accepted; `unique order_id=True`; `null unit_price=0`; revenue `699,180.00` | **PASS** |
| **T02** | Missing or empty input (synthetic empty schema) | Gracefully handle 0-row input without crash; return 0 across all buckets with preserved output schema | 0 raw = 0 duplicates + 0 quarantined + 0 accepted; 11 output columns preserved | **PASS** |
| **T03** | Constraint violation (synthetic bad rows) | Remove 1 exact duplicate, quarantine 2 violating rows (`SYN-002` invalid date, `SYN-003` missing price), accept 1 trimmed row (`SYN-001` → `Office`, revenue `200.00`) | 4 raw = 1 duplicate + 2 quarantined + 1 accepted; `SYN-001` category=`'Office'`, `gross_revenue=200.00` | **PASS** |

---

## Assumptions, Decisions & Limitations

- **Duplicate handling:** Only exact row duplicates are removed, keeping the first occurrence. Post-deduplication checks confirmed 0 conflicting duplicate `order_id`s remained.
- **Quarantine over imputation:** Rows with `invalid-date` or missing `unit_price` were quarantined rather than imputed to preserve auditability and avoid distorting margin calculations.
- **Category normalization:** Whitespace trimming and Title Case standardization resolved 8 inconsistent labels (`home `, `electronics `, `office `, `accessories `).
- **Returned orders:** Profitability fields (`gross_revenue`, `gross_cost`, `gross_profit`) are set to `0.00` for returned transactions (`returned == 1`), reflecting zero net sales realization.
- **Limitations:** Currency units are unspecified in `data-dictionary.xlsx`; no external FX, tax, shipping, or restocking fee adjustments are modeled. All records are synthetic practice inputs.

---

## How to Reproduce

1. Ensure Python 3.9+ and `pandas` are installed:
   ```bash
   pip install pandas openpyxl
   ```
2. Place `retail-sales-raw.csv` in the same directory as your script (or update the input path).
3. Run your cleaning and validation script:
   ```bash
   python clean_transactions.py
   ```
4. Inspect `retail-sales-clean.csv`, `data-quality-log.csv`, `retail-sales-quarantined.csv`, and `validation-results.csv`.