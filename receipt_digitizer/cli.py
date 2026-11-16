"""CLI: receipt photos or OCR text in, structured records out.

    python -m receipt_digitizer photo1.jpg photo2.jpg --out ledger.csv
    python -m receipt_digitizer --text-file ocr.txt --json

Outputs: one CSV ledger (accountant-ready columns) and, with --json,
the full records including item lines. Local only — nothing is sent
anywhere.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import asdict
from pathlib import Path

from .ocr import ocr_image
from .parse import Receipt, parse_receipt

CSV_FIELDS = ["date", "store", "category", "items_count", "subtotal",
              "gst_tps", "qst_tvq", "hst_tvh", "tax_other", "total",
              "payment", "source"]


def digitize(paths: list[Path], text_files: list[Path]) -> list[tuple[Receipt, str]]:
    out = []
    for path in paths:
        out.append((parse_receipt(ocr_image(path)), path.name))
    for path in text_files:
        out.append((parse_receipt(path.read_text(encoding="utf-8")), path.name))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="receipt_digitizer")
    ap.add_argument("images", nargs="*", help="receipt photo files")
    ap.add_argument("--text-file", action="append", default=[],
                    help="pre-OCR'd text file (repeatable)")
    ap.add_argument("--out", default="receipts.csv", help="CSV ledger path")
    ap.add_argument("--json", action="store_true", help="also write <out>.json")
    args = ap.parse_args(argv)

    records = digitize([Path(p) for p in args.images],
                       [Path(p) for p in args.text_file])
    if not records:
        print("nothing to digitize: give image files or --text-file", file=sys.stderr)
        return 2

    out_path = Path(args.out)
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for receipt, source in records:
            row = receipt.to_row()
            row["source"] = source
            writer.writerow(row)
    if args.json:
        payload = [{"source": src, **{k: v for k, v in asdict(r).items()
                                      if k != "raw_text"}}
                   for r, src in records]
        out_path.with_suffix(".json").write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    total = sum(r.total or 0 for r, _ in records)
    print(f"{len(records)} receipt(s) digitized, totals sum ${total:,.2f} -> {out_path}")
    return 0
