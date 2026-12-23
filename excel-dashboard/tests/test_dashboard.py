"""Compare the workbook with the same totals computed in pandas."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from openpyxl import load_workbook

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from prep import d  # noqa: E402

BOOK = ROOT / "Sales_Dashboard_Sample.xlsx"
CASES = [
    ({}, d),
    ({"E6": "Lunch & picnic"}, d[d.category == "Lunch & picnic"]),
    ({"B6": "France", "H6": "umbrella"}, d[(d.Country == "France") & d.name.str.contains("umbrella", case=False)]),
    ({"H6": "Rabbit night light"}, d[d.name == "Rabbit night light"]),
    ({"K6": "Customer 12731"}, d[d.customer == "Customer 12731"]),
    ({"K6": "Customer 12731", "B6": "Germany"}, d[:0]),
]


def compare(path, x):
    book = load_workbook(path, data_only=True)
    dash, work = book["Dashboard"], book["Workings"]
    assert dash["B10"].value == pytest.approx(x.amount.sum(), abs=0.01)
    assert dash["E10"].value == x.invoice.nunique()
    assert dash["J10"].value == x.customer.nunique()
    assert dash["L10"].value == x.Quantity.sum()
    for column, first, last, key in (("B", 39, 49, "name"), ("F", 39, 49, "customer"), ("J", 20, 32, "category")):
        shown = [v for i in range(first, last) if (v := work[f"{column}{i}"].value)]
        expected = x.groupby(key).amount.sum().sort_values(ascending=False)[: last - first]
        assert shown == pytest.approx(list(expected), abs=0.01)
    for sheet in book:
        for row in sheet.iter_rows(values_only=True):
            assert not any(isinstance(v, str) and v.startswith("#") for v in row)


def test_saved_numbers():
    compare(BOOK, d)


@pytest.mark.skipif(not shutil.which("soffice"), reason="needs LibreOffice to recalculate")
@pytest.mark.parametrize("cells, expected", CASES)
def test_filters(tmp_path, cells, expected):
    book = load_workbook(BOOK)
    for cell, value in cells.items():
        book["Dashboard"][cell] = value
    book.save(tmp_path / "t.xlsx")
    subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", tmp_path / "out", tmp_path / "t.xlsx"], check=True)
    compare(tmp_path / "out" / "t.xlsx", expected)
