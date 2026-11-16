"""OCR wrapper — the only external dependency, and it is optional.

Uses the local Tesseract binary when present (languages eng+fra by
default). When Tesseract is missing, raises a clear error instead of
pretending a photo was read. The parser (parse.py) works on text from
any source, so another OCR engine can be swapped in here alone.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def ocr_image(path: Path, languages: str = "eng+fra") -> str:
    binary = shutil.which("tesseract")
    if binary is None:
        raise RuntimeError(
            "tesseract is not installed on this machine — install it "
            "(apt install tesseract-ocr tesseract-ocr-fra) or feed the "
            "parser text with --text-file instead.")
    result = subprocess.run(
        [binary, str(path), "stdout", "-l", languages, "--psm", "6"],
        capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        raise RuntimeError(f"tesseract failed on {path}: {result.stderr.strip()}")
    return result.stdout
