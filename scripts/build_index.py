#!/usr/bin/env python3
"""Write dist/index.json: every connector, its logo inline, and a sha256 per entry."""
import hashlib
import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    entries = []
    for folder in sorted(p for p in (ROOT / "connectors").iterdir() if p.is_dir()):
        c = tomllib.loads((folder / "connector.toml").read_text())
        c["logo_svg"] = (folder / "logo.svg").read_text().strip()
        body = json.dumps(c, sort_keys=True, separators=(",", ":"))
        c["sha256"] = hashlib.sha256(body.encode()).hexdigest()
        entries.append(c)
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    index = {"schema": 1, "connectors": entries}
    (out / "index.json").write_text(json.dumps(index, indent=2, sort_keys=True) + "\n")
    print(f"wrote dist/index.json with {len(entries)} connectors")


if __name__ == "__main__":
    main()
