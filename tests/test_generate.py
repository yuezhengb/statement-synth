import re
from pathlib import Path

import pytest
from fpdf import FPDF

from statement_synth.cli import main
from statement_synth.generate import build_transactions, write_pdf


def test_build_transactions_reproducible():
    a = build_transactions(1, 5, seed=7)
    b = build_transactions(1, 5, seed=7)
    assert [(t.day, t.description, t.debit, t.credit, t.balance) for t in a] == [
        (t.day, t.description, t.debit, t.credit, t.balance) for t in b
    ]


def test_write_pdf(tmp_path: Path):
    out = write_pdf(tmp_path / "x.pdf", pages=1, rows=3, seed=1)
    assert out.exists()
    assert out.stat().st_size > 500


def test_dense_layout_is_reproducible(tmp_path: Path):
    first = write_pdf(tmp_path / "first.pdf", rows=5, seed=7, layout="dense")
    second = write_pdf(tmp_path / "second.pdf", rows=5, seed=7, layout="dense")

    assert first.read_bytes() == second.read_bytes()


def test_cli_locale_is_reproducible(tmp_path: Path):
    def generate(name: str, *locale: str) -> bytes:
        path = tmp_path / f"{name}.pdf"
        assert main(["--seed", "7", "--rows", "5", "--out", str(path), *locale]) == 0
        return path.read_bytes()

    zh_first = generate("zh-first", "--locale", "zh_CN")
    assert zh_first == generate("zh-second", "--locale", "zh_CN")
    en_default = generate("en-default")
    assert en_default == generate("en-explicit", "--locale", "en")
    assert en_default != zh_first


@pytest.mark.parametrize(
    ("locale", "date_text", "currency"),
    [("en", b"2026-01-02", b""), ("zh_CN", b"2026/01/02", b"\xa5")],
)
def test_locale_text_and_labels_on_all_pages(tmp_path, monkeypatch, locale, date_text, currency):
    original_init = FPDF.__init__

    def uncompressed(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        self.set_compression(False)

    monkeypatch.setattr(FPDF, "__init__", uncompressed)
    path = write_pdf(tmp_path / "synthetic.pdf", pages=2, rows=50, seed=7, locale=locale)
    content = path.read_bytes()
    pages = len(re.findall(rb"/Type /Page\b", content))
    assert pages > 2  # There are physical pages created by automatic overflow.
    assert content.count(b"SYNTHETIC / NOT A REAL STATEMENT") == 2 * pages
    assert date_text in content
    if currency:
        assert currency in content
        assert b"XUNI" in content
