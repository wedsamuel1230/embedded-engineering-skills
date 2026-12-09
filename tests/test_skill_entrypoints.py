#!/usr/bin/env python3
"""The skill wrappers are one-line dispatchers: keep their target honest.

Each `skills/*/scripts/*.py` entry that calls ``runpy.run_path`` points at a
shared tool with a hard-coded relative path. When a skill directory is renamed
the wrapper keeps importing the old location and dies with FileNotFoundError
only at run time, which no other test catches.
"""

from __future__ import annotations

import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET_RE = re.compile(
    r'parents\[3\]\s*/\s*"skills"\s*/\s*"([^"]+)"\s*/\s*"scripts"\s*/\s*"([^"]+)"'
)
DOC_CMD_RE = re.compile(r"python3?\s+(?:-\S+\s+)*([\w@./-]+/[\w@./-]+\.py)\b")


def skill_root(doc: Path) -> Path:
    for parent in [doc.parent, *doc.parents]:
        if (parent / "SKILL.md").is_file():
            return parent
    return ROOT


def wrappers() -> list[tuple[Path, re.Match[str] | None]]:
    found: list[tuple[Path, re.Match[str] | None]] = []
    for path in sorted((ROOT / "skills").glob("*/scripts/*.py")):
        text = path.read_text(encoding="utf-8")
        if "runpy.run_path" not in text:
            continue
        found.append((path, TARGET_RE.search(text)))
    return found


class SkillEntrypointTests(unittest.TestCase):
    def test_wrappers_are_discovered(self) -> None:
        self.assertTrue(wrappers(), "no runpy wrappers found; the glob or layout changed")

    def test_wrapper_targets_exist(self) -> None:
        for path, match in wrappers():
            rel = path.relative_to(ROOT)
            self.assertIsNotNone(
                match, f"{rel}: runpy wrapper without a parsable parents[3] target"
            )
            skill, script = match.groups()
            target = ROOT / "skills" / skill / "scripts" / script
            self.assertTrue(
                target.is_file(),
                f"{rel} dispatches to {target.relative_to(ROOT)}, which does not exist",
            )

    def test_wrapper_help_reaches_the_tool(self) -> None:
        for path, _ in wrappers():
            rel = path.relative_to(ROOT)
            with self.subTest(wrapper=str(rel)):
                proc = subprocess.run(
                    [sys.executable, str(path), "--help"],
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertNotIn("FileNotFoundError", proc.stderr, f"{rel} target missing")
                self.assertEqual(
                    proc.returncode, 0, f"{rel} exited {proc.returncode}: {proc.stderr.strip()[:300]}"
                )
                self.assertTrue(
                    (proc.stdout + proc.stderr).strip(), f"{rel} printed no usage text"
                )

    def test_doc_script_commands_resolve(self) -> None:
        """A copy-pasted ``python3 <path>.py`` in a skill doc must point at a file."""
        broken: list[str] = []
        for doc in sorted((ROOT / "skills").rglob("*.md")):
            text = doc.read_text(encoding="utf-8")
            bases = (skill_root(doc), doc.parent, ROOT)
            for match in DOC_CMD_RE.finditer(text):
                raw = match.group(1)
                if any(token in raw for token in ("xxx", "<", ">", "*", "${")):
                    continue
                if not any((base / raw).is_file() for base in bases):
                    broken.append(f"{doc.relative_to(ROOT)}: python3 {raw}")
        self.assertEqual([], broken, "skill docs run scripts that do not exist")


if __name__ == "__main__":
    unittest.main()
