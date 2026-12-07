"""Shared loading and checking for connectors. Needs Python 3.11+ (tomllib).

Everything a contributor can edit is checked against strict allowlists, and only
checked fields ever reach the index. Trust labels (publisher, verified) are not
read from contributor files: they come from verified.toml, which only
maintainers may change (see CODEOWNERS).
"""
import hashlib
import json
import re
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATEGORIES = {"code", "payments", "email", "design", "chat", "issues", "docs", "calendar", "storage", "data", "other"}
ACCESS = {"read", "write", "draft", "post", "admin"}
AUTH = {"oauth", "api_key", "none"}
ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,39}$")
SEMVER = re.compile(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$")
ENV = re.compile(r"^[A-Z][A-Z0-9_]{1,63}$")
NPM = re.compile(r"^(@[a-z0-9][a-z0-9._~-]*/)?[a-z0-9][a-z0-9._~-]*$")
PYPI = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9])?$")
ARG = re.compile(r"^(--?[A-Za-z0-9][A-Za-z0-9_-]*(=[A-Za-z0-9_.,:/-]*)?|[A-Za-z0-9_.,:/-]+)$")
# npx/uvx options that would change what gets run if passed through.
RUNNER_FLAGS = {"--package", "-p", "--from", "--with", "--registry", "--index", "--index-url", "--extra-index-url", "--yes", "-y", "--call", "-c"}
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")

TOP_KEYS = {"id", "name", "description", "category", "homepage", "brand_color", "access", "server"}
HTTP_KEYS = {"transport", "url", "auth", "local"}
STDIO_KEYS = {"transport", "runner", "package", "version", "args", "secrets"}

SVG_TAGS = {"svg", "title", "path", "g", "circle", "rect", "ellipse", "polygon", "polyline", "line", "defs", "linearGradient", "radialGradient", "stop", "clipPath"}
SVG_ATTRS = {"viewBox", "role", "width", "height", "d", "fill", "fill-rule", "clip-rule", "fill-opacity", "opacity", "stroke", "stroke-width",
             "cx", "cy", "r", "rx", "ry", "x", "y", "x1", "y1", "x2", "y2", "points", "transform", "id", "offset", "stop-color",
             "stop-opacity", "gradientUnits", "gradientTransform", "clip-path"}
SVG_NS = "http://www.w3.org/2000/svg"
MAX_SVG_BYTES = 16 * 1024
LOCAL_URL = re.compile(r"^url\(#[A-Za-z][A-Za-z0-9_-]*\)$")


def clean_svg(raw: bytes, where: str, errors: list[str]) -> str | None:
    """Return a canonical SVG rebuilt from allowlisted parts only, or None."""
    if len(raw) > MAX_SVG_BYTES:
        errors.append(f"{where}: larger than {MAX_SVG_BYTES} bytes")
        return None
    text = raw.decode("utf-8", errors="replace")
    # No DOCTYPE, ENTITY, CDATA, comments or processing instructions at all.
    if "<!" in text or "<?" in text:
        errors.append(f"{where}: <! and <? are not allowed (no doctype, entities, comments or xml declaration)")
        return None
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        errors.append(f"{where}: not valid XML ({e})")
        return None
    ok = True
    for el in root.iter():
        ns, _, tag = el.tag.rpartition("}")
        if ns and ns.lstrip("{") != SVG_NS or tag not in SVG_TAGS:
            errors.append(f"{where}: <{tag}> is not allowed")
            ok = False
        for key, value in el.attrib.items():
            if "}" in key or key not in SVG_ATTRS:
                errors.append(f"{where}: attribute {key} is not allowed")
                ok = False
            elif "url(" in value.lower() and not LOCAL_URL.match(value.strip()):
                errors.append(f"{where}: only url(#id) is allowed")
                ok = False
        if (el.text or "").strip() and tag != "title":
            errors.append(f"{where}: text inside <{tag}> is not allowed")
            ok = False
    if root.tag != f"{{{SVG_NS}}}svg" or root.get("viewBox") != "0 0 24 24":
        errors.append(f"{where}: root must be <svg xmlns=\"{SVG_NS}\" viewBox=\"0 0 24 24\">")
        ok = False
    if not ok:
        return None
    ET.register_namespace("", SVG_NS)
    return ET.tostring(root, encoding="unicode")


def check_stdio(local: object, where: str, errors: list[str]) -> dict | None:
    err = lambda msg: errors.append(f"{where}: {msg}")
    if not isinstance(local, dict):
        err("a stdio server must be a table")
        return None
    extra = set(local) - STDIO_KEYS
    if extra:
        err(f"unknown keys {sorted(extra)}")
    runner, package = local.get("runner"), local.get("package")
    if local.get("transport") != "stdio" or runner not in {"npx", "uvx"}:
        err('needs transport = "stdio" and runner = "npx" or "uvx"')
        return None
    if not isinstance(package, str) or not (NPM if runner == "npx" else PYPI).match(package):
        err(f"package must be a plain {'npm' if runner == 'npx' else 'PyPI'} name, no versions, paths or URLs")
    if not isinstance(local.get("version"), str) or not SEMVER.match(local["version"]):
        err("version must be pinned (x.y.z), never latest or a range")
    args = local.get("args", [])
    if not isinstance(args, list) or not all(isinstance(a, str) and ARG.match(a) for a in args):
        err("args must be simple flags or values")
    elif any(a.split("=")[0] in RUNNER_FLAGS for a in args):
        err("args may not use runner options like --package or --from")
    secrets = local.get("secrets", [])
    if not isinstance(secrets, list) or not all(isinstance(s, str) and ENV.match(s) for s in secrets):
        err("secrets must be ENV_VAR names")
    return {k: local[k] for k in ("transport", "runner", "package", "version") if k in local} | {"args": args, "secrets": secrets}


def load(folder: Path, errors: list[str]) -> dict | None:
    """Check one connector folder; return only the checked fields, or None."""
    cid = folder.name
    toml_path, logo = folder / "connector.toml", folder / "logo.svg"
    start = len(errors)
    extra_files = {p.name for p in folder.iterdir()} - {"connector.toml", "logo.svg"}
    if extra_files:
        errors.append(f"{folder}: unexpected files {sorted(extra_files)}")
    if not toml_path.is_file() or not logo.is_file() or toml_path.is_symlink() or logo.is_symlink():
        errors.append(f"{folder}: needs connector.toml and logo.svg as plain files")
        return None
    try:
        c = tomllib.loads(toml_path.read_text())
    except tomllib.TOMLDecodeError as e:
        errors.append(f"{toml_path}: {e}")
        return None
    err = lambda msg: errors.append(f"{toml_path}: {msg}")
    extra = set(c) - TOP_KEYS
    if extra:
        err(f"unknown keys {sorted(extra)} (publisher and status are set by maintainers in verified.toml)")
    if not ID.match(cid) or c.get("id") != cid:
        err("id must equal the folder name (lowercase letters, digits, dashes)")
    for key in ("name", "description", "homepage"):
        if not isinstance(c.get(key), str) or not c[key].strip():
            err(f"{key} is required")
    if len(str(c.get("name", ""))) > 40 or len(str(c.get("description", ""))) > 80:
        err("name is 40 characters at most, description 80")
    if not str(c.get("homepage", "")).startswith("https://"):
        err("homepage must be https")
    if c.get("category") not in CATEGORIES:
        err(f"category must be one of {sorted(CATEGORIES)}")
    if not HEX.match(str(c.get("brand_color", ""))):
        err("brand_color must be #RRGGBB")
    access = c.get("access")
    if not isinstance(access, list) or not access or not all(a in ACCESS for a in access):
        err(f"access must be a non-empty list from {sorted(ACCESS)}")
    server, out_server = c.get("server"), None
    if not isinstance(server, dict):
        err("[server] is required")
    elif server.get("transport") == "stdio":
        out_server = check_stdio(server, f"{toml_path} [server]", errors)
    elif server.get("transport") == "http":
        extra = set(server) - HTTP_KEYS
        if extra:
            err(f"[server] unknown keys {sorted(extra)}")
        if not str(server.get("url", "")).startswith("https://"):
            err("server.url must be https")
        if server.get("auth") not in AUTH:
            err(f"server.auth must be one of {sorted(AUTH)}")
        out_server = {k: server[k] for k in ("transport", "url", "auth") if k in server}
        if "local" in server:
            local = check_stdio(server["local"], f"{toml_path} [server.local]", errors)
            if local:
                out_server["local"] = local
    else:
        err("server.transport must be http or stdio")
    svg = clean_svg(logo.read_bytes(), str(logo), errors)
    if len(errors) > start:
        return None
    return {k: c[k] for k in ("id", "name", "description", "category", "homepage", "brand_color", "access")} | {
        "server": out_server, "logo_svg": svg}


def trust() -> dict:
    """Maintainer-owned trust labels: {id: {"publisher": ..., "verified": True}}."""
    data = tomllib.loads((ROOT / "verified.toml").read_text())
    for cid, entry in data.items():
        if (not ID.match(cid) or set(entry) != {"publisher", "sha256"} or entry["publisher"] not in {"vendor", "community"}
                or not re.match(r"^[0-9a-f]{64}$", str(entry["sha256"]))):
            raise SystemExit(f"verified.toml: bad entry {cid}")
    return data


def entry_hash(c: dict) -> str:
    """sha256 of a checked entry's content, before any trust label is added."""
    return hashlib.sha256(json.dumps(c, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def load_all(errors: list[str]) -> list[dict]:
    labels = trust()
    out = []
    for folder in sorted(p for p in (ROOT / "connectors").iterdir() if p.is_dir()):
        c = load(folder, errors)
        if c is None:
            continue
        label = labels.get(c["id"])
        if label and label["sha256"] != entry_hash(c):
            # A verified connector was edited: its label no longer vouches for it.
            errors.append(f"connectors/{c['id']}: changed since a maintainer verified it; "
                          f"a maintainer must review and update its sha256 in verified.toml "
                          f"(python3 scripts/hash.py {c['id']})")
            label = None
        c["status"] = "verified" if label else "community"
        c["publisher"] = label["publisher"] if label else "community"
        out.append(c)
    for cid in set(labels) - {c["id"] for c in out} - {e.split("/connectors/")[-1].split("/")[0] for e in errors}:
        if not (ROOT / "connectors" / cid).is_dir():
            errors.append(f"verified.toml: {cid} has no connector folder")
    return out
