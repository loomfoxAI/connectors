#!/usr/bin/env python3
"""Check every connector folder. Exit 1 on any problem. Needs Python 3.11+ (tomllib)."""
import re
import sys
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATEGORIES = {"code", "payments", "email", "design", "chat", "issues", "docs", "calendar", "storage", "data", "other"}
ACCESS = {"read", "write", "draft", "post", "admin"}
AUTH = {"oauth", "api_key", "none"}
ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,39}$")
SEMVER = re.compile(r"^\d+\.\d+\.\d+([-+][0-9A-Za-z.-]+)?$")
ENV = re.compile(r"^[A-Z][A-Z0-9_]{1,63}$")
SVG_TAGS = {"svg", "title", "desc", "path", "g", "circle", "rect", "ellipse", "polygon", "polyline", "line", "defs", "linearGradient", "radialGradient", "stop", "clipPath"}
MAX_SVG_BYTES = 16 * 1024


def check_svg(path: Path, errors: list[str]) -> None:
    raw = path.read_bytes()
    if len(raw) > MAX_SVG_BYTES:
        errors.append(f"{path}: larger than {MAX_SVG_BYTES} bytes")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        errors.append(f"{path}: not valid XML ({e})")
        return
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag not in SVG_TAGS:
            errors.append(f"{path}: <{tag}> is not allowed")
        for key, value in el.attrib.items():
            name = key.split("}")[-1].lower()
            if name.startswith("on") or name in {"href", "style"}:
                errors.append(f"{path}: attribute {name} is not allowed")
            if "url(" in value and not value.strip().startswith("url(#"):
                errors.append(f"{path}: external url() is not allowed")


def check(folder: Path, errors: list[str]) -> dict | None:
    cid = folder.name
    toml_path, logo = folder / "connector.toml", folder / "logo.svg"
    extra = {p.name for p in folder.iterdir()} - {"connector.toml", "logo.svg"}
    if extra:
        errors.append(f"{folder}: unexpected files {sorted(extra)}")
    if not toml_path.is_file() or not logo.is_file():
        errors.append(f"{folder}: needs connector.toml and logo.svg")
        return None
    try:
        c = tomllib.loads(toml_path.read_text())
    except tomllib.TOMLDecodeError as e:
        errors.append(f"{toml_path}: {e}")
        return None
    err = lambda msg: errors.append(f"{toml_path}: {msg}")
    if not ID.match(cid) or c.get("id") != cid:
        err("id must equal the folder name (lowercase letters, digits, dashes)")
    for key in ("name", "description", "homepage"):
        if not isinstance(c.get(key), str) or not c[key].strip():
            err(f"{key} is required")
    if len(c.get("description", "")) > 80:
        err("description must be 80 characters or fewer")
    if not str(c.get("homepage", "")).startswith("https://"):
        err("homepage must be https")
    if c.get("category") not in CATEGORIES:
        err(f"category must be one of {sorted(CATEGORIES)}")
    if not re.match(r"^#[0-9A-Fa-f]{6}$", str(c.get("brand_color", ""))):
        err("brand_color must be #RRGGBB")
    if c.get("publisher") not in {"vendor", "community"}:
        err("publisher must be vendor or community")
    if c.get("status") not in {"verified", "community"}:
        err("status must be verified or community")
    access = c.get("access")
    if not isinstance(access, list) or not access or not set(access) <= ACCESS:
        err(f"access must be a non-empty list from {sorted(ACCESS)}")
    server = c.get("server")
    if not isinstance(server, dict):
        err("[server] is required")
        return c
    if server.get("transport") == "http":
        if not str(server.get("url", "")).startswith("https://"):
            err("server.url must be https")
        if server.get("auth") not in AUTH:
            err(f"server.auth must be one of {sorted(AUTH)}")
    elif server.get("transport") != "stdio":
        err("server.transport must be http or stdio")
    for local in [server] if server.get("transport") == "stdio" else [server.get("local")] if "local" in server else []:
        if not isinstance(local, dict) or local.get("transport") != "stdio" or local.get("runner") not in {"npx", "uvx"}:
            err("a stdio server needs transport = \"stdio\" and runner npx or uvx")
            continue
        if not isinstance(local.get("package"), str) or not local["package"]:
            err("stdio server needs package")
        if not SEMVER.match(str(local.get("version", ""))):
            err("stdio server version must be pinned (x.y.z), never latest or a range")
        if not all(isinstance(a, str) for a in local.get("args", [])):
            err("args must be strings")
        if not all(isinstance(s, str) and ENV.match(s) for s in local.get("secrets", [])):
            err("secrets must be ENV_VAR names")
    check_svg(logo, errors)
    return c


def main() -> int:
    errors: list[str] = []
    folders = sorted(p for p in (ROOT / "connectors").iterdir() if p.is_dir())
    for folder in folders:
        check(folder, errors)
    for e in errors:
        print(f"error: {e}")
    print(f"{len(folders)} connectors, {len(errors)} problems")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
