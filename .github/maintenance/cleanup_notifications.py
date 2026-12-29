"""Preview report cleanup from the repository root. Only --apply writes to GitHub."""
import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from build import load_lines
from sources import covered, domain

TITLE = re.compile(r"\[(规则更新|规则审阅)\] \d{4}-\d{2}-\d{2} 规则集变更报告")
KEEP = 3
MAX_AGE = timedelta(days=7)


def report_kind(issue):
    if ("pull_request" in issue or issue["state"] != "open"
            or (issue.get("user") or {}).get("login") != "github-actions[bot]"):
        return None
    match = TITLE.fullmatch(issue["title"])
    if match and (issue.get("body") or "").startswith(("# 规则集更新 · ", "# 规则集变更报告 (")):
        return match[1]
    return None


def untouched(issue):
    return (issue["comments"] == 0 and issue["labels"] == [] and issue["assignees"] == []
            and issue["milestone"] is None and issue["locked"] is False)


def review_state():
    pending = json.loads(Path("dist/sources.json").read_text(encoding="utf-8"))["pending"]
    if not isinstance(pending, dict) or set(pending) != load_lines("dist/auto_discovered_ai.txt"):
        raise ValueError("Inconsistent published review queue")
    accepted = load_lines("dist/mihomo/google-ai.txt")
    ignored = load_lines("rules/ignore_candidates.txt")
    return set(pending), {domain(x) for x in accepted | ignored}


def resolved(body, pending, decisions):
    # Reports contain a delta, not the whole queue. Disappearance alone is not approval.
    candidates = set()
    for section in body.replace("\r\n", "\n").split("\n### ")[1:]:
        if not section.startswith("待审候选"):
            continue
        heading, _, content = section.partition("\n")
        match = re.fullmatch(r"待审候选 · (新增|已纳入正式组|已排除|来源不再列出)（(\d+)）", heading)
        rows = re.findall(r"^- `([^`\n]+)`", content, re.MULTILINE)
        if not match or len(set(rows)) != int(match[2]) or len(rows) > 50:
            return False
        try:
            candidates.update(domain(row) for row in rows)
        except ValueError:
            return False
    return bool(candidates) and all(
        rule not in pending and covered(rule, decisions) for rule in candidates)


def eligible(issues, now, state):
    updates = sorted((i for i in issues if report_kind(i) == "规则更新"),
                     key=lambda i: (i["created_at"], i["number"]), reverse=True)
    for issue in updates[KEEP:]:
        created = datetime.fromisoformat(issue["created_at"].replace("Z", "+00:00"))
        if untouched(issue) and now - created > MAX_AGE:
            yield issue
    for issue in issues:
        if report_kind(issue) == "规则审阅" and untouched(issue) and resolved(issue["body"], *state):
            yield issue


def api(path, *args):
    repo = os.environ.get("GITHUB_REPOSITORY", "abirvepete/ai-google-ruleset")
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{repo}/issues{path}", *args]))


def cleanup(apply, now):
    pages = api("?state=open&per_page=100", "--paginate", "--slurp")
    issues = {issue["number"]: issue for page in pages for issue in page}
    for issue in eligible(issues.values(), now, review_state()):
        number = issue["number"]
        if not apply:
            print(f"Would close #{number}")
            continue
        fresh = api(f"/{number}")
        if (not report_kind(fresh) or not untouched(fresh)
                or any(fresh[k] != issue[k] for k in ("id", "title", "body", "updated_at"))):
            print(f"Skipped changed report #{number}")
            continue
        result = api(f"/{number}", "--method", "PATCH", "-f", "state=closed", "-f", "state_reason=completed")
        if result["state"] != "closed":
            raise RuntimeError(f"Failed to close #{number}")
        print(f"Closed #{number}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="close eligible reports")
    cleanup(parser.parse_args().apply, datetime.now(timezone.utc))
