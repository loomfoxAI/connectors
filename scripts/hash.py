#!/usr/bin/env python3
"""For maintainers: print the sha256 to pin in verified.toml after reviewing a connector."""
import sys

from connector import ROOT, entry_hash, load


def main() -> int:
    errors: list[str] = []
    for cid in sys.argv[1:]:
        c = load(ROOT / "connectors" / cid, errors)
        if c:
            print(f'[{cid}]\nsha256 = "{entry_hash(c)}"')
    for e in errors:
        print(f"error: {e}")
    return 1 if errors or len(sys.argv) < 2 else 0


if __name__ == "__main__":
    sys.exit(main())
