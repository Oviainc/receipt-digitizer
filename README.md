![Receipt Digitizer](docs/banner.svg)

# Receipt Digitizer — Reçus Numérisés

A photo of a paper receipt from **any store** goes in; a structured,
accountant-ready record comes out.

```
store · date · items · subtotal · GST/TPS · QST/TVQ · HST · total · payment · category
```

- EN and FR receipts, comma or point decimals
- Canadian tax labels handled natively (TPS/GST, TVQ/QST, HST/TVH)
- Local only: OCR runs on the machine (Tesseract), nothing is uploaded
- Fields a receipt does not show stay empty — never invented

## Run it

```bash
# from receipt photos (needs tesseract-ocr + tesseract-ocr-fra installed)
python -m receipt_digitizer receipt1.jpg receipt2.jpg --out ledger.csv --json

# from pre-OCR'd text
python -m receipt_digitizer --text-file samples/receipt-fr.txt --out ledger.csv
```

Output: a CSV ledger (date, store, category, items count, subtotal,
per-tax columns, total, payment, source file) and, with `--json`, the
full records including item lines.

## Layout

- `receipt_digitizer/parse.py` — receipt text → structured record (pure stdlib, tested)
- `receipt_digitizer/ocr.py` — Tesseract wrapper, the only external dependency
- `receipt_digitizer/cli.py` — command-line entry
- `samples/` — worked examples in FR and EN
- `tests/` — parser tests

## Status

Prototype v0.1. Accuracy on crumpled or faded thermal receipts is being
measured on real receipts; treat the CSV as a draft for review, not a
final ledger. Part of the OVIA records-and-document-automation line:
the free tool is the front door, the managed service is the upgrade.

Licensed under the Apache License 2.0.
