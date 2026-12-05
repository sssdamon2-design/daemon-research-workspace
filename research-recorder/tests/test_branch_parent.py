#!/usr/bin/env python3
"""Regression tests for the org-research-log branch parent check.

Every case builds its own temporary Org notebook; the real research-log
notebook is never opened. Run with:

    python3 -m unittest discover -s research-recorder/tests -v
    CAPTURE_MODULE=/path/to/capture.py python3 -m unittest research-recorder/tests/test_branch_parent.py -v

CAPTURE_MODULE lets the same suite run against the pristine author snapshot
and against the locally patched copy.
"""

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

DEFAULT_MODULE = (
    Path(__file__).resolve().parents[2]
    / "upstream/dotfiles/skills/org-research-log/scripts/capture.py"
)
MODULE_PATH = Path(os.environ.get("CAPTURE_MODULE", DEFAULT_MODULE)).resolve()

DAY = "2026-12-06"


def load_capture(path):
    spec = importlib.util.spec_from_file_location("capture_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CAPTURE = load_capture(MODULE_PATH)
DAILY, PAPERS, IDEAS = CAPTURE.DAILY, CAPTURE.PAPERS, CAPTURE.IDEAS


def notebook(daily_body="", idea_body=""):
    return (
        "#+title: Regression Notebook\n#+startup: overview\n\n"
        f"* {DAILY}\n"
        f"{daily_body}"
        f"\n* {PAPERS}\n"
        f"\n* {IDEAS}\n"
        f"{idea_body}"
    )


def daily_entry(title, anchor, note, custom_id=True, node_id=True):
    lines = [f"*** {title}  :result:", ":PROPERTIES:"]
    if custom_id:
        lines.append(f":CUSTOM_ID: {anchor}")
    if node_id:
        lines.append(f":ID: {anchor}")
    lines += [":SOURCE: seed", ":END:", f"  {note}", ""]
    return "\n".join(lines)


def idea_topic(title, node_id, bullet=None):
    lines = [f"** {title}", ":PROPERTIES:", f":ID: {node_id}", ":END:"]
    if bullet:
        lines.append(bullet)
    return "\n".join(lines) + "\n"


def record(key, **overrides):
    item = {
        "key": key,
        "date": DAY,
        "kind": "result",
        "title": f"Evidence {key}",
        "source": "regression-test",
        "note": f"note for {key}",
    }
    item.update(overrides)
    return item


def branch(parent, reason="branch reason"):
    return {"summary": "branch summary", "from": parent, "reason": reason}


class NotebookCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "note-log.org"

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, text):
        self.path.write_text(text, encoding="utf-8")

    def text(self):
        return self.path.read_text(encoding="utf-8")

    def save(self, *items):
        return CAPTURE.save(self.path, list(items))


class BranchParentTests(NotebookCase):
    def test_1_daily_entry_with_custom_id_is_a_valid_parent(self):
        self.write(notebook(
            daily_body="\n** 2026-12-06\n" + daily_entry("Seed evidence", "rl-parent01", "seed"),
        ))
        self.save(record("new01", ideas={"Topic One": branch("rl-parent01")}))
        text = self.text()
        self.assertIn("Branched from [[id:rl-parent01][original entry]]. branch reason", text)
        self.assertIn("[[id:rl-new01][evidence]]", text)

    def test_2_id_only_idea_topic_is_a_valid_parent(self):
        parent = "07f75984-4e1d-5275-befa-8d897c42840c"
        self.write(notebook(idea_body="\n" + idea_topic(
            "Existing Topic", parent,
            f"- [{DAY} Sun] seeded takeaway [[id:rl-old01][evidence]]",
        )))
        self.save(record("new02", ideas={"Derived Topic": branch(parent)}))
        text = self.text()
        self.assertIn(f"Branched from [[id:{parent}][original entry]]. branch reason", text)
        self.assertIn("** Derived Topic", text)

    def test_3_migrated_old_daily_entry_is_a_valid_parent(self):
        self.write(notebook(
            daily_body="\n** 2026-12-06\n" + daily_entry(
                "Legacy evidence", "rl-old03", "legacy", custom_id=True, node_id=False),
        ))
        self.save(record("new03", ideas={"Topic Three": branch("rl-old03")}))
        text = self.text()
        self.assertIn("Branched from [[id:rl-old03][original entry]]", text)
        self.assertIn(f":ID: {'rl-old03'}", text)

    def test_4_unknown_parent_is_rejected(self):
        self.write(notebook())
        with self.assertRaises(ValueError) as ctx:
            self.save(record("new04", ideas={
                "Topic Four": branch("00000000-0000-0000-0000-000000000000")}))
        self.assertIn("existing parent entry", str(ctx.exception))

    def test_5_evidence_cannot_be_its_own_parent(self):
        self.write(notebook())
        with self.assertRaises(ValueError) as ctx:
            self.save(record("self05", ideas={"Topic Five": branch("rl-self05")}))
        self.assertIn("existing parent entry", str(ctx.exception))

    def test_6_idea_topic_cannot_branch_from_itself(self):
        parent = "3c154bc7-b8ef-5ef4-93f4-2fe37600d8f2"
        self.write(notebook(idea_body="\n" + idea_topic("Loop Topic", parent)))
        with self.assertRaises(ValueError) as ctx:
            self.save(record("new06", ideas={"Loop Topic": branch(parent)}))
        self.assertIn("itself", str(ctx.exception))

    def test_7_repeated_save_is_idempotent(self):
        self.write(notebook(
            daily_body="\n** 2026-12-06\n" + daily_entry("Seed 07", "rl-parent07", "seed"),
        ))
        item = record("dup07", ideas={"Topic Seven": branch("rl-parent07")})
        self.save(item)
        first = self.text()
        self.save(item)
        second = self.text()
        self.assertEqual(first, second)
        self.assertEqual(second.count("[[id:rl-dup07][evidence]]"), 1)
        self.assertEqual(second.count("Branched from "), 1)

    def test_8_failed_save_leaves_notebook_untouched(self):
        self.write(notebook())
        before = self.text()
        good = record("good08")
        bad = record("bad08", kind="not-a-kind")
        with self.assertRaises(ValueError):
            self.save(good, bad)
        self.assertEqual(self.text(), before)

    def test_9_existing_origin_is_not_silently_overwritten(self):
        parent = "rl-parent09"
        self.write(notebook(
            daily_body="\n** 2026-12-06\n" + daily_entry("Seed 09", parent, "seed"),
            idea_body="\n" + idea_topic(
                "Topic Nine", "11111111-1111-1111-1111-111111111111",
                f"Branched from [[id:{parent}][original entry]]. original reason\n"
                f"- [{DAY} Sun] earlier takeaway [[id:{parent}][evidence]]",
            ),
        ))
        with self.assertRaises(ValueError) as ctx:
            self.save(record("new09", ideas={"Topic Nine": branch(parent, "different reason")}))
        self.assertIn("different origin", str(ctx.exception))


if __name__ == "__main__":
    unittest.main(verbosity=2)
