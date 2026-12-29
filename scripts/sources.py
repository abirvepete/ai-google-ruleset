"""Fetch a single geosite revision, plus optional review-only API hints."""
import hashlib
import http.client
import json
import os
import random
import re
import time
import urllib.request
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlsplit

WORK = Path(".build")
RETRIES = {}
BASE = "MetaCubeX/meta-rules-dat"
DIRECTORY = "https://discovery.googleapis.com/discovery/v1/apis?preferred=true"
# Conservative floors also apply on first deployment without stored counts.
REQUIRED = {
    "google": (700, ("mail.google.com", "drive.google.com")),
    "google-deepmind": (45, ("gemini.google.com", "ai.dev")),
    "openai": (20, ("api.openai.com",)),
    "github": (35, ("github.com", "raw.githubusercontent.com")),
    "twitter": (18, ("x.com", "t.co")),
    "telegram": (15, ("t.me", "telegram.org")),
}

TOOLS = {
    "mihomo": (
        "https://github.com/MetaCubeX/mihomo/releases/download/v1.19.36/mihomo-linux-amd64-compatible-v1.19.36.gz",
        "fd5dffb1d8b3a9428fc63b42dc31c7620165cb46a76e0fe313eb1d41ef4d0f69",
    ),
    "sing-box": (
        "https://github.com/SagerNet/sing-box/releases/download/v1.14.11/sing-box-1.14.11-linux-amd64.tar.gz",
        "4ee312005becc6cdb9315508f42238d2908eac62cde895d2000aa278ec7feeec",
    ),
}


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def delay(header, attempt):
    if header:
        try:
            return max(0, int(header))
        except ValueError:
            try:
                return max(0, parsedate_to_datetime(header).timestamp() - time.time())
            except (TypeError, ValueError, OverflowError):
                pass
    return 2 ** attempt + random.random()


def download(name, url, limit=4 << 20):
    headers = {"User-Agent": "ai-google-ruleset/2"}
    if url.startswith("https://api.github.com/") and os.getenv("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    request = urllib.request.Request(url, headers=headers)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                data = response.read(limit + 1)
                if len(data) > limit:
                    raise ValueError(f"{name}: response exceeds size limit")
                length = response.headers.get("Content-Length")
                if not data or (length and len(data) != int(length)):
                    raise OSError("empty or incomplete response")
                return data
        except (OSError, http.client.HTTPException) as exc:
            code = getattr(exc, "code", None)
            retryable = code is None or code in (408, 429) or 500 <= code < 600
            wait = delay((getattr(exc, "headers", None) or {}).get("Retry-After"), attempt)
            if not retryable or attempt == 3 or wait > 120:
                raise RuntimeError(f"{name}: download failed after {attempt+1} attempt(s): {exc}") from exc
            RETRIES[name] = attempt + 1
            print(f"{name}: {exc}, retrying in {wait:.1f}s", flush=True)
            time.sleep(wait)


def domain(value):
    value = value.lower()
    prefix = "+." if value.startswith((".", "+.")) else ""
    host = value[2:] if value.startswith("+.") else value.removeprefix(".")
    labels = host.split(".")
    if (len(host) > 253 or (len(labels) == 1 and not prefix)
            or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9_-]{0,61}[a-z0-9])?", x) for x in labels)):
        raise ValueError(f"Invalid domain rule: {value!r}")
    return prefix + host


def covered(rule, rules):
    """An exact host cannot cover a suffix, even if their roots coincide."""
    if rule in rules:
        return True
    parts = rule.removeprefix("+.").split(".")
    return any("+." + ".".join(parts[i:]) in rules for i in range(len(parts)))


def parse_payload(name, data):
    # Accept only the upstream's simple block list. Reject unexpected YAML
    # structures rather than interpreting arbitrary YAML as routing data.
    lines = iter(line.rstrip() for line in data.decode("utf-8-sig").splitlines()
                 if line.strip() and not line.lstrip().startswith("#"))
    if next(lines, None) != "payload:":
        raise ValueError(f"{name}: expected payload list")
    rules = set()
    indent = None
    for line in lines:
        match = re.fullmatch(r"""( *)- +(['"]?)([+.A-Za-z0-9_-]+)\2(?: +#.*)?""", line)
        if not match or (indent is not None and match[1] != indent):
            raise ValueError(f"{name}: unsupported payload row {line!r}")
        indent = match[1]
        rules.add(domain(match[3]))
    return rules


def geosites(previous):
    meta = json.loads(download("meta revision", f"https://api.github.com/repos/{BASE}/branches/meta"))
    revision = meta["commit"]["sha"]
    if not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("Invalid meta revision")
    print("MetaCubeX snapshot:", revision, flush=True)
    groups = {}
    for name, (floor, hosts) in REQUIRED.items():
        url = f"https://raw.githubusercontent.com/{BASE}/{revision}/geo/geosite/{name}.yaml"
        rules = parse_payload(name, download(name, url))
        count = previous.get(name, 0)
        if len(rules) < floor or len(rules) < count * 0.8:
            raise ValueError(f"{name}: suspicious shrinkage, {len(rules)} rules, previous {count}, floor {floor}")
        for host in hosts:
            if not covered(host, rules):
                raise ValueError(f"{name}: missing {host}")
        groups[name] = rules
        print(f"{name}: {len(rules)} rules", flush=True)
    return revision, groups


def discovery_hosts():
    """Read the catalog only. Never visit URLs supplied by directory entries."""
    items = json.loads(download("Google Discovery", DIRECTORY))["items"]
    if not isinstance(items, list) or len(items) < 100:
        raise ValueError("Google Discovery: incomplete API directory")
    hosts = set()
    for item in items:
        url = urlsplit(item.get("discoveryRestUrl", ""))
        host = url.hostname
        if (url.scheme == "https" and host and host.endswith(".googleapis.com")
                and host not in {"www.googleapis.com", "discovery.googleapis.com"}):
            hosts.add(domain(host))
    if not hosts:
        raise ValueError("Google Discovery: no service hosts")
    return hosts


def tools():
    for name, (url, digest) in TOOLS.items():
        blob = download(name, url, 128 << 20)
        if hashlib.sha256(blob).hexdigest() != digest:
            raise ValueError(f"{name}: archive checksum mismatch")
        (WORK / url.rsplit("/", 1)[1]).write_bytes(blob)


if __name__ == "__main__":
    WORK.mkdir(exist_ok=True)
    try:
        tools()
    finally:
        save(WORK / "tool-retries.json", RETRIES)
