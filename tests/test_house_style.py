"""The header marks in web/house-style/ are unchanged copies of the house style files (guide/03-logo.md)."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HS = Path.home() / "Sandbox" / "house_style" / "assets"
COPIES = {"lockup-single-white.svg": HS / "lockup" / "svg", "duck-white.svg": HS / "logo" / "svg"}


@pytest.mark.parametrize("name", sorted(COPIES))
def test_mark_is_a_copy(name):
    ours = ROOT / "web" / "house-style" / name
    assert ours.is_file(), f"missing web/house-style/{name}"
    src = COPIES[name] / name
    if not src.is_file():
        pytest.skip("house_style is not on this machine")
    assert ours.read_bytes() == src.read_bytes(), f"web/house-style/{name} differs from house_style: copy it again"


def test_header_uses_the_marks():
    head = (ROOT / "web" / "header.tmpl.html").read_text()
    assert 'src="house-style/lockup-single-white.svg"' in head and 'src="house-style/duck-white.svg"' in head
