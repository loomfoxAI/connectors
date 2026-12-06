#!/usr/bin/env python3
"""Check every connector folder. Exit 1 on any problem."""
import sys

from connector import load_all


def main() -> int:
    errors: list[str] = []
    entries = load_all(errors)
    for e in errors:
        print(f"error: {e}")
    print(f"{len(entries)} connectors ok, {len(errors)} problems")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
