"""
UC-0C — Number That Looks Right
Computes MoM/YoY growth rates for ward-level budget spending.

Core failure modes to prevent:
  - Wrong aggregation level (mixing wards or categories)
  - Silent null handling (ignoring missing data)
  - Formula assumption (guessing MoM vs YoY)
"""

import argparse
import csv
import sys


def load_dataset(input_path: str) -> list:
    """
    Read ward_budget.csv, validate columns, report null values.

    Returns list of row dicts with actual_spend converted to float (or None).
    """
    with open(input_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    # Validate required columns
    required = ["period", "ward", "category", "budgeted_amount", "actual_spend", "notes"]
    for col in required:
        if col not in rows[0]:
            print(f"ERROR: Required column '{col}' not found in dataset.")
            sys.exit(1)

    # Convert actual_spend and report nulls
    null_count = 0
    print(f"\nLoaded {len(rows)} rows from {input_path}")
    print("\n--- NULL VALUE REPORT ---")

    for row in rows:
        spend = row["actual_spend"].strip() if row["actual_spend"] else ""
        if spend == "":
            row["actual_spend"] = None
            null_count += 1
            reason = row.get("notes", "No reason given").strip()
            print(f"  NULL: {row['period']} | {row['ward']} | {row['category']}")
            print(f"        Reason: {reason}")
        else:
            row["actual_spend"] = float(spend)

    print(f"\nTotal null actual_spend values: {null_count}")
    print("--- END NULL REPORT ---\n")

    return rows


def compute_growth(rows: list, ward: str, category: str, growth_type: str) -> list:
    """
    Compute MoM or YoY growth for a specific ward + category.

    Rules:
    - Never aggregate across wards or categories
    - Flag null values with reason
    - Show formula in every row
    """
    # Validate growth type
    if growth_type not in ("MoM", "YoY"):
        print(f"ERROR: Invalid growth type '{growth_type}'. Must be 'MoM' or 'YoY'.")
        print("REFUSED: Please specify --growth-type as either 'MoM' or 'YoY'.")
        sys.exit(1)

    # Filter data for the specific ward + category
    filtered = [r for r in rows if r["ward"] == ward and r["category"] == category]

    if not filtered:
        # Check if ward exists
        all_wards = set(r["ward"] for r in rows)
        all_cats = set(r["category"] for r in rows)
        print(f"ERROR: No data found for ward='{ward}', category='{category}'")
        print(f"Available wards: {sorted(all_wards)}")
        print(f"Available categories: {sorted(all_cats)}")
        sys.exit(1)

    # Sort by period
    filtered.sort(key=lambda r: r["period"])

    print(f"Computing {growth_type} growth for:")
    print(f"  Ward:     {ward}")
    print(f"  Category: {category}")
    print(f"  Periods:  {filtered[0]['period']} to {filtered[-1]['period']}")
    print(f"  Rows:     {len(filtered)}\n")

    results = []

    for i, row in enumerate(filtered):
        period = row["period"]
        spend = row["actual_spend"]
        notes = row.get("notes", "").strip()

        result = {
            "period": period,
            "ward": ward,
            "category": category,
            "actual_spend": spend if spend is not None else "NULL",
            "previous_spend": "",
            "formula": "",
            "growth_rate": "",
            "flag": ""
        }

        if i == 0:
            # First period — no previous to compare
            result["formula"] = f"{growth_type} = (current - previous) / previous * 100"
            result["growth_rate"] = "N/A — first period"
            result["flag"] = ""
            if spend is None:
                result["flag"] = f"NULL VALUE: {notes}"
        else:
            prev_row = filtered[i - 1]
            prev_spend = prev_row["actual_spend"]
            result["previous_spend"] = prev_spend if prev_spend is not None else "NULL"

            if spend is None:
                result["formula"] = f"{growth_type} = ({spend} - {prev_spend}) / {prev_spend} * 100"
                result["growth_rate"] = "N/A — null value in current period"
                result["flag"] = f"NULL VALUE: {notes}"
            elif prev_spend is None:
                prev_notes = prev_row.get("notes", "").strip()
                result["formula"] = f"{growth_type} = ({spend} - NULL) / NULL * 100"
                result["growth_rate"] = "N/A — null value in previous period"
                result["flag"] = f"PREV NULL: {prev_notes}"
            elif prev_spend == 0:
                result["formula"] = f"{growth_type} = ({spend} - 0) / 0 * 100"
                result["growth_rate"] = "N/A — division by zero"
                result["flag"] = "DIVISION_BY_ZERO"
            else:
                growth = ((spend - prev_spend) / prev_spend) * 100
                result["formula"] = f"{growth_type} = ({spend} - {prev_spend}) / {prev_spend} * 100"
                result["growth_rate"] = f"{growth:+.1f}%"
                result["flag"] = ""

        results.append(result)

    return results


def main():
    parser = argparse.ArgumentParser(description="UC-0C Budget Growth Calculator")
    parser.add_argument("--input", required=True, help="Path to ward_budget.csv")
    parser.add_argument("--ward", required=True, help="Ward name (exact match)")
    parser.add_argument("--category", required=True, help="Category name (exact match)")
    parser.add_argument("--growth-type", required=True, choices=["MoM", "YoY"],
                        help="Growth type: MoM (month-over-month) or YoY (year-over-year)")
    parser.add_argument("--output", required=True, help="Path to write growth_output.csv")
    args = parser.parse_args()

    # Step 1: Load and validate dataset
    rows = load_dataset(args.input)

    # Step 2: Compute growth
    results = compute_growth(rows, args.ward, args.category, args.growth_type)

    # Step 3: Write output CSV
    fieldnames = ["period", "ward", "category", "actual_spend", "previous_spend",
                  "formula", "growth_rate", "flag"]
    with open(args.output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    # Step 4: Print summary
    print("\n--- GROWTH TABLE ---")
    for r in results:
        flag_str = f" [{r['flag']}]" if r["flag"] else ""
        print(f"  {r['period']}: spend={r['actual_spend']}, "
              f"growth={r['growth_rate']}{flag_str}")

    print(f"\nResults written to: {args.output}")
    print("Done.")


if __name__ == "__main__":
    main()
