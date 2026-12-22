"""Revision E checker name. Current books are Revision F.

Run the Revision F check:
    python -B _dev/docs_pdf/verify_rev_f_claims.py
"""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGET = HERE / "verify_rev_f_claims.py"


def main() -> int:
    print("Revision F claims are checked by docs_pdf/verify_rev_f_claims.py")
    sys.argv = [str(TARGET), *sys.argv[1:]]
    runpy.run_path(str(TARGET), run_name="__main__")
    return 0


if __name__ == "__main__":
    sys.exit(main())
