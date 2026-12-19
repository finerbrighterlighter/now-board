"""The header marks in station/house-style/ are unchanged copies of the house style files (guide/03-logo.md)."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HS = Path.home() / "Sandbox" / "house_style" / "assets"
COPIES = {"lockup-single-white.svg": HS / "lockup" / "svg", "duck-white.svg": HS / "logo" / "svg"}


@pytest.mark.parametrize("name", sorted(COPIES))
def test_mark_is_a_copy(name):
    ours = ROOT / "station" / "house-style" / name
    assert ours.is_file(), f"missing station/house-style/{name}"
    src = COPIES[name] / name
    if not src.is_file():
        pytest.skip("house_style is not on this machine")
    assert ours.read_bytes() == src.read_bytes(), f"station/house-style/{name} differs from house_style: copy it again"


def test_pages_inline_the_marks():
    for page in ("index.html", "hall.html"):
        html = (ROOT / "web" / page).read_text()
        assert '<svg class="lk" aria-hidden="true"' in html and '<svg class="dk" aria-hidden="true"' in html, page
        assert "<!--MARK:" not in html, page
