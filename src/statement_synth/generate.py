from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fpdf import FPDF

from statement_synth._locales import get_locale


_SYNTHETIC_LABEL = "SYNTHETIC / NOT A REAL STATEMENT"


class _StatementPDF(FPDF):
    def __init__(self, bank_name: str, *, dense: bool) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self._bank_name = bank_name
        self._dense = dense

    def header(self) -> None:
        self.set_font("Helvetica", "B", 12 if self._dense else 14)
        self.cell(0, 6 if self._dense else 8, self._bank_name, new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(180, 0, 0)
        self.cell(0, 7, _SYNTHETIC_LABEL, new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)

    def footer(self) -> None:
        self.set_y(-13)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 5, _SYNTHETIC_LABEL, new_x="LMARGIN", new_y="NEXT")


@dataclass
class Txn:
    day: date
    description: str
    debit: float | None
    credit: float | None
    balance: float


FAKE_DESCRIPTIONS = [
    "POS PURCHASE EXAMPLE MART",
    "ACH PAYROLL DEPOSIT",
    "ONLINE TRANSFER",
    "ATM WITHDRAWAL",
    "UTILITY PAYMENT",
    "CARD 4532 RETAIL",
    "INTEREST CREDIT",
    "FEE MONTHLY SERVICE",
]


def _money(n: float, prefix: str) -> str:
    return f"{prefix}{n:,.2f}"


def build_transactions(pages: int, rows: int, seed: int, *, locale: str = "en") -> list[Txn]:
    descriptions = get_locale(locale).descriptions or FAKE_DESCRIPTIONS
    rng = random.Random(seed)
    start = date(2026, 1, 2)
    balance = rng.uniform(8000, 20000)
    out: list[Txn] = []
    for i in range(pages * rows):
        day = start + timedelta(days=i % 28)
        desc = rng.choice(descriptions)
        if rng.random() < 0.55:
            debit = round(rng.uniform(5, 420), 2)
            credit = None
            balance -= debit
        else:
            credit = round(rng.uniform(20, 1500), 2)
            debit = None
            balance += credit
        out.append(Txn(day, desc, debit, credit, round(balance, 2)))
    return out


def write_pdf(
    path: Path,
    *,
    pages: int = 1,
    rows: int = 10,
    seed: int = 42,
    bank_name: str = "Example National Bank",
    layout: str = "standard",
    locale: str = "en",
) -> Path:
    if layout not in {"standard", "dense"}:
        raise ValueError("layout must be 'standard' or 'dense'")

    dense = layout == "dense"
    detail_height = 5 if dense else 6
    table_header_size = 8 if dense else 9
    table_header_height = 6 if dense else 7
    row_font_size = 7 if dense else 8
    row_height = 5 if dense else 6

    pack = get_locale(locale)
    txns = build_transactions(pages, rows, seed, locale=locale)
    pdf = _StatementPDF(bank_name, dense=dense)
    # Keep metadata stable so identical inputs produce identical PDFs.
    pdf.set_creation_date(datetime(2026, 1, 1, tzinfo=timezone.utc))
    pdf.set_auto_page_break(auto=True, margin=15)

    for page_idx in range(pages):
        pdf.add_page()
        pdf.set_font("Helvetica", size=10)
        pdf.cell(0, detail_height, "Account name: Alex Example", new_x="LMARGIN", new_y="NEXT")
        pdf.cell(0, detail_height, "Account number: ****-****-1234", new_x="LMARGIN", new_y="NEXT")
        pdf.cell(
            0,
            detail_height,
            f"Statement seed: {seed}  |  Page {page_idx + 1}/{pages}",
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.ln(2 if dense else 3)

        pdf.set_font("Helvetica", "B", table_header_size)
        for label, width in [
            ("Date", 22),
            ("Description", 85),
            ("Debit", 25),
            ("Credit", 25),
            ("Balance", 28),
        ]:
            pdf.cell(width, table_header_height, label, border=1)
        pdf.ln()

        pdf.set_font("Helvetica", size=row_font_size)
        chunk = txns[page_idx * rows : (page_idx + 1) * rows]
        for txn in chunk:
            pdf.cell(22, row_height, txn.day.strftime(pack.date_format), border=1)
            pdf.cell(85, row_height, txn.description[:42], border=1)
            pdf.cell(
                25,
                row_height,
                _money(txn.debit, pack.currency_prefix) if txn.debit is not None else "",
                border=1,
            )
            pdf.cell(
                25,
                row_height,
                _money(txn.credit, pack.currency_prefix) if txn.credit is not None else "",
                border=1,
            )
            pdf.cell(28, row_height, _money(txn.balance, pack.currency_prefix), border=1)
            pdf.ln()

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(path))
    return path
