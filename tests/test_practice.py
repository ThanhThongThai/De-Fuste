"""Optional, external Hack4Biz reference set. Never read it in application code."""
import csv
import os
from pathlib import Path

import pytest

from finance.engine import CASES, PRODUCTS, summary
from finance.rules import evaluate, in_scope


directory = os.environ.get("VK_PRACTICE", "").strip()
if not directory:
    pytest.skip("Đặt VK_PRACTICE để đối chiếu tập luyện tập của BTC.", allow_module_level=True)


def read_reference(name):
    path = Path(directory) / name
    if not path.is_file():
        raise pytest.UsageError(f"VK_PRACTICE thiếu {name}. Hãy chọn thư mục practice_set của BTC.")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


cash = read_reference("practice_t1_cashflow.csv")
eligible = read_reference("practice_t1_eligibility.csv")


def test_complete_reference_set():
    ids = {r["case_id"] for r in cash}
    pairs = {(r["case_id"], r["ma_san_pham"]) for r in eligible}
    assert len(cash) == len(ids) == 50
    assert len(eligible) == len(pairs) == 684
    assert pairs == {
        (case, code) for case in ids for code, product in PRODUCTS.items()
        if in_scope(CASES[case], product)
    }


@pytest.mark.parametrize("row", cash, ids=lambda r: r["case_id"])
def test_cash(row):
    result = summary(row["case_id"])
    assert (result["minimum"], result["low"], result["first"]) == (
        int(row["so_du_thap_nhat_vnd"]),
        int(row["tuan_so_du_thap_nhat"]),
        int(row["tuan_am_dau_tien"] or 0) or None,
    )


@pytest.mark.parametrize("row", eligible, ids=lambda r: f"{r['case_id']}-{r['ma_san_pham']}")
def test_eligibility_and_reason(row):
    case, product = CASES[row["case_id"]], PRODUCTS[row["ma_san_pham"]]
    assert in_scope(case, product)
    assert evaluate(case, product, False) == (int(row["phu_hop"]), row["ly_do"])
