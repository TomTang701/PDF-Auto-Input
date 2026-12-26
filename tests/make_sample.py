from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

AMOUNTS = ["$1,234.56", "-25.00", "0.00", "12.34", "($5.25)", "10,000.01",
           "-1,234.00", "0.01", "$99.99", "314.15", "-0.01", "100", "1,001.00",
           "45.67", "-100.01", "$0.50", "2,500.00", "42.00", "-777.77", "8.90",
           "9,999.99", "1.23", "-5.00", "$12.05"]
def create(path):
    c = canvas.Canvas(str(path), pagesize=letter)
    c.setTitle("Synthetic statements - no real financial data")
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, 752, "Date")
    c.drawString(165, 752, "Description")
    c.drawRightString(550, 752, "Amount")
    c.setFont("Helvetica", 11)
    for i, amount in enumerate(AMOUNTS, 1):
        y = 730 - (i - 1) * 25
        c.drawString(50, y, f"2026-01-{i:02d}")
        c.drawString(165, y, f"Example transaction {i:02d}")
        c.drawRightString(550, y, amount)
    c.showPage()
    c.showPage()  # blank page, no selectable text
    c.save()

if __name__ == '__main__':
    create(Path(__file__).resolve().parents[1] / "samples" / "synthetic_statement.pdf")
