from pathlib import Path

from mdcr_agent.skill_loader import load_skill, load_skills


ROOT = Path(__file__).resolve().parents[1]


def test_skill_loading_and_frontmatter():
    skills = load_skills(ROOT / "skills")
    assert "review_context_understanding" in skills
    assert skills["review_context_understanding"]["name"] == "review-context-understanding"
    assert "Purpose" in skills["review_context_understanding"]["body"]


def test_skill_requires_frontmatter_sections():
    skill = load_skill(ROOT / "skills" / "self_check")
    assert skill["description"]
    assert "Failure Handling" in skill["body"]

