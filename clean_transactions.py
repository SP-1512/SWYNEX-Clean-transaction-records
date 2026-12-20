# ============================================================
# RETAIL SALES DATA CLEANING AND VALIDATION
# ============================================================

# CELL 1: IMPORT LIBRARIES AND UPLOAD FILES

import pandas as pd
import numpy as np
import os
import zipfile

from google.colab import files

uploaded = files.upload()

raw = pd.read_csv("retail-sales-raw.csv")
template = pd.read_csv("validation-template.csv")

print("Files uploaded successfully!")
print("Raw dataset shape:", raw.shape)
print("Validation template shape:", template.shape)

display(raw.head())
display(template)


# CELL 2: DEFINE REQUIRED COLUMNS AND STANDARDIZATION

REQUIRED_COLUMNS = [
    "order_id", "date", "region", "category",
    "quantity", "unit_price", "unit_cost", "returned"
]

CLEAN_COLUMNS = REQUIRED_COLUMNS + [
    "gross_revenue", "gross_cost", "gross_profit"
]

def standardize_label(value):
    if pd.isna(value):
        return value

    value = str(value).strip().casefold()

    labels = {
        "electronics": "Electronics",
        "home": "Home",
        "accessories": "Accessories",
        "office": "Office",
        "north": "North",
        "south": "South",
        "east": "East",
        "west": "West"
    }

    return labels.get(value, value.title())


# CELL 3: STRICT DATE VALIDATION

def strict_date(value):
    if pd.isna(value):
        return pd.NaT

    value = str(value).strip()

    if len(value) != 10:
        return pd.NaT

    try:
        parsed = pd.to_datetime(
            value,
            format="%Y-%m-%d",
            errors="raise"
        )

        if parsed.strftime("%Y-%m-%d") != value:
            return pd.NaT

        return parsed

    except (ValueError, TypeError):
        return pd.NaT


# CELL 4: MAIN DATA CLEANING FUNCTION

def clean_retail_data(raw):

    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in raw.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    data = raw[REQUIRED_COLUMNS].copy()

    data.insert(
        0,
        "source_row",
        range(2, len(data) + 2)
    )

    quality_log = []
    seen = set()
    duplicate_indices = []

    # Remove exact duplicates
    for idx, row in data.iterrows():

        key = tuple(
            "__MISSING__" if pd.isna(v) else v
            for v in row[REQUIRED_COLUMNS].tolist()
        )

        if key in seen:
            duplicate_indices.append(idx)

            quality_log.append({
                "source_row": row["source_row"],
                "status": "EXCLUDED_DUPLICATE",
                "reason": "Exact duplicate record"
            })

        else:
            seen.add(key)

    data = data.drop(index=duplicate_indices).copy()

    # Standardize labels
    data["category"] = data["category"].apply(
        standardize_label
    )

    data["region"] = data["region"].apply(
        standardize_label
    )

    # Validate dates
    parsed_dates = pd.to_datetime(
        data["date"].apply(strict_date),
        errors="coerce"
    )

    # Identify missing prices
    missing_price = data["unit_price"].isna()
    invalid_date = parsed_dates.isna()

    # Quarantine invalid records
    quarantine_mask = invalid_date | missing_price

    quarantined = data[quarantine_mask].copy()

    for idx, row in quarantined.iterrows():

        reasons = []

        if invalid_date.loc[idx]:
            reasons.append(
                "Invalid date; expected strict YYYY-MM-DD"
            )

        if missing_price.loc[idx]:
            reasons.append("Missing unit_price")

        quality_log.append({
            "source_row": row["source_row"],
            "status": "QUARANTINED",
            "reason": "; ".join(reasons)
        })

    # Keep valid records
    clean = data[~quarantine_mask].copy()

    clean["date"] = (
        parsed_dates[~quarantine_mask]
        .dt.strftime("%Y-%m-%d")
    )

    # Convert numeric columns
    numeric_columns = [
        "quantity", "unit_price", "unit_cost", "returned"
    ]

    for col in numeric_columns:
        clean[col] = pd.to_numeric(
            clean[col],
            errors="raise"
        )

    # Calculate financial columns
    returned = clean["returned"].eq(1)

    clean["gross_revenue"] = (
        clean["quantity"] * clean["unit_price"]
    ).where(~returned, 0)

    clean["gross_cost"] = (
        clean["quantity"] * clean["unit_cost"]
    ).where(~returned, 0)

    clean["gross_profit"] = (
        clean["gross_revenue"] - clean["gross_cost"]
    )

    clean = clean[CLEAN_COLUMNS].reset_index(drop=True)

    quality_log = pd.DataFrame(
        quality_log,
        columns=["source_row", "status", "reason"]
    ).sort_values("source_row").reset_index(drop=True)

    quarantined = quarantined.reset_index(drop=True)

    return clean, quality_log, quarantined


# CELL 5: EXECUTE DATA CLEANING

clean, quality_log, quarantined = clean_retail_data(raw)

print("DATA CLEANING SUMMARY")
print("---------------------")

print("Original records:", len(raw))

print(
    "Duplicates removed:",
    (quality_log["status"] == "EXCLUDED_DUPLICATE").sum()
)

print(
    "Quarantined records:",
    (quality_log["status"] == "QUARANTINED").sum()
)

print("Final clean records:", len(clean))

display(clean.head())


# CELL 6: VALIDATION TESTS

validation_results = []

# T01: NORMAL INPUT

duplicate_count = (
    quality_log["status"] == "EXCLUDED_DUPLICATE"
).sum()

quarantine_count = (
    quality_log["status"] == "QUARANTINED"
).sum()

dates_ok = clean["date"].apply(
    lambda x: (
        isinstance(x, str)
        and pd.notna(strict_date(x))
        and strict_date(x).strftime("%Y-%m-%d") == x
    )
).all()

returned_ok = (
    clean.loc[
        clean["returned"] == 1,
        ["gross_revenue", "gross_cost", "gross_profit"]
    ] == 0
).all().all()

labels_ok = (
    set(clean["category"].dropna()).issubset(
        {"Electronics", "Home", "Accessories", "Office"}
    )
    and
    set(clean["region"].dropna()).issubset(
        {"North", "South", "East", "West"}
    )
)

t01_pass = (
    len(clean) == 483
    and duplicate_count == 25
    and quarantine_count == 17
    and dates_ok
    and returned_ok
    and labels_ok
)

validation_results.append({
    "test_id": "T01",
    "test_case": "Normal input",
    "expected": "483 valid records, 25 duplicates removed, 17 quarantined",
    "observed": (
        f"{len(clean)} valid, {duplicate_count} duplicates, "
        f"{quarantine_count} quarantined"
    ),
    "pass_fail": "PASS" if t01_pass else "FAIL",
    "evidence": (
        f"Dates valid: {dates_ok}; labels valid: {labels_ok}; "
        f"returned calculations zero: {returned_ok}"
    )
})


# T02: EMPTY SCHEMA

empty_input = pd.DataFrame(columns=REQUIRED_COLUMNS)

try:
    empty_clean, empty_log, empty_quarantine = clean_retail_data(
        empty_input
    )

    t02_pass = (
        len(empty_clean) == 0
        and len(empty_log) == 0
        and len(empty_quarantine) == 0
        and list(empty_clean.columns) == CLEAN_COLUMNS
    )

    observed = (
        f"Clean: {len(empty_clean)}, "
        f"Log: {len(empty_log)}, "
        f"Quarantine: {len(empty_quarantine)}"
    )

except Exception as e:
    t02_pass = False
    observed = str(e)

validation_results.append({
    "test_id": "T02",
    "test_case": "Empty schema",
    "expected": "Zero output rows with correct clean schema",
    "observed": observed,
    "pass_fail": "PASS" if t02_pass else "FAIL",
    "evidence": "Executed cleaning function using empty dataframe"
})


# T03: SYNTHETIC CONSTRAINT VIOLATIONS

synthetic = pd.DataFrame([
    ["SYN-001", "invalid-date", "North", "Home", 2, 10, 5, 0],
    ["SYN-002", "2026-06-01", "South", "Office", 1, None, 3, 0]
], columns=REQUIRED_COLUMNS)

syn_clean, syn_log, syn_quarantine = clean_retail_data(
    synthetic
)

invalid_date_detected = (
    syn_log["reason"].str.contains("Invalid date").sum()
)

missing_price_detected = (
    syn_log["reason"].str.contains("Missing unit_price").sum()
)

t03_pass = (
    len(syn_clean) == 0
    and len(syn_quarantine) == 2
    and len(syn_log) == 2
    and invalid_date_detected == 1
    and missing_price_detected == 1
)

validation_results.append({
    "test_id": "T03",
    "test_case": "Synthetic constraint violations",
    "expected": "Invalid date and missing unit_price rows quarantined",
    "observed": (
        f"{len(syn_quarantine)} quarantined, "
        f"{len(syn_clean)} clean"
    ),
    "pass_fail": "PASS" if t03_pass else "FAIL",
    "evidence": (
        f"Invalid dates detected: {invalid_date_detected}; "
        f"missing prices detected: {missing_price_detected}"
    )
})


# Create validation dataframe
validation = pd.DataFrame(validation_results)

display(validation)


# CELL 7: EXPORT FOUR CSV FILES

clean.to_csv(
    "retail-sales-clean.csv",
    index=False
)

quality_log.to_csv(
    "data-quality-log.csv",
    index=False
)

quarantined.to_csv(
    "retail-sales-quarantined.csv",
    index=False
)

validation.to_csv(
    "validation-results.csv",
    index=False
)

print("All four CSV files generated successfully!")


# CELL 8: VERIFY OUTPUT FILES

print("\nOUTPUT VERIFICATION")
print("-------------------")

for filename in [
    "retail-sales-clean.csv",
    "data-quality-log.csv",
    "retail-sales-quarantined.csv",
    "validation-results.csv"
]:

    df = pd.read_csv(filename)

    print(f"{filename}: {len(df)} records")


# CELL 9: CREATE ZIP PACKAGE

output_files = [
    "retail-sales-clean.csv",
    "data-quality-log.csv",
    "retail-sales-quarantined.csv",
    "validation-results.csv"
]

with zipfile.ZipFile(
    "retail-sales-cleaning-results.zip",
    "w",
    zipfile.ZIP_DEFLATED
) as zip_file:

    for filename in output_files:
        zip_file.write(filename)

print("\nZIP package created successfully!")


# CELL 10: DOWNLOAD ALL RESULTS

files.download("retail-sales-cleaning-results.zip")