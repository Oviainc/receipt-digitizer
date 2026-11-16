import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from receipt_digitizer.parse import parse_receipt

FR = Path(__file__).resolve().parent.parent / "samples" / "receipt-fr.txt"
EN = Path(__file__).resolve().parent.parent / "samples" / "receipt-en.txt"


def test_french_receipt_tps_tvq_comma_decimals():
    r = parse_receipt(FR.read_text(encoding="utf-8"))
    assert r.store.startswith("QUINCAILLERIE")
    assert r.date == "2026-11-10"
    assert r.subtotal == 21.47 and r.gst == 1.07 and r.qst == 2.14
    assert r.total == 24.68 and r.payment == "interac"
    assert r.category == "materials"
    assert len(r.items) == 2 and r.items[0]["amount"] == 12.48


def test_english_receipt_hst_point_decimals():
    r = parse_receipt(EN.read_text(encoding="utf-8"))
    assert r.date == "2026-11-12"
    assert r.hst == 8.90 and r.total == 77.32 and r.payment == "visa"
    assert r.category == "fuel"


def test_missing_fields_stay_none_never_invented():
    r = parse_receipt("SOME STORE\nMYSTERY ITEM 5.00\n")
    assert r.total is None and r.gst is None and r.date is None
    assert r.items == [{"label": "MYSTERY ITEM", "amount": 5.00}]


def test_row_shape_for_csv():
    row = parse_receipt(FR.read_text(encoding="utf-8")).to_row()
    assert row["gst_tps"] == 1.07 and row["qst_tvq"] == 2.14
    assert row["items_count"] == 2
