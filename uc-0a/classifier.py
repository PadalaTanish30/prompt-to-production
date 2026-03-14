"""
UC-0A — Complaint Classifier
Classifies civic complaints by category, priority, reason, and ambiguity flag.

Classification Schema:
  Categories: Pothole, Flooding, Streetlight, Waste, Noise, Road Damage,
              Heritage Damage, Heat Hazard, Drain Blockage, Other
  Priority:   Urgent (if severity keywords found), Standard, Low
  Reason:     One sentence citing specific words from the description
  Flag:       NEEDS_REVIEW if genuinely ambiguous, else blank
"""

import argparse
import csv
import re


# ────────────────────────────────────────────────────────────
# CONFIGURATION — matches the enforcement rules in agents.md
# ────────────────────────────────────────────────────────────

ALLOWED_CATEGORIES = [
    "Pothole", "Flooding", "Streetlight", "Waste", "Noise",
    "Road Damage", "Heritage Damage", "Heat Hazard", "Drain Blockage", "Other"
]

# Severity keywords → if ANY of these appear, priority = Urgent
SEVERITY_KEYWORDS = [
    "injury", "child", "school", "hospital", "ambulance",
    "fire", "hazard", "fell", "collapse"
]

# Keyword → category mapping.
# Each category has a list of keyword patterns (checked case-insensitively).
# Order matters: more specific categories are checked first.
CATEGORY_KEYWORDS = {
    "Heritage Damage": [
        "heritage", "monument", "historical", "ancient", "archaeological",
        "protected structure", "old city", "charminar", "tourist"
    ],
    "Heat Hazard": [
        "heat", "heatwave", "sunstroke", "hot surface", "burning pavement",
        "thermal", "temperature"
    ],
    "Drain Blockage": [
        "drain blocked", "drain blockage", "blocked drain", "clogged drain",
        "drain clog", "stormwater drain", "drainage", "mosquito breeding",
        "dengue", "nala", "main drain"
    ],
    "Flooding": [
        "flood", "flooded", "waterlog", "water-log", "submerged",
        "inundated", "water level", "rainwater", "underpass flood"
    ],
    "Road Damage": [
        "road collapse", "road damage", "road cave", "road crack",
        "road surface damage", "collapsed", "cave.?in",
        "crater.*road", "road.*crater"
    ],
    "Pothole": [
        "pothole", "pot hole", "wheel.*stuck", "motorcycle.*wheel"
    ],
    "Streetlight": [
        "streetlight", "street light", "lamp post", "lamppost",
        "dark street", "no light", "lighting", "led light"
    ],
    "Waste": [
        "waste", "garbage", "trash", "rubbish", "litter", "dump",
        "debris", "refuse", "not cleared", "overflow.*waste",
        "waste.*overflow"
    ],
    "Noise": [
        "noise", "loud", "drilling", "honking", "construction noise",
        "engines on", "idling", "sound pollution", "decibel"
    ],
}


def classify_complaint(row: dict) -> dict:
    """
    Classify a single complaint row.

    Args:
        row: A dictionary with at least a 'complaint_id' and 'description' key.

    Returns:
        dict with keys: complaint_id, category, priority, reason, flag
    """
    complaint_id = row.get("complaint_id", "UNKNOWN")
    description = row.get("description", "")

    # ── Handle missing / empty description ──
    if not description or not description.strip():
        return {
            "complaint_id": complaint_id,
            "category": "Other",
            "priority": "Low",
            "reason": "Invalid input row — missing or empty description.",
            "flag": "NEEDS_REVIEW"
        }

    desc_lower = description.lower()

    # ── Step 1: Determine category ──
    matched_categories = []   # list of (category_name, matched_keyword)

    for category, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if re.search(kw, desc_lower):
                matched_categories.append((category, kw))
                break  # one match per category is enough

    # Decide final category
    if len(matched_categories) == 0:
        category = "Other"
        flag = "NEEDS_REVIEW"
        category_keyword = "no matching keywords"
    elif len(matched_categories) == 1:
        category = matched_categories[0][0]
        flag = ""
        category_keyword = matched_categories[0][1]
    else:
        # Multiple categories matched — pick the first (highest priority) one,
        # but flag as NEEDS_REVIEW since it's ambiguous.
        # If one of them is a more "specific" match, use that.
        # For now, use the first match (our keyword order is deliberate).
        category = matched_categories[0][0]
        flag = "NEEDS_REVIEW"
        category_keyword = matched_categories[0][1]

    # ── Step 2: Determine priority ──
    found_severity = []
    for kw in SEVERITY_KEYWORDS:
        # Use word-start boundary + stem match so 'hospitalised' matches 'hospital'
        if re.search(r'\b' + kw, desc_lower):
            found_severity.append(kw)

    if found_severity:
        priority = "Urgent"
    elif any(word in desc_lower for word in ["risk", "dangerous", "emergency", "critical", "severe", "lives"]):
        priority = "Standard"
    else:
        priority = "Standard"

    # ── Step 3: Build reason ──
    if found_severity:
        severity_part = f"severity keywords [{', '.join(found_severity)}] found"
    else:
        severity_part = "no severity keywords found"

    reason = (
        f"Classified as {category} because description mentions '{category_keyword}'; "
        f"priority {priority} — {severity_part}."
    )

    return {
        "complaint_id": complaint_id,
        "category": category,
        "priority": priority,
        "reason": reason,
        "flag": flag
    }


def batch_classify(input_path: str, output_path: str):
    """
    Read input CSV, classify each row, write results CSV.

    - Handles malformed rows without crashing.
    - Always produces output, even if some rows fail.
    """
    results = []

    # Read input
    with open(input_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    print(f"Read {len(rows)} complaint(s) from {input_path}")

    # Classify each row
    for i, row in enumerate(rows, start=1):
        try:
            result = classify_complaint(row)
            results.append(result)
            print(f"  [{i}/{len(rows)}] {result['complaint_id']}: "
                  f"{result['category']} / {result['priority']}"
                  f"{' [NEEDS_REVIEW]' if result['flag'] else ''}")
        except Exception as e:
            # Never crash — write a fallback row
            print(f"  [{i}/{len(rows)}] ERROR classifying row: {e}")
            results.append({
                "complaint_id": row.get("complaint_id", f"ROW_{i}"),
                "category": "Other",
                "priority": "Low",
                "reason": f"Classification failed: {e}",
                "flag": "NEEDS_REVIEW"
            })

    # Write output
    fieldnames = ["complaint_id", "category", "priority", "reason", "flag"]
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"\nResults written to {output_path} ({len(results)} rows)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="UC-0A Complaint Classifier")
    parser.add_argument("--input",  required=True, help="Path to test_[city].csv")
    parser.add_argument("--output", required=True, help="Path to write results CSV")
    args = parser.parse_args()
    batch_classify(args.input, args.output)
    print("Done.")
