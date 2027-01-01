"""Generate the existing subscription formats, plus independent review data."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from sources import RETRIES, WORK, covered, discovery_hosts, domain, geosites, save

OUT_MIHOMO = "dist/mihomo"
OUT_SINGBOX = "dist/singbox"

EXTRA_DOMAIN_RULESETS = {"github": "github", "x": "twitter", "telegram": "telegram"}

LOCAL_DOMAIN_RULESETS = ("harness", "google-drive", "google-download", "xiaomi-push", "global-payments")

AUTO_AI_KEYWORDS = (
    "antigravity",
    "gemini",
    "aistudio",
    "makersuite",
    "deepmind",
    "generativelanguage",
    "generativeai",
    "cloudcode",
    "aicode",
    "aiplatform",
    "aisandbox",
    "notebooklm",
    "jules",
    "bard",
    "labs.google",
    "robinfrontend",
)


DIST = Path("dist")
TRACKING = DIST / "sources.json"


def load_lines(path):
    with open(path, encoding="utf-8") as f:
        return {line.strip() for line in f if line.strip() and not line.strip().startswith("#")}


def app_list(name):
    entries = load_lines(f"rules/{name.replace('-', '_')}.txt")
    if not entries or any(not re.fullmatch(r"(process|package):[a-zA-Z0-9_. -]+", x) for x in entries):
        raise ValueError(f"{name}: expected a list of process: or package: values")
    return entries


def candidates_for(host):
    labels = host.removeprefix("+.").split(".")
    keys = set(labels)
    for label in labels:
        keys.update(label.split("-"))
    found = keys.intersection(AUTO_AI_KEYWORDS)
    if covered(host, {"+.labs.google", "+.labs.google.com"}):
        found.add("labs.google")
    # Additional service names from the Google API catalog. Keep them out
    # of production until reviewed, including names in the googleapis zone.
    if labels[-2:] == ["googleapis", "com"]:
        found.update(keys.intersection({"discoveryengine", "cloudaicompanion", "dialogflow",
                                        "modelarmor", "cloudai", "ml", "geminicloudassist"}))
    return sorted(found)


def review(google, trusted, ignored, previous):
    try:
        catalog = discovery_hosts()
        warning = ""
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"Google Discovery unavailable: {exc}")
        warning = "Google Discovery 不可用，保留上次来自此目录的候选。"
        catalog = {r for r, entry in previous.items() if "discovery" in entry["sources"]}
    result = {}
    for rule in sorted(google | catalog):
        if covered(rule, trusted) or covered(rule, ignored):
            continue
        matches = candidates_for(rule)
        if matches:
            origins = [name for name, items in (("google", google), ("discovery", catalog)) if rule in items]
            result[rule] = {"sources": origins, "keywords": matches}
    return result, warning


def compact(rules):
    # Process parent suffixes first, so pruning needs no pairwise scans.
    result = set()
    for rule in sorted(rules, key=lambda r: (not r.startswith("+."), r.count("."))):
        if not covered(rule, result):
            result.add(rule)
    return result


def write_domain_outputs(name, rules):
    sorted_domains = sorted(r for r in rules if not r.startswith("+."))
    suffixes = {r[2:] for r in rules if r.startswith("+.")}
    sorted_suffixes = sorted(suffixes)

    lines = [f"+.{s}" for s in sorted_suffixes] + sorted_domains
    txt_path = f"{OUT_MIHOMO}/{name}.txt"
    with open(txt_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    with open(f"{OUT_MIHOMO}/{name}.yaml", "w", encoding="utf-8", newline="\n") as f:
        f.write("payload:\n")
        for item in lines:
            f.write(f"  - '{item}'\n")

    rule = {}
    if sorted_domains:
        rule["domain"] = sorted_domains
    if sorted_suffixes:
        rule["domain_suffix"] = sorted_suffixes
    payload = {"version": 2, "rules": [rule]}
    with open(f"{OUT_SINGBOX}/{name}.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def write_app_outputs(name, processes, packages):
    sorted_proc = sorted(processes)
    sorted_pkg = sorted(packages)

    # Mihomo classical yaml (PROCESS-NAME 兼容桌面进程名与安卓包名)
    mihomo_lines = [f"PROCESS-NAME,{p}" for p in sorted_proc + sorted_pkg]
    yaml_path = f"{OUT_MIHOMO}/{name}.yaml"
    with open(yaml_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("payload:\n")
        for item in mihomo_lines:
            f.write(f"  - '{item}'\n")

    # sing-box rule-set source json (version 2)
    rules = []
    if sorted_proc:
        rules.append({"process_name": sorted_proc})
    if sorted_pkg:
        rules.append({"package_name": sorted_pkg})
    payload = {"version": 2, "rules": rules}
    with open(f"{OUT_SINGBOX}/{name}.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def read_previous(name, apps=False):
    if not apps:
        return load_lines(DIST / "mihomo" / (name + ".txt"))
    data = json.loads((DIST / "singbox" / (name + ".json")).read_text(encoding="utf-8"))
    return {kind + ":" + value
            for entry in data["rules"]
            for kind, key in (("process", "process_name"), ("package", "package_name"))
            for value in entry.get(key, [])}


def changes(old, new, apps=False):
    added, removed = new - old, old - new
    if apps:
        return {"新增": sorted(added), "移除": sorted(removed)}
    absorbed = {r for r in removed if covered(r, new)}
    return {"新增覆盖": sorted(r for r in added if not covered(r, old)),
            "失去完整覆盖": sorted(removed - absorbed),
            "精简（仍被覆盖）": sorted(absorbed)}


def main():
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    previous = json.loads(TRACKING.read_text(encoding="utf-8")) if TRACKING.exists() else {}
    revision, raw = geosites(previous.get("counts", {}))
    counts = {name: len(items) for name, items in raw.items()}

    def local(name):
        path = "rules/" + name + ".txt"
        raw[path] = {domain(x) for x in load_lines(path)}
        if not raw[path]:
            raise ValueError(f"Empty manual rules: {path}")
        return raw[path]

    ai = raw["google-deepmind"] | local("google_ai_domains")
    ignored = {domain(x) for x in load_lines("rules/ignore_candidates.txt")}
    pending, warning = review(raw["google"], ai, ignored, previous.get("pending", {}))
    domains = {
        "google-ai": ai,
        "openai": raw["openai"] | local("openai_domains"),
        "google-other": {r for r in raw["google"] if not covered(r, ai)},
        **{name: local(name.replace("-", "_") + "_domains") for name in LOCAL_DOMAIN_RULESETS},
        **{name: raw[key] for name, key in EXTRA_DOMAIN_RULESETS.items()},
    }
    inputs = {
        "google-ai": ["google-deepmind", "rules/google_ai_domains.txt"],
        "openai": ["openai", "rules/openai_domains.txt"],
        "google-other": ["google"],
        **{name: ["rules/" + name.replace("-", "_") + "_domains.txt"] for name in LOCAL_DOMAIN_RULESETS},
        **{name: [key] for name, key in EXTRA_DOMAIN_RULESETS.items()},
    }
    apps = {name: app_list(name) for name in ("google-ai-apps", "openai-apps", "harness-apps")}
    for name, entries in apps.items():
        key = "rules/" + name.replace("-", "_") + ".txt"
        raw[key] = entries
        inputs[name] = [key]

    history = previous.get("first_seen", {})
    sources = {}
    diff = {}
    output = {}
    for name, items in (domains | apps).items():
        rules = items if name in apps else compact(items)
        output[name] = rules
        # A newly introduced group has no published baseline yet.
        try:
            old = read_previous(name, name in apps)
        except FileNotFoundError:
            if name in previous.get("sources", {}):
                raise
            old = set()
        diff[name] = changes(old, rules, name in apps)
        if name in domains and len(diff[name]["失去完整覆盖"]) > max(2, len(old) * 0.2):
            raise ValueError(f"{name}: unexpected coverage loss, review upstream before publishing")
        sources[name] = {}
        for rule in sorted(rules):
            sources[name][rule] = [key for key in inputs[name] if rule in raw[key]]
            history.setdefault(name + "/" + rule, now)

    before = set(previous.get("pending", {}))
    resolved = before - pending.keys()
    for rule in pending:
        history.setdefault("candidate/" + rule, now)
    diff["待审候选"] = {
        "新增": sorted(set(pending) - before),
        "已纳入正式组": sorted(r for r in resolved if covered(r, ai)),
        "已排除": sorted(r for r in resolved if not covered(r, ai) and covered(r, ignored)),
        "来源不再列出": sorted(r for r in resolved
                             if not covered(r, ai) and not covered(r, ignored)),
    }

    # All required inputs have passed their guards before any subscription is written.
    for name in domains:
        write_domain_outputs(name, output[name])
    for name, entries in apps.items():
        write_app_outputs(name, {x[8:] for x in entries if x.startswith("process:")},
                          {x[8:] for x in entries if x.startswith("package:")})

    (DIST / "auto_discovered_ai.txt").write_text("".join(x + "\n" for x in sorted(pending)), encoding="utf-8", newline="\n")
    # Keep a stable public index. Revision and run time go in the run artifact
    # and in the published snapshot only when tracked content changes.
    tracking = dict(sources=sources, pending=pending, first_seen=history, counts=counts)
    save(TRACKING, tracking)
    save(WORK / "run.json", dict(time=now, revision=revision, counts=counts, retries=RETRIES,
                                  candidates=len(pending), warning=warning, diff=diff,
                                  contributions={name: {key: sum(key in src for src in rows.values())
                                                        for key in inputs[name]}
                                                 for name, rows in sources.items()}))
    if warning:
        print("::warning::" + warning)


if __name__ == "__main__":
    try:
        main()
    finally:
        save(WORK / "source-retries.json", RETRIES)
