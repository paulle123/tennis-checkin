"""Builds the day's attendance file with openpyxl."""
from io import BytesIO

from openpyxl import Workbook

HEADERS = ["Date", "Group", "Name", "UTR", "Present"]
FORMULA_STARTS = ("=", "+", "-", "@")


def write_text(cell, text):
    """Store text exactly as typed, so Excel never runs it as a formula."""
    cell.value = text
    cell.data_type = "s"  # openpyxl would mark "=..." as a formula
    if text.startswith(FORMULA_STARTS):
        cell.quotePrefix = True  # stays text even if someone edits the cell


def build_workbook(day, group, rows):
    """Return an .xlsx file in memory. Each row has name, utr and present."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Attendance"
    sheet.append(HEADERS)
    for number, row in enumerate(rows, start=2):
        write_text(sheet.cell(number, 1), day)
        write_text(sheet.cell(number, 2), group)
        write_text(sheet.cell(number, 3), row["name"])
        sheet.cell(number, 4, row["utr"]).number_format = "0.00"
        write_text(sheet.cell(number, 5), "Yes" if row["present"] else "No")
    for column, width in {"A": 12, "B": 12, "C": 28}.items():
        sheet.column_dimensions[column].width = width

    file = BytesIO()
    workbook.save(file)
    file.seek(0)
    return file
