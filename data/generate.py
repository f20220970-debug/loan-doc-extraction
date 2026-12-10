"""Generates 60 synthetic loan documents as PDFs plus gold labels.

Layouts vary on purpose: label wording, field order, amount formats
("Rs. 45,000", "INR 45000.00", "45,000/-") and date formats all change
between documents, which is what breaks template and regex extractors.
All names, numbers and IDs are fake.
"""
import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

import pymupdf as fitz

FIRST = ["Aarav", "Diya", "Kabir", "Meera", "Rohan", "Sana", "Vikram", "Isha", "Arjun", "Neha", "Farhan", "Lakshmi"]
LAST = ["Sharma", "Iyer", "Khan", "Patel", "Reddy", "Gupta", "Nair", "Singh", "Das", "Menon"]
EMPLOYERS = ["Kestrel Softworks Pvt Ltd", "Ganga Textiles Ltd", "Northwind Logistics LLP", "Arcadia Health Services"]
BANKS = [("Bank of Udaipur", "BOUD"), ("Coastal Cooperative Bank", "CCBK"), ("Deccan Federal Bank", "DFBL")]
STREETS = ["MG Road", "Linking Road", "Anna Salai", "Park Street", "Residency Road"]
CITIES = ["Bengaluru 560001", "Mumbai 400050", "Chennai 600002", "Kolkata 700016", "Pune 411001"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def money(rng, v):
    return rng.choice([f"Rs. {v:,}", f"INR {v}.00", f"{v:,}/-", f"Rs{v:,}"])


def dmy(rng, d):
    return rng.choice([d.strftime("%d/%m/%Y"), d.strftime("%d-%b-%Y"), d.strftime("%d %B %Y")])


def name(rng):
    return f"{rng.choice(FIRST)} {rng.choice(LAST)}"


def salary_slip(rng):
    basic = rng.randrange(20_000, 90_000, 500)
    hra = int(basic * 0.4)
    special = rng.randrange(2_000, 20_000, 500)
    gross = basic + hra + special
    pf = int(basic * 0.12)
    tds = int(gross * rng.uniform(0.0, 0.12))
    net = gross - pf - tds
    y, m = rng.choice([2024, 2025]), rng.randint(1, 12)
    gold = {"employee_name": name(rng), "employer": rng.choice(EMPLOYERS), "pay_month": f"{y}-{m:02d}",
            "basic": basic, "hra": hra, "gross_pay": gross, "pf_deduction": pf, "tds": tds, "net_pay": net}
    month_txt = rng.choice([f"{MONTHS[m - 1]} {y}", f"{MONTHS[m - 1][:3]}-{y}", f"{m:02d}/{y}"])
    earnings = [("Basic Salary" if rng.random() < .5 else "Basic", basic), ("House Rent Allowance" if rng.random() < .5 else "HRA", hra),
                ("Special Allowance", special)]
    deductions = [(rng.choice(["Provident Fund", "PF (Employee)", "EPF"]), pf), (rng.choice(["TDS", "Income Tax", "Tax Deducted at Source"]), tds)]
    lines = [gold["employer"].upper(), f"Payslip for the month of {month_txt}", "",
             f"{rng.choice(['Employee Name', 'Name', 'Employee'])}: {gold['employee_name']}",
             f"Employee ID: E{rng.randint(1000, 9999)}", "", "EARNINGS"]
    lines += [f"  {k:<28}{money(rng, v)}" for k, v in earnings]
    lines += [f"  {rng.choice(['Gross Earnings', 'Total Earnings', 'Gross Pay'])}: {money(rng, gross)}", "", "DEDUCTIONS"]
    lines += [f"  {k:<28}{money(rng, v)}" for k, v in deductions]
    lines += ["", f"{rng.choice(['Net Pay', 'Net Salary', 'Take Home'])}: {money(rng, net)}"]
    return gold, lines


def bank_statement(rng):
    bank, code = rng.choice(BANKS)
    start = date(2025, rng.randint(1, 9), 1)
    end = start + timedelta(days=rng.choice([29, 30, 89]))
    opening = rng.randrange(5_000, 400_000, 1)
    gold = {"account_holder": name(rng), "bank_name": bank, "account_number": str(rng.randint(10**10, 10**12 - 1)),
            "ifsc": f"{code}0{rng.randint(100000, 999999)}", "period_start": start.isoformat(),
            "period_end": end.isoformat(), "opening_balance": opening}
    bal = opening
    txns = []
    d = start
    for _ in range(rng.randint(6, 14)):
        d += timedelta(days=rng.randint(1, 6))
        if d > end:
            break
        amt = rng.randrange(200, 60_000)
        credit = rng.random() < 0.35
        bal += amt if credit else -amt
        txns.append(f"  {d.strftime('%d-%m-%Y')}  {rng.choice(['UPI', 'NEFT', 'ATM WDL', 'SALARY CR', 'POS'])}-{rng.randint(10**5, 10**6)}"
                    f"  {'' if credit else amt:>10}  {amt if credit else '':>10}  {bal:>12}")
    gold["closing_balance"] = bal
    lines = [bank.upper(), "Statement of Account", "",
             f"{rng.choice(['Account Holder', 'Customer Name', 'Name'])}: {gold['account_holder']}",
             f"{rng.choice(['Account No', 'A/c Number', 'Account Number'])}: {gold['account_number']}",
             f"IFSC: {gold['ifsc']}", f"Period: {dmy(rng, start)} to {dmy(rng, end)}", "",
             f"{rng.choice(['Opening Balance', 'Balance B/F'])}: {money(rng, opening)}", "",
             "  Date        Narration            Debit       Credit       Balance", *txns, "",
             f"{rng.choice(['Closing Balance', 'Balance C/F'])}: {money(rng, bal)}"]
    return gold, lines


def kyc(rng):
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    full = name(rng)
    pan = "".join(rng.choice(letters) for _ in range(3)) + "P" + full.split()[1][0] + f"{rng.randint(1000, 9999)}" + rng.choice(letters)
    dob = date(1970, 1, 1) + timedelta(days=rng.randint(0, 11000))
    gold = {"full_name": full, "father_name": f"{rng.choice(FIRST)} {full.split()[1]}", "date_of_birth": dob.isoformat(),
            "pan": pan, "address": f"{rng.randint(1, 300)}, {rng.choice(STREETS)}, {rng.choice(CITIES)}"}
    fields = [("Name of Applicant", full), ("Father's / Spouse Name", gold["father_name"]), ("Date of Birth", dmy(rng, dob)),
              ("PAN", pan), ("Permanent Address", gold["address"])]
    rng.shuffle(fields)
    lines = ["KNOW YOUR CUSTOMER (KYC) APPLICATION FORM", "Individual", ""]
    lines += [f"{k}: {v}" for k, v in fields]
    lines += ["", "I hereby declare that the details furnished above are true and correct.", "Signature: ____________"]
    return gold, lines


def write_pdf(lines, path):
    doc = fitz.open()
    page = doc.new_page()
    y = 60
    for line in lines:
        page.insert_text((50, y), line, fontsize=10, fontname="cour")
        y += 14
    doc.save(path)


def main(out_dir="data/docs", n=60, seed=7):
    rng = random.Random(seed)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    makers = [("salary_slip", salary_slip), ("bank_statement", bank_statement), ("kyc", kyc)]
    labels = []
    for i in range(n):
        doc_type, make = makers[i % 3]
        gold, lines = make(rng)
        fname = f"{doc_type}_{i:03d}.pdf"
        write_pdf(lines, out / fname)
        labels.append({"file": fname, "doc_type": doc_type, "fields": gold})
    (out / "labels.jsonl").write_text("\n".join(json.dumps(l) for l in labels) + "\n", encoding="utf-8")
    print(f"wrote {n} documents to {out}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
