from pathlib import Path

from mdcr_agent.config_loader import build_generation_config, get_model_profile


ROOT = Path(__file__).resolve().parents[1]


def test_model_profile_loading():
    profile = get_model_profile(ROOT / "config", "mock")
    assert profile["provider"] == "mock"
    assert profile["model"] == "mock-reviewer"


def test_generation_overrides():
    profile, generation = build_generation_config(
        ROOT / "config",
        model_profile_name="mock",
        model_override="mock-v2",
        temperature=0.3,
        max_tokens=99,
    )
    assert profile["model"] == "mock-v2"
    assert generation["temperature"] == 0.3
    assert generation["max_tokens"] == 99

