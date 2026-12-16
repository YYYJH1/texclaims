"""Run the examples quoted in the documentation and check package metadata."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples" / "demo"
PAGES = ["README.md", "README.zh-CN.md"]
REFERENCE = (ROOT / "docs" / "ledger.md").read_text(encoding="utf-8")


def _run(*args: str, cwd: Path = DEMO) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", "-m", "texclaims.cli", *args],
        cwd=cwd, capture_output=True, text=True,
        env={"PYTHONPATH": str(ROOT / "src"), "PATH": "/usr/bin:/bin"},
    )


def _quoted_output(text, command):
    block = re.search(r"```console\n\$ " + re.escape(command) + r"\n(.*?)\n```", text, re.S)
    assert block, f"missing example for {command}"
    return block.group(1).splitlines()


def _example_ledger(text):
    block = re.search(r"```yaml\n(version: 1\n.*?)\n```", text, re.S)
    assert block, "missing ledger example"
    return block.group(1)


@pytest.mark.parametrize("page", PAGES)
def test_readme_example_checks_both_occurrences(page, tmp_path):
    text = (ROOT / page).read_text(encoding="utf-8")
    work = tmp_path / "demo"
    shutil.copytree(DEMO, work)
    (work / "minimal.yaml").write_text(_example_ledger(text), encoding="utf-8")
    args = ("check", "--ledger", "minimal.yaml")
    clean = _run(*args, cwd=work)
    assert clean.returncode == 0
    assert len(clean.stdout.splitlines()) == 2

    paper = work / "paper.tex"
    original = paper.read_text(encoding="utf-8")
    phrase = "FastCache improves end-to-end throughput by 12.7"
    assert original.count(phrase) == 1
    paper.write_text(original.replace(phrase, phrase.replace("12.7", "13.7")), encoding="utf-8")
    full = _run("check", cwd=work)
    minimal = _run(*args, cwd=work)
    assert full.returncode == minimal.returncode == 1
    excerpt = minimal.stdout.splitlines()
    assert excerpt == full.stdout.splitlines()[:2]
    assert _quoted_output(text, "texclaims check") == excerpt + full.stderr.splitlines()


def test_reference_ledger_runs_on_demo(tmp_path):
    work = tmp_path / "demo"
    shutil.copytree(DEMO, work)
    (work / "claims.yaml").write_text(_example_ledger(REFERENCE), encoding="utf-8")
    scan = _run("scan", "--strict", cwd=work)
    assert scan.returncode == 0, scan.stderr
    assert _run("generate", "--check", cwd=work).returncode == 0


def test_reference_scan_strict_matches_real_output(tmp_path):
    work = tmp_path / "demo"
    shutil.copytree(DEMO, work)
    paper = work / "paper.tex"
    original = paper.read_text(encoding="utf-8")
    insert, before = "Throughput reached 8123 QPS. ", "All intervals use"
    assert insert in REFERENCE and before in REFERENCE
    assert original.count(before) == 1
    paper.write_text(original.replace(before, insert + before), encoding="utf-8")
    result = _run("scan", "--ledger", "claims.yaml", "--strict", cwd=work)
    assert result.returncode == 1
    records = [line for line in result.stdout.splitlines() if not line.startswith("PASS ")]
    quoted = _quoted_output(REFERENCE, "texclaims scan --ledger claims.yaml --strict")
    assert quoted == records + result.stderr.splitlines()


def test_reference_multifile_regions():
    block = re.search(r"```yaml\n(documents: .*?\nscan:\n.*?)\n```", REFERENCE, re.S)
    assert block, "missing multi-file example"
    example = yaml.safe_load(block.group(1))
    assert {region["file"] for region in example["scan"]["regions"]} == set(example["documents"])


def test_reference_json_summary_matches_real_output():
    (summary,) = _quoted_output(REFERENCE, "texclaims check --json | jq -c '.summary'")
    result = _run("check", "--json")
    assert result.returncode == 0
    assert json.loads(summary) == json.loads(result.stdout)["summary"]


@pytest.mark.parametrize("page", PAGES)
def test_readme_links_to_existing_files(page):
    text = (ROOT / page).read_text(encoding="utf-8")
    links = re.findall(r"https://github.com/YYYJH1/texclaims/(?:blob|tree)/main/([^#)]+)", text)
    assert "docs/ledger.md" in links and "examples/demo" in links
    for link in links:
        assert (ROOT / link).exists(), link


def test_reference_skill_install_preserves_the_named_directory(tmp_path):
    assert "`skills/texclaims/`" in REFERENCE
    assert "`.claude/skills/`" in REFERENCE
    installed = tmp_path / ".claude" / "skills" / "texclaims"
    shutil.copytree(ROOT / "skills" / "texclaims", installed)
    assert (installed / "SKILL.md").is_file()


def test_full_schema_is_a_visible_linkable_heading():
    text = (ROOT / "docs" / "ledger.md").read_text(encoding="utf-8")
    assert "\n## Full schema (version 1)\n\n```yaml\nversion: 1" in text
    assert "<summary>" not in text
    assert "<details>" not in text


def test_python_classifiers_match_the_ci_matrix_in_both_directions():
    if sys.version_info >= (3, 11):
        import tomllib
    else:
        # Python 3.10 lacks tomllib; pytest already requires tomli there.
        # Reuse it so the metadata guard runs on the oldest supported Python.
        import tomli as tomllib

    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    classifiers = {
        match.group(1) for entry in project["classifiers"]
        if (match := re.fullmatch(r"Programming Language :: Python :: (\d+\.\d+)", entry))
    }
    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    tested = set(workflow["jobs"]["test"]["strategy"]["matrix"]["python-version"])
    assert classifiers == tested
    # PyPI wheel tags for Python 3.10+, checked in September 2026. Keep them
    # local: testing an install floor must not depend on PyPI being reachable.
    # A new floor needs its own verified entry, not an assumed future wheel.
    wheel_pythons = {
        "6.0": {f"3.{minor}" for minor in range(10, 12)},
        "6.0.1": {f"3.{minor}" for minor in range(10, 13)},
        "6.0.2": {f"3.{minor}" for minor in range(10, 14)},
        "6.0.3": {f"3.{minor}" for minor in range(10, 15)},
    }
    assert len(project["dependencies"]) == 1
    requirement = re.fullmatch(r"PyYAML>=(\d+(?:\.\d+)+)", project["dependencies"][0])
    assert requirement, "keep PyYAML as the only runtime dependency, with a floor and no ceiling"
    floor = requirement.group(1)
    assert floor in wheel_pythons, f"verify and record the wheel tags for PyYAML {floor}"
    missing = classifiers - wheel_pythons[floor]
    assert not missing, f"PyYAML {floor} lacks wheels for {missing}"


def test_version_is_stated_once():
    """The version lived in three hand-kept copies; pyproject now derives it
    from __init__, and this keeps CITATION.cff honest too."""
    from texclaims import __version__
    cff = yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))
    assert cff["version"] == __version__


@pytest.mark.parametrize("name", ["ci.yml", "publish.yml"])
def test_workflow_actions_use_full_commit_pins_with_version_comments(name):
    text = (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")
    workflow = yaml.safe_load(text)
    refs = [step["uses"] for job in workflow["jobs"].values()
            for step in job.get("steps", []) if "uses" in step]
    assert refs
    for ref in refs:
        # Mutable tags can change the code that receives the publishing job's
        # OIDC permission. Keep full pins, with a readable version for updates.
        assert re.fullmatch(r"[^@\s]+@[0-9a-f]{40}", ref), ref
        assert re.search(re.escape(ref) + r"\s+# v\d+\.\d+\.\d+\s*$", text, re.M), ref


def test_changelog_has_the_current_version_heading_and_link():
    from texclaims import __version__
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## [{__version__}]" in text
    assert f"\n[{__version__}]:" in text
