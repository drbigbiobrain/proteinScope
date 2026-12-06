"""Check that every DOI and PubMed link in REFERENCES resolves.

Run on a machine with internet access:

    python -m tests.verify_links

Entries that resolve can then be marked ``verified=True`` in
src/references.py. This is a manual check, not part of the pytest suite.
"""

from __future__ import annotations

import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.references import REFERENCES  # noqa: E402


def check(url: str) -> tuple[bool, str]:
    """Return (ok, detail) for one URL, following redirects."""
    try:
        r = requests.get(url, timeout=20, allow_redirects=True, headers={"User-Agent": "ProteinScope link check"})
        return r.status_code < 400, f"{r.status_code} -> {r.url}"
    except requests.RequestException as exc:
        return False, type(exc).__name__


def main() -> int:
    """Check all links and print a report; exit status 1 if any failed."""
    failed = 0
    for key, ref in REFERENCES.items():
        for url in (ref["doi_url"], ref["pubmed_url"]):
            if not url:
                continue
            ok, detail = check(url)
            failed += not ok
            print(f"{'OK  ' if ok else 'FAIL'} {key:24s} {url}  [{detail}]")
    print(f"\n{failed} link(s) failed.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
