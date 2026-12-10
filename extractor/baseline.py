"""Regex baseline: one pattern per field, tuned on the most common label.

It is meant to be a fair, simple reference point, not a strawman: each
pattern matches the label used by the most common template.
"""
import re
from datetime import datetime

from .grounding import dates_in

AMOUNT = r"(?:Rs\.?|INR|₹)?\s*([\d,]+)(?:\.\d+)?"

PATTERNS = {
    "salary_slip": {
        "employee_name": r"Employee Name:\s*(.+)",
        "basic": r"Basic Salary\s+" + AMOUNT,
        "hra": r"House Rent Allowance\s+" + AMOUNT,
        "gross_pay": r"Gross Earnings:\s*" + AMOUNT,
        "pf_deduction": r"Provident Fund\s+" + AMOUNT,
        "tds": r"TDS\s+" + AMOUNT,
        "net_pay": r"Net Pay:\s*" + AMOUNT,
    },
    "bank_statement": {
        "account_holder": r"Account Holder:\s*(.+)",
        "account_number": r"Account No:\s*(\d+)",
        "ifsc": r"IFSC:\s*([A-Z]{4}0[A-Z0-9]{6})",
        "opening_balance": r"Opening Balance:\s*" + AMOUNT,
        "closing_balance": r"Closing Balance:\s*" + AMOUNT,
    },
    "kyc": {
        "full_name": r"Name of Applicant:\s*(.+)",
        "father_name": r"Father's / Spouse Name:\s*(.+)",
        "pan": r"PAN:\s*([A-Z]{5}\d{4}[A-Z])",
        "address": r"Permanent Address:\s*(.+)",
        "date_of_birth": r"Date of Birth:\s*(\d{2}/\d{2}/\d{4})",
    },
}


def extract(doc_type: str, text: str) -> dict:
    out = {}
    for name, pattern in PATTERNS[doc_type].items():
        m = re.search(pattern, text)
        if not m:
            continue
        val = m.group(1).strip()
        if pattern.endswith(AMOUNT):
            out[name] = int(val.replace(",", ""))
        elif name == "date_of_birth":
            out[name] = datetime.strptime(val, "%d/%m/%Y").date().isoformat()
        else:
            out[name] = val
    if doc_type == "salary_slip":
        m = re.search(r"Payslip for the month of (.+)", text)
        if m:
            ds = dates_in(m.group(1))
            if ds:
                d = ds.pop()
                out["pay_month"] = f"{d.year}-{d.month:02d}"
        first = text.strip().splitlines()[0]
        out["employer"] = first.title().replace("Pvt", "Pvt").replace("Llp", "LLP")
    if doc_type == "bank_statement":
        out["bank_name"] = text.strip().splitlines()[0].title()
        m = re.search(r"Period:\s*(.+?) to (.+)", text)
        if m:
            for key, part in (("period_start", m.group(1)), ("period_end", m.group(2))):
                ds = dates_in(part)
                if ds:
                    out[key] = ds.pop().isoformat()
    return out
