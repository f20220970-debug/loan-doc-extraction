"""Source grounding: a field survives only if its quote is in the document
and its value can be read back out of that quote."""
import re
from datetime import date, datetime

DATE_FORMATS = ["%d/%m/%Y", "%d-%m-%Y", "%d-%b-%Y", "%d %B %Y", "%Y-%m-%d", "%B %Y", "%b-%Y", "%m/%Y"]


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def quote_in_document(quote: str, document: str) -> bool:
    return bool(quote) and squash(quote) in squash(document)


def numbers_in(text: str) -> set[int]:
    found = set()
    for m in re.finditer(r"\d[\d,]*(?:\.\d+)?", text):
        raw = m.group(0).replace(",", "")
        try:
            found.add(int(float(raw)))
        except ValueError:
            pass
    return found


def dates_in(text: str) -> set[date]:
    found = set()
    for fmt in DATE_FORMATS:
        pattern = (fmt.replace("%d", r"\d{2}").replace("%m", r"\d{2}").replace("%Y", r"\d{4}")
                   .replace("%b", r"[A-Za-z]{3}").replace("%B", r"[A-Za-z]+"))
        for m in re.finditer(pattern, text):
            try:
                found.add(datetime.strptime(m.group(0), fmt).date())
            except ValueError:
                pass
    return found


def value_supported(value, quote: str) -> bool:
    """True if the extracted value can be read from the quote itself."""
    if value is None:
        return True
    if isinstance(value, int):
        return value in numbers_in(quote)
    if isinstance(value, date):
        return value in dates_in(quote)
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}", value):
        y, m = map(int, value.split("-"))
        return any(d.year == y and d.month == m for d in dates_in(quote))
    return squash(str(value)) in squash(quote)


def check(value, quote: str, document: str) -> tuple[bool, str]:
    if value is None:
        return True, "empty"
    if not quote_in_document(quote, document):
        return False, "quote not found in document"
    if not value_supported(value, quote):
        return False, "value not supported by quote"
    return True, "grounded"
