"""Runs tests/browser_smoke.mjs against web/ in a real headless Chromium. Skips where node or chromium is missing."""
import json
import pathlib
import shutil
import socket
import subprocess
import sys
import tempfile
import time

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
NODE = pathlib.Path.home() / ".config/nvm/versions/node/v25.9.0/bin/node"


def _port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.mark.skipif(not NODE.exists() or not shutil.which("chromium"), reason="node or chromium is not on this machine")
def test_station_page_in_a_browser():
    with tempfile.TemporaryDirectory() as d:
        site = pathlib.Path(d) / "web"
        shutil.copytree(ROOT / "web", site)
        fx = ROOT / "tests" / "fixtures"
        shutil.copy(fx / "browser_board.json", site / "board.json")
        shutil.copy(fx / "now.json", site / "now.json")
        port = _port()
        srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "-b", "127.0.0.1", "-d", str(site)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            time.sleep(0.5)
            r = subprocess.run([str(NODE), str(ROOT / "tests" / "browser_smoke.mjs"), f"http://127.0.0.1:{port}"],
                               capture_output=True, text=True, timeout=120)
        finally:
            srv.terminate()
        assert r.returncode == 0, r.stdout + r.stderr
