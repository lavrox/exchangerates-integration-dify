"""The YAML files must agree with each other and with the Python files they name."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load(rel):
    return yaml.safe_load((ROOT / rel).read_text())


def test_manifest_points_at_real_files():
    manifest = load("manifest.yaml")
    assert manifest["privacy"] == "PRIVACY.md" and (ROOT / "PRIVACY.md").exists()
    assert (ROOT / "_assets" / manifest["icon"]).exists()
    assert (ROOT / manifest["plugins"]["tools"][0]).exists()
    assert manifest["repo"].startswith("https://github.com/")


def test_provider_lists_every_tool_file_and_each_has_code():
    provider = load("provider/exchangerates_dev.yaml")
    assert (ROOT / provider["extra"]["python"]["source"]).exists()
    on_disk = sorted(p.name for p in (ROOT / "tools").glob("*.yaml"))
    assert sorted(Path(t).name for t in provider["tools"]) == on_disk
    for rel in provider["tools"]:
        tool = load(rel)
        assert (ROOT / tool["extra"]["python"]["source"]).exists()
        assert tool["identity"]["name"] == Path(rel).stem
        for p in tool["parameters"]:
            assert p["form"] == "llm" and p["llm_description"] and p["human_description"]["en_US"]


def test_banned_words_absent():
    text = "\n".join(
        p.read_text().lower()
        for p in ROOT.rglob("*")
        if p.suffix in {".md", ".yaml", ".py"}
        and ".git" not in p.parts
        and "tests" not in p.parts
        and ".venv" not in p.parts
    )
    for word in ("cheapest", "real-time", "real time"):
        assert word not in text, word
