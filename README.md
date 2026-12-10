# Loan document extraction agent

Pulls 22 fields out of salary slips, bank statements and KYC forms and returns schema-validated JSON. Every field must come with a quote from the document. If the quote is not in the document, or the value cannot be read back out of the quote, the field is dropped. A hallucinated number fails that check instead of reaching the output.

## Pipeline

1. `extractor/pdf.py` reads the PDF text with PyMuPDF.
2. `extractor/llm_extractor.py` asks the model for `{"field": {"value": ..., "quote": ...}}` for every field of that document type.
3. Each value is coerced through the Pydantic schema in `extractor/schemas.py`. PAN, IFSC and pay-month formats are checked here.
4. `extractor/grounding.py` keeps a field only if:
   - the quote appears in the document (whitespace and case ignored), and
   - the typed value can be parsed back out of the quote. Amounts handle `Rs. 51,370`, `INR 51370.00` and `51,370/-`. Dates handle six formats.
5. Rejected fields are returned with a reason, so a reviewer can see what was dropped and why.

## Fields

| Document | Fields |
|---|---|
| Salary slip | employee_name, employer, pay_month, basic, hra, gross_pay, pf_deduction, tds, net_pay |
| Bank statement | account_holder, bank_name, account_number, ifsc, period_start, period_end, opening_balance, closing_balance |
| KYC form | full_name, father_name, date_of_birth, pan, address |

## Data

`data/generate.py` writes 60 synthetic PDFs, 20 of each type, with gold labels in `data/docs/labels.jsonl`. Layouts vary on purpose: label wording ("Net Pay", "Net Salary", "Take Home"), field order, amount formats and date formats all change. All names and IDs are fake.

## Evaluation

Field-level precision, recall and F1 against the gold labels, with a per-field breakdown.

```bash
pip install -r requirements.txt
python data/generate.py
python -m eval.run_eval --baseline-only
OPENAI_API_KEY=... python -m eval.run_eval
```

The regex baseline in `extractor/baseline.py` has one pattern per field, written for the most common label. On the 60 documents it scores:

| Extractor | Precision | Recall | F1 |
|---|---|---|---|
| Regex baseline | 0.976 | 0.655 | 0.784 |

The baseline is almost always right when it fires. It misses every label variant it was not written for, which is where the LLM extractor earns its place. Its weakest fields are employee_name, account_number and net_pay.

LLM runs write per-field scores and every rejected field to `eval/results/`.

## Tests

```bash
pytest -q
```

13 tests cover the grounding rules, schema rejection, the extractor with a fake client, scoring, and the generated data.
