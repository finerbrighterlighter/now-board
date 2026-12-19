"""Dead code guard: JS functions that no fixed-time scenario runs (tools/coverage.mjs). Skips where node or puppeteer
is missing. About 75 s."""
import json
import pathlib
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
NODE = pathlib.Path.home() / ".config/nvm/versions/node/v25.9.0/bin/node"
PUPPETEER = pathlib.Path.home() / "Sandbox/duck_station/web/node_modules/puppeteer"
MARGIN, SLACK = 1.02, 128  # bytes; SLACK is about one small function, so tiny run-to-run changes do not fail


@pytest.fixture(scope="module")
def report(tmp_path_factory):
    if not NODE.exists() or not PUPPETEER.exists():
        pytest.skip("node or puppeteer is not on this machine")
    out = tmp_path_factory.mktemp("cov") / "coverage.json"
    r = subprocess.run([str(NODE), str(ROOT / "tools" / "coverage.mjs"), "--json", str(out), "--top", "10"],
                       capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout + r.stderr
    return json.loads(out.read_text()), r.stdout


def test_scenarios_run_without_page_errors(report):
    rep, _ = report
    assert len(rep["scenarios"]) >= 15 and rep["errors"] == []


def test_never_run_bytes_do_not_grow(report):
    rep, text = report
    base = json.loads((ROOT / "tests" / "coverage_baseline.json").read_text())["files"]
    assert set(rep["files"]) == set(base), "a script came or went: update tests/coverage_baseline.json"
    over = {f: (v["unallowed"], base[f]) for f, v in rep["files"].items() if v["unallowed"] > base[f] * MARGIN + SLACK}
    assert not over, f"never-run bytes (now, baseline) grew: {over}\n{text}"


def test_allow_list_has_no_stale_entries_and_gives_reasons(report):
    rep, _ = report
    assert rep["stale_allow"] == [], "these allowed functions no longer exist: remove them from tests/coverage_allow.json"
    allow = json.loads((ROOT / "tests" / "coverage_allow.json").read_text())
    assert all(a.get("reason") for a in allow)
