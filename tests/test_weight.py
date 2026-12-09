import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE_BUDGET = 61440   # gzip total of html + css + js + svg
FONT_BUDGET = 35000   # woff2 total


def test_page_weight():
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "weight.py"), str(ROOT / "web")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    sys.path.insert(0, str(ROOT))
    from tools.weight import measure
    page, fonts = measure(ROOT / "web")
    assert (ROOT / "web" / "index.html").is_file()
    assert 0 < page <= PAGE_BUDGET
    assert 0 < fonts <= FONT_BUDGET
