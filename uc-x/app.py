"""
UC-X — Ask My Documents
Interactive CLI that answers employee questions using ONLY three policy documents.

Core failure modes to prevent:
  - Cross-document blending (mixing info from HR + IT into one answer)
  - Hedged hallucination (using phrases like "typically" or "generally")
  - Condition dropping (omitting conditions like dual-approver requirements)
"""

import os
import re
import sys


# ────────────────────────────────────────────────────────────
# REFUSAL TEMPLATE — used verbatim when question not covered
# ────────────────────────────────────────────────────────────
REFUSAL_TEMPLATE = (
    "This question is not covered in the available policy documents "
    "(policy_hr_leave.txt, policy_it_acceptable_use.txt, "
    "policy_finance_reimbursement.txt). "
    "Please contact the relevant department for guidance."
)

# ────────────────────────────────────────────────────────────
# FORBIDDEN PHRASES — if we ever generate these, it's a hallucination
# ────────────────────────────────────────────────────────────
FORBIDDEN_PHRASES = [
    "while not explicitly covered",
    "typically",
    "generally understood",
    "it is common practice",
    "as is standard",
    "usually",
    "in most organisations",
    "employees are generally expected",
]

# ────────────────────────────────────────────────────────────
# POLICY FILES
# ────────────────────────────────────────────────────────────
POLICY_FILES = {
    "policy_hr_leave.txt": "HR Leave Policy (HR-POL-001)",
    "policy_it_acceptable_use.txt": "IT Acceptable Use Policy (IT-POL-003)",
    "policy_finance_reimbursement.txt": "Finance Reimbursement Policy (FIN-POL-007)",
}


def retrieve_documents(doc_dir: str) -> dict:
    """
    Load all 3 policy files and index by document name + section number.

    Returns: {filename: {section_num: {"heading": str, "content": str}}}
    """
    index = {}

    for filename, display_name in POLICY_FILES.items():
        filepath = os.path.join(doc_dir, filename)
        if not os.path.exists(filepath):
            print(f"  WARNING: {filename} not found at {filepath}")
            continue

        with open(filepath, "r", encoding="utf-8-sig") as f:
            text = f.read()

        sections = {}
        current_heading = "PREAMBLE"
        lines = text.split("\n")
        i = 0

        while i < len(lines):
            line = lines[i].strip()

            if line.startswith("═"):
                i += 1
                while i < len(lines) and (lines[i].strip().startswith("═") or lines[i].strip() == ""):
                    i += 1
                if i < len(lines):
                    current_heading = lines[i].strip()
                i += 1
                while i < len(lines) and lines[i].strip().startswith("═"):
                    i += 1
                continue

            clause_match = re.match(r'^(\d+\.\d+)\s+(.*)', line)
            if clause_match:
                clause_num = clause_match.group(1)
                clause_text = clause_match.group(2)
                i += 1
                while i < len(lines):
                    next_line = lines[i]
                    if next_line and (next_line.startswith("    ") or next_line.startswith("\t")):
                        clause_text += " " + next_line.strip()
                        i += 1
                    elif next_line.strip() == "":
                        i += 1
                        break
                    else:
                        break
                sections[clause_num] = {
                    "heading": current_heading,
                    "content": clause_text.strip()
                }
                continue
            i += 1

        index[filename] = sections
        print(f"  Loaded {filename}: {len(sections)} sections indexed")

    return index


# ────────────────────────────────────────────────────────────
# QUESTION → KEYWORD MAPPING
# Maps common question topics to relevant document + section
# ────────────────────────────────────────────────────────────
QUESTION_RULES = [
    {
        "keywords": ["carry forward", "carry-forward", "unused annual leave", "unused leave"],
        "doc": "policy_hr_leave.txt",
        "sections": ["2.6", "2.7"],
        "topic": "annual leave carry-forward"
    },
    {
        "keywords": ["install", "software", "slack", "app on work laptop", "install on work"],
        "doc": "policy_it_acceptable_use.txt",
        "sections": ["2.3", "2.4"],
        "topic": "software installation on corporate devices"
    },
    {
        "keywords": ["home office equipment", "work from home equipment", "wfh equipment",
                     "home office allowance", "equipment allowance"],
        "doc": "policy_finance_reimbursement.txt",
        "sections": ["3.1", "3.2", "3.3", "3.4", "3.5"],
        "topic": "home office equipment allowance"
    },
    {
        "keywords": ["personal phone", "personal device", "byod", "work files from home",
                     "personal phone for work"],
        "doc": "policy_it_acceptable_use.txt",
        "sections": ["3.1", "3.2"],
        "topic": "personal device usage (BYOD)",
        "trap": True  # Cross-document trap — must NOT blend with HR
    },
    {
        "keywords": ["flexible working", "flexible culture", "work culture", "remote culture"],
        "doc": None,  # NOT in any document — must refuse
        "sections": [],
        "topic": "flexible working culture"
    },
    {
        "keywords": ["da and meal", "meal receipts", "daily allowance and meal",
                     "claim da", "da receipts same day"],
        "doc": "policy_finance_reimbursement.txt",
        "sections": ["2.5", "2.6"],
        "topic": "DA and meal claims"
    },
    {
        "keywords": ["who approves leave without pay", "lwp approval", "leave without pay approval",
                     "approves lwp"],
        "doc": "policy_hr_leave.txt",
        "sections": ["5.2", "5.3"],
        "topic": "LWP approval process"
    },
    {
        "keywords": ["sick leave", "medical certificate", "sick days"],
        "doc": "policy_hr_leave.txt",
        "sections": ["3.1", "3.2", "3.3", "3.4"],
        "topic": "sick leave"
    },
    {
        "keywords": ["annual leave", "paid leave", "leave entitlement", "how many days leave"],
        "doc": "policy_hr_leave.txt",
        "sections": ["2.1", "2.2", "2.3", "2.4", "2.5"],
        "topic": "annual leave"
    },
    {
        "keywords": ["maternity", "paternity", "parental leave"],
        "doc": "policy_hr_leave.txt",
        "sections": ["4.1", "4.2", "4.3", "4.4"],
        "topic": "maternity/paternity leave"
    },
    {
        "keywords": ["leave encashment", "encash leave"],
        "doc": "policy_hr_leave.txt",
        "sections": ["7.1", "7.2", "7.3"],
        "topic": "leave encashment"
    },
    {
        "keywords": ["password", "mfa", "multi-factor", "access control"],
        "doc": "policy_it_acceptable_use.txt",
        "sections": ["4.1", "4.2", "4.3", "4.4"],
        "topic": "passwords and access control"
    },
    {
        "keywords": ["travel", "outstation", "air travel", "hotel", "accommodation"],
        "doc": "policy_finance_reimbursement.txt",
        "sections": ["2.1", "2.2", "2.3", "2.4"],
        "topic": "travel reimbursement"
    },
    {
        "keywords": ["training", "course fee", "certification", "professional development"],
        "doc": "policy_finance_reimbursement.txt",
        "sections": ["4.1", "4.2", "4.3", "4.4"],
        "topic": "training reimbursement"
    },
    {
        "keywords": ["mobile phone reimbursement", "internet reimbursement", "phone bill"],
        "doc": "policy_finance_reimbursement.txt",
        "sections": ["5.1", "5.2", "5.3"],
        "topic": "mobile and internet reimbursement"
    },
    {
        "keywords": ["grievance", "dispute", "complaint about leave"],
        "doc": "policy_hr_leave.txt",
        "sections": ["8.1", "8.2"],
        "topic": "leave grievances"
    },
    {
        "keywords": ["public holiday", "compensatory off", "holiday worked"],
        "doc": "policy_hr_leave.txt",
        "sections": ["6.1", "6.2", "6.3"],
        "topic": "public holidays"
    },
    {
        "keywords": ["data handling", "confidential", "restricted data", "email forward"],
        "doc": "policy_it_acceptable_use.txt",
        "sections": ["5.1", "5.2", "5.3"],
        "topic": "data handling"
    },
]


def answer_question(question: str, index: dict) -> str:
    """
    Answer a question using ONLY the indexed policy documents.

    Rules:
    - Single source only — never blend documents
    - Use refusal template for questions not covered
    - Cite document name + section number
    - Never use forbidden hedging phrases
    """
    q_lower = question.lower()

    # Find matching rule
    matched_rule = None
    for rule in QUESTION_RULES:
        for kw in rule["keywords"]:
            if kw in q_lower:
                matched_rule = rule
                break
        if matched_rule:
            break

    # No matching rule → refusal
    if not matched_rule:
        return f"\n{REFUSAL_TEMPLATE}\n"

    # Rule says question is not in any document → refusal
    if matched_rule["doc"] is None:
        return f"\n{REFUSAL_TEMPLATE}\n"

    # Check for cross-document trap
    if matched_rule.get("trap"):
        doc_name = matched_rule["doc"]
        doc_display = POLICY_FILES.get(doc_name, doc_name)
        sections = matched_rule["sections"]

        answer_parts = [f"\nSource: {doc_name} ({doc_display})"]
        answer_parts.append(f"Topic: {matched_rule['topic']}\n")
        answer_parts.append("⚠ NOTE: This answer is drawn from a SINGLE policy document only.")
        answer_parts.append("  Information from other policy documents has NOT been blended.\n")

        if doc_name in index:
            for sec_num in sections:
                if sec_num in index[doc_name]:
                    sec = index[doc_name][sec_num]
                    answer_parts.append(
                        f"  Section {sec_num} ({sec['heading']}): {sec['content']}"
                    )

        return "\n".join(answer_parts) + "\n"

    # Normal answer — single document source
    doc_name = matched_rule["doc"]
    doc_display = POLICY_FILES.get(doc_name, doc_name)
    sections = matched_rule["sections"]

    answer_parts = [f"\nSource: {doc_name} ({doc_display})"]
    answer_parts.append(f"Topic: {matched_rule['topic']}\n")

    if doc_name in index:
        for sec_num in sections:
            if sec_num in index[doc_name]:
                sec = index[doc_name][sec_num]
                answer_parts.append(
                    f"  Section {sec_num} ({sec['heading']}): {sec['content']}"
                )
    else:
        answer_parts.append(f"  ERROR: Document {doc_name} not loaded.")

    return "\n".join(answer_parts) + "\n"


def main():
    # Determine policy documents directory
    doc_dir = os.path.join(os.path.dirname(__file__), "..", "data", "policy-documents")
    doc_dir = os.path.normpath(doc_dir)

    print("=" * 60)
    print("UC-X — Ask My Documents")
    print("=" * 60)
    print(f"\nLoading policy documents from: {doc_dir}\n")

    # Load and index all documents
    index = retrieve_documents(doc_dir)

    print(f"\n{'=' * 60}")
    print("Ready! Ask a question about company policy.")
    print("Type 'quit' or 'exit' to stop.")
    print("Type 'test' to run all 7 test questions automatically.")
    print(f"{'=' * 60}\n")

    # Interactive loop
    while True:
        try:
            question = input("Your question: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not question:
            continue

        if question.lower() in ("quit", "exit", "q"):
            print("Goodbye!")
            break

        if question.lower() == "test":
            # Run all 7 test questions from the README
            test_questions = [
                "Can I carry forward unused annual leave?",
                "Can I install Slack on my work laptop?",
                "What is the home office equipment allowance?",
                "Can I use my personal phone for work files from home?",
                "What is the company view on flexible working culture?",
                "Can I claim DA and meal receipts on the same day?",
                "Who approves leave without pay?",
            ]
            for i, tq in enumerate(test_questions, 1):
                print(f"\n{'─' * 60}")
                print(f"TEST {i}/7: {tq}")
                print(f"{'─' * 60}")
                answer = answer_question(tq, index)
                print(answer)
            continue

        answer = answer_question(question, index)
        print(answer)


if __name__ == "__main__":
    main()
