"""Compare verified outputs, then prepare the publication and run report."""
import json
import os
import subprocess
from pathlib import Path

from sources import BASE, DIRECTORY, TOOLS, WORK, save

DIST = Path("dist")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dirty(*paths):
    return subprocess.check_output(
        ["git", "ls-files", "--modified", "--others", "--exclude-standard", "--", *paths],
        text=True).splitlines()


def describe(data, tracking):
    diff = data["diff"]
    lines = [f"# 规则集更新 · {data['time']}", "",
             f"[MetaCubeX 快照 {data['revision'][:12]}](https://github.com/{BASE}/tree/{data['revision']})",
             "", f"订阅文件变更 {len(data['files'])} 个，当前待审 {data['candidates']} 条。",
             f"下载重试 {sum(data['retries'].values())} 次。"]
    if data["warning"]:
        lines.extend(["", data["warning"]])
    if data["binary_only"]:
        lines.extend(["", "仅编译产物发生变化，已重复编译比对。"])
    if not data["files"]:
        lines.extend(["", "本次订阅内容无变化。"])
    lines.extend(["", "## 各组来源", "", "同一条规则可有多个来源。", ""])
    for group, counts in data["contributions"].items():
        info = " / ".join(f"{key} × {count}" for key, count in counts.items())
        lines.append(f"- {group} · {info}")
    lines.extend(["", "## 变化明细", ""])
    for group, categories in diff.items():
        for key, rules in categories.items():
            if not rules:
                continue
            lines.extend([f"### {group} · {key}（{len(rules)}）", ""])
            for rule in rules[:50]:
                extra = ""
                if group == "待审候选" and rule in tracking["pending"]:
                    row = tracking["pending"][rule]
                    extra = " · " + ", ".join(row["sources"]) + " / " + ", ".join(row["keywords"])
                lines.append(f"- `{rule}`{extra}")
            if len(rules) > 50:
                lines.append(f"- 其余 {len(rules)-50} 条见本轮 run.json")
            lines.append("")
    lines.extend(["", "候选不会参与分流。人工确认后加入 rules/google_ai_domains.txt，"
                  "或加入 rules/ignore_candidates.txt 忽略。"])
    return "\n".join(lines) + "\n"


def main():
    data = read(WORK / "run.json")
    tracking = read(DIST / "sources.json")
    files = dirty("dist/mihomo", "dist/singbox")
    binary_only = bool(files) and all(p.endswith((".mrs", ".srs")) for p in files)
    if binary_only:
        before = {p: Path(p).read_bytes() for p in files}
        subprocess.run(["bash", "scripts/compile.sh"], check=True)
        if (set(files) != set(dirty("dist/mihomo", "dist/singbox"))
                or any(Path(p).read_bytes() != blob for p, blob in before.items())):
            raise ValueError("Binary-only build is not reproducible. Publication stopped.")
    changed = bool(files or dirty("dist/auto_discovered_ai.txt", "dist/sources.json"))
    data["retries"].update(read(WORK / "tool-retries.json"))
    data.update(files=files, binary_only=binary_only, changed=changed, tools=TOOLS)
    save(WORK / "run.json", data)
    report = describe(data, tracking)
    (WORK / "report.md").write_text(report, encoding="utf-8", newline="\n")
    if changed:
        save(DIST / "snapshot.json", dict(time=data["time"], upstream=data["revision"],
                                          discovery=DIRECTORY, tools=TOOLS))
        (DIST / "latest_diff.md").write_text(report, encoding="utf-8", newline="\n")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            print("changed=" + str(changed).lower(), file=out)
            print("subscriptions=" + str(bool(files)).lower(), file=out)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            out.write(report)


if __name__ == "__main__":
    main()
