"""Receipt text -> structured record. Pure stdlib, fully testable.

Input is raw OCR text (from ocr.py or any other source). The parser
handles EN and FR receipts, comma or point decimals, and the Canadian
tax labels seen in practice: TPS/GST, TVQ/QST, HST/TVH, plus generic
Tax/Taxe. Anything not found stays None — the record never invents a
number a receipt does not show.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

AMOUNT = r"(-?\d{1,3}(?:[ .]\d{3})*[.,]\d{2}|\d+[.,]\d{2})"

TAX_LABELS = [
    ("gst", re.compile(r"\b(TPS|GST)\b", re.I)),
    ("qst", re.compile(r"\b(TVQ|QST)\b", re.I)),
    ("hst", re.compile(r"\b(HST|TVH)\b", re.I)),
    ("tax", re.compile(r"\b(TAXE?|TAX)\b", re.I)),
]
TOTAL_RE = re.compile(r"\b(TOTAL|MONTANT|AMOUNT DUE|SOLDE)\b", re.I)
SUBTOTAL_RE = re.compile(r"\b(SOUS[- ]TOTAL|SUBTOTAL|SUB TOTAL)\b", re.I)
DATE_RES = [
    re.compile(r"\b(\d{4})[-/](\d{2})[-/](\d{2})\b"),
    re.compile(r"\b(\d{2})[-/](\d{2})[-/](\d{4})\b"),
]
PAYMENT_WORDS = [
    ("visa", re.compile(r"\bVISA\b", re.I)),
    ("mastercard", re.compile(r"\b(MASTERCARD|MC)\b", re.I)),
    ("interac", re.compile(r"\b(INTERAC|DEBIT|DÉBIT)\b", re.I)),
    ("amex", re.compile(r"\b(AMEX|AMERICAN EXPRESS)\b", re.I)),
    ("cash", re.compile(r"\b(CASH|COMPTANT|ESPÈCES|ESPECES)\b", re.I)),
]
CATEGORY_WORDS = [
    ("materials", re.compile(r"\b(QUINCAILLERIE|HARDWARE|LUMBER|BOIS|HOME DEPOT|RONA|CANAC|CANADIAN TIRE)\b", re.I)),
    ("fuel", re.compile(r"\b(ESSENCE|GAZ|GAS|PETRO|SHELL|ESSO|ULTRAMAR|COUCHE-TARD)\b", re.I)),
    ("groceries", re.compile(r"\b(IGA|METRO|MAXI|PROVIGO|SUPER C|LIDL|COSTCO|WALMART)\b", re.I)),
    ("restaurant", re.compile(r"\b(RESTAURANT|CAFÉ|CAFE|BISTRO|BRASSERIE|TIM HORTONS|MCDONALD)\b", re.I)),
    ("pharmacy", re.compile(r"\b(PHARMACIE|PHARMACY|JEAN COUTU|PHARMAPRIX|SHOPPERS)\b", re.I)),
]


def money(text: str) -> float | None:
    m = re.search(AMOUNT, text.replace("\u00a0", " "))
    if not m:
        return None
    raw = m.group(1).replace(" ", "").replace(",", ".")
    try:
        return round(float(raw), 2)
    except ValueError:
        return None


def _labelled_amount(lines: list[str], label_re: re.Pattern) -> float | None:
    for line in lines:
        if label_re.search(line):
            value = money(line)
            if value is not None:
                return value
    return None


@dataclass
class Receipt:
    store: str | None = None
    date: str | None = None
    items: list[dict] = field(default_factory=list)
    subtotal: float | None = None
    gst: float | None = None
    qst: float | None = None
    hst: float | None = None
    tax_other: float | None = None
    total: float | None = None
    payment: str | None = None
    category: str = "uncategorized"
    raw_text: str = ""

    def taxes_total(self) -> float:
        return round(sum(v for v in (self.gst, self.qst, self.hst,
                                     self.tax_other) if v), 2)

    def to_row(self) -> dict:
        return {
            "date": self.date or "", "store": self.store or "",
            "category": self.category,
            "items_count": len(self.items),
            "subtotal": self.subtotal if self.subtotal is not None else "",
            "gst_tps": self.gst if self.gst is not None else "",
            "qst_tvq": self.qst if self.qst is not None else "",
            "hst_tvh": self.hst if self.hst is not None else "",
            "tax_other": self.tax_other if self.tax_other is not None else "",
            "total": self.total if self.total is not None else "",
            "payment": self.payment or "",
        }


def parse_receipt(text: str) -> Receipt:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    r = Receipt(raw_text=text)
    if not lines:
        return r

    r.store = lines[0][:80]

    joined = "\n".join(lines)
    for rx in DATE_RES:
        m = rx.search(joined)
        if m:
            parts = m.groups()
            if len(parts[0]) == 4:
                r.date = f"{parts[0]}-{parts[1]}-{parts[2]}"
            else:
                r.date = f"{parts[2]}-{parts[1]}-{parts[0]}"
            break

    for key, rx in TAX_LABELS:
        value = _labelled_amount(lines, rx)
        if value is not None:
            if key == "gst":
                r.gst = value
            elif key == "qst":
                r.qst = value
            elif key == "hst":
                r.hst = value
            elif r.gst is None and r.qst is None and r.hst is None:
                r.tax_other = value

    r.subtotal = _labelled_amount(lines, SUBTOTAL_RE)
    # TOTAL: take the largest amount on any TOTAL line (change lines etc.)
    totals = [money(ln) for ln in lines if TOTAL_RE.search(ln)]
    totals = [t for t in totals if t is not None]
    if totals:
        r.total = max(totals)

    for name, rx in PAYMENT_WORDS:
        if rx.search(joined):
            r.payment = name
            break

    for name, rx in CATEGORY_WORDS:
        if rx.search(joined):
            r.category = name
            break

    # Items: lines ending in an amount that are not summary lines.
    skip = (TOTAL_RE, SUBTOTAL_RE) + tuple(rx for _, rx in TAX_LABELS)
    for line in lines[1:]:
        if any(rx.search(line) for rx in skip):
            continue
        m = re.search(AMOUNT + r"\s*[A-Z*]?$", line.replace("\u00a0", " "))
        if m:
            label = line[:m.start()].strip(" .:-")
            value = money(m.group(0))
            if label and value is not None and len(label) > 1:
                r.items.append({"label": label[:80], "amount": value})
    return r
