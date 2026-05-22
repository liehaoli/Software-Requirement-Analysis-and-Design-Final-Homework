from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


REQUIRED_SECTIONS = [
    "Purpose",
    "Input Model",
    "Transformation Rule",
    "Output Model",
    "Validation Rules",
    "Failure Handling",
]


def parse_skill_markdown(text: str) -> tuple[dict[str, Any], str]:
    if not text.startswith("---"):
        raise ValueError("SKILL.md must start with YAML frontmatter")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError("SKILL.md frontmatter is not closed")
    frontmatter = yaml.safe_load(parts[1]) or {}
    if not isinstance(frontmatter, dict):
        raise ValueError("SKILL.md frontmatter must be a YAML object")
    if not frontmatter.get("name") or not frontmatter.get("description"):
        raise ValueError("SKILL.md frontmatter requires name and description")
    return frontmatter, parts[2].strip()


def load_skill(skill_dir: str | Path) -> dict[str, Any]:
    path = Path(skill_dir) / "SKILL.md"
    text = path.read_text(encoding="utf-8")
    frontmatter, body = parse_skill_markdown(text)
    missing = [section for section in REQUIRED_SECTIONS if f"## {section}" not in body]
    if missing:
        raise ValueError(f"{path} is missing sections: {', '.join(missing)}")
    return {
        "id": Path(skill_dir).name,
        "name": frontmatter["name"],
        "description": frontmatter["description"],
        "path": str(path),
        "body": body,
    }


def load_skills(skills_root: str | Path) -> dict[str, dict[str, Any]]:
    root = Path(skills_root)
    skills: dict[str, dict[str, Any]] = {}
    for child in sorted(root.iterdir()):
        if child.is_dir() and (child / "SKILL.md").exists():
            skill = load_skill(child)
            skills[skill["id"]] = skill
    return skills

