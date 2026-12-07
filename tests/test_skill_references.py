#!/usr/bin/env python3
"""Guard every markdown path reference inside skills/ against dead targets.

The plugin validator only resolves references found in ``SKILL.md``. The
on-demand detail files under ``skills/<name>/references/`` are what a SKILL.md
sends an agent to next, so a path that points at a consolidated-away skill
directory is a real dead end. This test covers those files too.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
# Live documentation that tells a reader which command to run. Archived research,
# workflow records, past review output and the changelog are history, not routes.
LIVE_DOCS = sorted(
    path
    for path in (ROOT / "docs").rglob("*.md")
    if not any(part in {"research", "workflows", "releases"} for part in path.parts)
)
# CI definitions name skill paths too, and a stale one fails the build on a push
# that local tests never exercise.
CI_FILES = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
INCLUDE = re.compile(r'#include\s+"([^"]+)"')
SKILL_PATH = re.compile(r"skills/([a-z0-9][a-z0-9-]*)/")
URL = re.compile(r"https?://\S+")
# Contributor docs use these as folder-name templates, not as routes.
PLACEHOLDERS = {"my-skill-name", "your-skill", "skill-name"}
LINK = re.compile(r"\]\(([^)\s]+)\)")
TICK = re.compile(r"`([^`\n]+)`")
# A token worth resolving: a path into a directory that names a file this repo
# ships, or a skill entrypoint.
PATHISH = re.compile(
    r"^[A-Za-z0-9_.\-]+(?:/[A-Za-z0-9_.\-]+)*\.(?:md|py|json|ino|scad|mmd|sh|ps1|cpp|h)$"
)
# Bare filenames are resolved against the skill's own scripts/ and assets/ too.
BARE = re.compile(r"^[A-Za-z0-9_\-]+\.(?:py|ino|scad|sh|ps1|cpp|h|mmd|json)$")
SCHEME = ("http://", "https://", "mailto:", "data:", "#")
# Generated project artifacts referenced in prose, not files in this repository.
GENERATED = {
    "config.h",
    "config.example.h",
    "src/config.h",
    "main.py",
    "boot.py",
    "goal.md",
    "next-todo.md",
    "board-profile.md",
    "resume-token.md",
    "enclosure.scad",
    "enclosure_project.scad",
    "images/project-demo.gif",
    "images/wiring-diagram.png",
    "references/",
}
# Build outputs and generated trees are described in prose, never shipped.
GENERATED_PREFIXES = ("BUILD/", "build/")


def tokens(text: str) -> list[str]:
    found = LINK.findall(text) + TICK.findall(text)
    cleaned = []
    for token in found:
        token = token.strip().split("#")[0].strip()
        if not token or token.startswith(SCHEME) or token in GENERATED:
            continue
        if token.startswith(GENERATED_PREFIXES):
            continue
        if PATHISH.match(token) or BARE.match(token):
            cleaned.append(token)
    return cleaned


def resolves(reference: Path, token: str) -> bool:
    """Accept the three conventions this repository actually uses."""
    skill_dir = SKILLS / reference.relative_to(SKILLS).parts[0]
    return any(
        candidate.exists()
        for candidate in (
            reference.parent / token,  # file-relative
            skill_dir / token,  # skill-root
            skill_dir / "scripts" / token,  # skill scripts, named in prose
            skill_dir / "assets" / token,  # skill assets, named in prose
            ROOT / token,  # repository-root
            ROOT / "tests" / token,  # repository test file, named in prose
        )
    )


class SkillReferenceTests(unittest.TestCase):
    def test_every_skill_reference_resolves(self) -> None:
        broken: list[str] = []
        for reference in sorted(SKILLS.rglob("*.md")):
            text = reference.read_text(encoding="utf-8")
            for token in tokens(text):
                if not resolves(reference, token):
                    broken.append(f"{reference.relative_to(ROOT)} -> {token}")
        self.assertEqual(broken, [], "\n".join(broken))

    def test_live_docs_only_name_existing_skill_directories(self) -> None:
        live = {path.name for path in SKILLS.iterdir() if path.is_dir()}
        broken: list[str] = []
        targets = (
            LIVE_DOCS
            + CI_FILES
            + [ROOT / "README.md", ROOT / "CONTRIBUTING.md", ROOT / "DEVELOPMENT.md"]
        )
        for document in targets:
            if not document.is_file():
                continue
            for line_number, line in enumerate(document.read_text(encoding="utf-8").splitlines(), start=1):
                for name in SKILL_PATH.findall(URL.sub("", line)):
                    if name not in live and name not in PLACEHOLDERS:
                        broken.append(f"{document.relative_to(ROOT)}:{line_number} -> skills/{name}/")
        self.assertEqual(broken, [], "\n".join(broken))

    def test_cpp_test_includes_resolve(self) -> None:
        broken: list[str] = []
        for source in sorted((ROOT / "tests").glob("*.cpp")):
            for include in INCLUDE.findall(source.read_text(encoding="utf-8")):
                if not (source.parent / include).resolve().exists():
                    broken.append(f"{source.relative_to(ROOT)} -> {include}")
        self.assertEqual(broken, [], "\n".join(broken))

    def test_no_reference_targets_a_consolidated_away_skill(self) -> None:
        live = {path.name for path in SKILLS.iterdir() if path.is_dir()}
        offenders: list[str] = []
        for reference in sorted(SKILLS.rglob("*.md")):
            text = reference.read_text(encoding="utf-8")
            for token in tokens(text):
                parts = [part for part in token.split("/") if part not in {"", ".", ".."}]
                for index, part in enumerate(parts[:-1]):
                    if part.endswith("skills") and index + 1 < len(parts):
                        target = parts[index + 1]
                        if target not in live:
                            offenders.append(f"{reference.relative_to(ROOT)} -> {token}")
        self.assertEqual(offenders, [], "\n".join(offenders))


if __name__ == "__main__":
    unittest.main()
