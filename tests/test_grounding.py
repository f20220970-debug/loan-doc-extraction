from datetime import date

from extractor.grounding import check, dates_in, numbers_in

DOC = """KESTREL SOFTWORKS PVT LTD
Payslip for the month of Mar-2025
Name: Meera Nair
  Basic                       INR 42000.00
Net Salary: Rs. 51,370
Date of Birth: 14 August 1991"""


def test_numbers_handle_commas_and_decimals():
    assert numbers_in("INR 42000.00 and Rs. 51,370") == {42000, 51370}


def test_dates_in_several_formats():
    assert date(1991, 8, 14) in dates_in("14 August 1991")
    assert date(2025, 2, 3) in dates_in("03/02/2025")


def test_grounded_value_is_kept():
    assert check(51370, "Net Salary: Rs. 51,370", DOC) == (True, "grounded")


def test_invented_quote_is_rejected():
    ok, reason = check(51370, "Net Pay: 51,370", DOC)
    assert not ok and reason == "quote not found in document"


def test_value_that_differs_from_quote_is_rejected():
    ok, reason = check(53170, "Net Salary: Rs. 51,370", DOC)
    assert not ok and reason == "value not supported by quote"


def test_month_value_checked_against_quote():
    assert check("2025-03", "Payslip for the month of Mar-2025", DOC)[0]
    assert not check("2025-04", "Payslip for the month of Mar-2025", DOC)[0]
