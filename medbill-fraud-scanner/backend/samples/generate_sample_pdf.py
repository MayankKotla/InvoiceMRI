"""Generates samples/sample_bill.pdf from samples/sample_bill.txt so the team
has a ready-to-upload synthetic test bill (with planted anomalies: a
duplicated CBC charge, an over-quantity IV saline line, and an overpriced
facility fee) without needing a real patient document.

Run with: python samples/generate_sample_pdf.py
"""
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

SAMPLES_DIR = Path(__file__).resolve().parent
TXT_PATH = SAMPLES_DIR / "sample_bill.txt"
PDF_PATH = SAMPLES_DIR / "sample_bill.pdf"


def generate() -> None:
    lines = TXT_PATH.read_text().splitlines()
    c = canvas.Canvas(str(PDF_PATH), pagesize=letter)
    c.setFont("Courier", 9)
    x, y = 0.6 * inch, 10.2 * inch
    for line in lines:
        if y < 0.6 * inch:
            c.showPage()
            c.setFont("Courier", 9)
            y = 10.2 * inch
        c.drawString(x, y, line)
        y -= 14
    c.save()
    print(f"Wrote {PDF_PATH}")


if __name__ == "__main__":
    generate()
