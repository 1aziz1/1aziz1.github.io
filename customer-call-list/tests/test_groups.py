import csv
import sys
from datetime import date
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from pipeline import group_customers  # noqa: E402

CASES = list(csv.DictReader((ROOT / "tests" / "cases.csv").open()))


@pytest.fixture
def db():
    con = duckdb.connect()
    con.execute("create table sales (customer int, day date, amount double)")
    con.executemany("insert into sales values (?, ?, ?)", [(c["customer"], c["day"], c["amount"]) for c in CASES])
    group_customers(con, date(2026, 6, 1))
    return con


def test_every_case_lands_in_the_expected_group(db):
    found = dict(db.execute("select customer, segment from customers").fetchall())
    assert found == {int(c["customer"]): c["expected"] for c in CASES}


def test_two_invoices_on_one_day_are_one_visit(db):
    assert db.execute("select visits, spent from customers where customer = 6").fetchone() == (1, 25)


def test_sales_after_the_chosen_day_are_ignored(db):
    assert db.execute("select visits, spent from customers where customer = 8").fetchone() == (1, 10)


def test_cleaning_drops_cancellations_fees_and_copies(tmp_path):
    raw = tmp_path / "raw.csv"
    raw.write_text("InvoiceNo,StockCode,Description,Quantity,InvoiceDate,UnitPrice,CustomerID,Country\n"
                   "1,10001,A,2,1/5/2011 9:00,5,7,UK\n"
                   "1,10001,A,2,1/5/2011 9:00,5,7,UK\n"          # copy
                   "2,10002,B,100,1/6/2011 9:00,9,7,UK\n"        # cancelled below
                   "C3,10002,B,-100,1/7/2011 9:00,9,7,UK\n"
                   "4,POST,Postage,1,1/8/2011 9:00,18,7,UK\n"    # fee
                   "5,10001,A,1,1/8/2011 9:00,5,,UK\n")          # unknown customer
    con = duckdb.connect()
    con.execute("set variable raw_file = $1", [str(raw)])
    con.execute((ROOT / "clean.sql").read_text())
    assert con.execute("select customer, amount from sales").fetchall() == [(7, 10.0)]
