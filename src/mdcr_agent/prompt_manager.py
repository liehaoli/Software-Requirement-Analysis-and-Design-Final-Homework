from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


EMPTY_VALUES = (None, "", [], {})
PROMPT_EXCLUDED_CANONICAL_FIELDS = {
    "metadata",
    "reference_comments",
    "available_tests",
}


def is_empty_value(value: Any) -> bool:
    return value in EMPTY_VALUES


def filter_empty_fields(obj: Any) -> Any:
    if isinstance(obj, dict):
        filtered: dict[str, Any] = {}
        for key, value in obj.items():
            child = filter_empty_fields(value)
            if not is_empty_value(child):
                filtered[key] = child
        return filtered
    if isinstance(obj, list):
        filtered_list = [filter_empty_fields(item) for item in obj]
        return [item for item in filtered_list if not is_empty_value(item)]
    return obj


def _titleize(key: str) -> str:
    return key.replace("_", " ").title()


def _json_dump(obj: Any) -> str:
    return json.dumps(filter_empty_fields(obj), indent=2, ensure_ascii=False, sort_keys=True)


def _render_sections(obj: dict[str, Any]) -> str:
    filtered = filter_empty_fields(obj)
    sections: list[str] = []
    for key, value in filtered.items():
        if key == "metadata":
            continue
        title = _titleize(key)
        if key == "diff":
            rendered_value = f"```diff\n{value}\n```"
        elif isinstance(value, (dict, list)):
            rendered_value = f"```json\n{_json_dump(value)}\n```"
        else:
            rendered_value = str(value)
        sections.append(f"## {title}\n\n{rendered_value}")
    return "\n\n".join(sections)


def _render_skills(skills: dict[str, dict[str, Any]] | None) -> str:
    if not skills:
        return ""
    rendered: list[str] = []
    for skill_id, skill in skills.items():
        body = skill.get("body", "")
        description = skill.get("description", "")
        rendered.append(f"## Skill: {skill_id}\n\n{description}\n\n{body}")
    return "\n\n".join(rendered)


class PromptManager:
    def __init__(self, prompts_dir: str | Path):
        self.prompts_dir = Path(prompts_dir)

    def load_template(self, template_name: str) -> str:
        return (self.prompts_dir / template_name).read_text(encoding="utf-8")

    def render(self, template_name: str, context: dict[str, Any]) -> str:
        template = self.load_template(template_name)
        safe_context = filter_empty_fields(context)

        canonical_case = dict(safe_context.get("canonical_case", {}) or {})
        for excluded_field in PROMPT_EXCLUDED_CANONICAL_FIELDS:
            canonical_case.pop(excluded_field, None)

        replacements: dict[str, str] = {
            "canonical_case_sections": _render_sections(canonical_case),
            "skills_sections": _render_skills(safe_context.get("skills")),
            "review_context_model_json": _json_dump(safe_context.get("review_context_model", {})),
            "review_target_location_model_json": _json_dump(
                safe_context.get("review_target_location_model", {})
            ),
            "review_findings_json": _json_dump(safe_context.get("review_findings", {})),
            "validation_errors_json": _json_dump(safe_context.get("validation_errors", [])),
            "schema_name": str(safe_context.get("schema_name", "")),
            "raw_output_text": str(safe_context.get("raw_output", "")),
        }

        for key, value in safe_context.items():
            if key not in replacements:
                if isinstance(value, (dict, list)):
                    replacements[key] = _json_dump(value)
                else:
                    replacements[key] = str(value)

        def replace(match: re.Match[str]) -> str:
            return replacements.get(match.group(1).strip(), "")

        rendered = re.sub(r"{{\s*([a-zA-Z0-9_]+)\s*}}", replace, template)
        return "\n".join(line.rstrip() for line in rendered.splitlines()).strip() + "\n"
