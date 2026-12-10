"""Target fields for each document type: 22 fields across 3 types."""
from datetime import date
import re

from pydantic import BaseModel, field_validator

PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
IFSC_RE = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$")


class SalarySlip(BaseModel):
    employee_name: str | None = None
    employer: str | None = None
    pay_month: str | None = None          # YYYY-MM
    basic: int | None = None
    hra: int | None = None
    gross_pay: int | None = None
    pf_deduction: int | None = None
    tds: int | None = None
    net_pay: int | None = None

    @field_validator("pay_month")
    @classmethod
    def month_format(cls, v):
        if v is not None and not re.fullmatch(r"\d{4}-\d{2}", v):
            raise ValueError("pay_month must be YYYY-MM")
        return v


class BankStatement(BaseModel):
    account_holder: str | None = None
    bank_name: str | None = None
    account_number: str | None = None
    ifsc: str | None = None
    period_start: date | None = None
    period_end: date | None = None
    opening_balance: int | None = None
    closing_balance: int | None = None

    @field_validator("ifsc")
    @classmethod
    def ifsc_format(cls, v):
        if v is not None and not IFSC_RE.match(v):
            raise ValueError("invalid IFSC")
        return v


class KYCForm(BaseModel):
    full_name: str | None = None
    father_name: str | None = None
    date_of_birth: date | None = None
    pan: str | None = None
    address: str | None = None

    @field_validator("pan")
    @classmethod
    def pan_format(cls, v):
        if v is not None and not PAN_RE.match(v):
            raise ValueError("invalid PAN")
        return v


SCHEMAS = {"salary_slip": SalarySlip, "bank_statement": BankStatement, "kyc": KYCForm}
FIELD_COUNT = sum(len(m.model_fields) for m in SCHEMAS.values())
