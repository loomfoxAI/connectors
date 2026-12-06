#!/usr/bin/env python3
"""Write dist/index.json from checked fields only. Refuses to build if any check fails."""
import hashlib
import json
import sys

from connector import ROOT, load_all


def main() -> int:
    errors: list[str] = []
    entries = load_all(errors)
    if errors:
        for e in errors:
            print(f"error: {e}")
        return 1
    for c in entries:
        body = json.dumps(c, sort_keys=True, separators=(",", ":"))
        c["sha256"] = hashlib.sha256(body.encode()).hexdigest()
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    (out / "index.json").write_text(json.dumps({"schema": 1, "connectors": entries}, indent=2, sort_keys=True) + "\n")
    print(f"wrote dist/index.json with {len(entries)} connectors")
    return 0


if __name__ == "__main__":
    sys.exit(main())
