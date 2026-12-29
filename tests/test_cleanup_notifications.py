"""Offline tests for notification retention. No GitHub access."""
import io
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".github/maintenance"))

import cleanup_notifications as cleanup

NOW = datetime(2026, 12, 29, tzinfo=timezone.utc)
REVIEW = """# 规则集更新 · 2026-12-27T20:43:10+00:00

### 待审候选 · 新增（2）

- `one.example.com` · discovery / one
- `two.example.org` · google / two
"""
DECISIONS = {"one.example.com", "+.example.org"}


def report(number, days=10, kind="规则更新", **fields):
    return dict(dict(id=number, number=number, user={"login": "github-actions[bot]"},
                     state="open", title=f"[{kind}] 2026-12-17 规则集变更报告",
                     body="# 规则集变更报告 (2026-12-17 04:04 UTC)",
                     created_at=(NOW - timedelta(days=days)).isoformat(),
                     updated_at="unchanged", labels=[], comments=0, assignees=[],
                     locked=False, milestone=None), **fields)


def selected(issues, pending=(), decisions=()):
    return {i["number"] for i in cleanup.eligible(issues, NOW, (set(pending), set(decisions)))}


class CleanupTests(unittest.TestCase):
    def test_age_and_newest_three_are_independent(self):
        issues = [report(n, n) for n in (1, 2, 3, 4, 7, 8, 9)]
        self.assertEqual(selected(issues), {8, 9})
        old = [report(n, 20 - n) for n in (4, 2, 3, 1)]
        self.assertEqual(selected(old), {1})
        old[-1]["state"] = "closed"
        self.assertEqual(selected(old), set())

    def test_protected_and_unrelated_reports(self):
        protected = [dict(user={"login": "human"}), dict(pull_request={}),
                     dict(labels=["keep"]), dict(assignees=["owner"]), dict(comments=1),
                     dict(milestone={"number": 1}), dict(locked=True), dict(state="closed"),
                     dict(kind="构建异常"), dict(title="[规则更新] other"), dict(body="edited")]
        recent = [report(n, 1) for n in (1, 2, 3)]
        for fields in protected:
            with self.subTest(fields=fields):
                self.assertEqual(selected(recent + [report(4, **fields)]), set())

    def test_review_needs_positive_decisions_for_every_candidate(self):
        issues = [report(14, 1, "规则审阅", body=REVIEW)]
        self.assertFalse(selected(issues, decisions={"one.example.com"}))
        self.assertFalse(selected(issues, {"one.example.com"}, DECISIONS))
        self.assertEqual(selected(issues, {"unrelated.example.com"}, DECISIONS), {14})
        issues[0]["labels"] = ["keep"]
        self.assertFalse(selected(issues, decisions=DECISIONS))

    def test_missing_unknown_or_truncated_review_is_preserved(self):
        for body in [REVIEW.split("###")[0], REVIEW.replace("新增", "其他"),
                     REVIEW.replace("（2）", "（51）"), REVIEW.replace("one.example.com", "?")]:
            self.assertFalse(selected([report(14, kind="规则审阅", body=body)], decisions=DECISIONS))

    def test_mismatched_published_queue_stops_cleanup(self):
        with patch.object(Path, "read_text", return_value='{"pending": {}}'), \
                patch.object(cleanup, "load_lines", return_value={"new.example.com"}):
            self.assertRaises(ValueError, cleanup.review_state)

    @patch("sys.stdout", new_callable=io.StringIO)
    @patch.object(cleanup, "review_state", return_value=(set(), set()))
    @patch.object(cleanup, "api")
    def test_paginated_preview_recheck_and_repeat(self, api, state, output):
        pages = [[report(5, 1), report(4, 2)], [report(3, 3), report(2, 8), report(1, 9)]]
        api.return_value = pages
        cleanup.cleanup(False, NOW)
        api.assert_called_once_with("?state=open&per_page=100", "--paginate", "--slurp")
        self.assertEqual(output.getvalue().splitlines(), ["Would close #2", "Would close #1"])
        api.reset_mock()
        api.side_effect = [pages, report(2, 8, comments=1), report(1, 9), {"state": "closed"}]
        cleanup.cleanup(True, NOW)
        self.assertEqual([c.args[0] for c in api.call_args_list[1:]], ["/2", "/1", "/1"])
        self.assertIn("state=closed", api.call_args.args)
        pages[1][1]["comments"] = 1
        pages[1].pop()
        api.reset_mock(side_effect=True)
        cleanup.cleanup(True, NOW)
        self.assertEqual(api.call_count, 1)


if __name__ == "__main__":
    unittest.main()
