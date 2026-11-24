"""일위대가 엑셀(.xls) → SQLite 가져오기.

사용법: python -m posco_piping.import_ilwi <일위대가.xls> --name "일위대가 2015" --year 2015
"""
import argparse
import re
from pathlib import Path

import xlrd

from .db import connect, DEFAULT_DB

SKIP_SHEETS = {"표지", "일위대가목차", "매크로", "Sheet2"}
# 열 위치 (원본 양식 기준): A코드 B명칭 D규격 I조건/비목 N공량 O단위 P소요량 Q단가 R금액 S비목계 T총계
A, B, C, D, I, N, O, P, Q, R, S, T = 0, 1, 2, 3, 8, 13, 14, 15, 16, 17, 18, 19
FACTOR_RE = re.compile(r"^([A-Z]\d{2})=$")


def _v(sh, r, c):
    if c >= sh.ncols:
        return None
    x = sh.cell_value(r, c)
    if isinstance(x, str):
        x = x.strip()
        return x or None
    return x


def _num(x):
    return x if isinstance(x, (int, float)) else None


def _is_header(sh, r):
    return _v(sh, r, N) == "공량" or (_v(sh, r, O) == "단위" and _v(sh, r, P) == "소요량")


def parse_sheet(sh):
    items, cur = [], None
    for r in range(sh.nrows):
        if _is_header(sh, r):
            code = _v(sh, r, A)
            cur = {
                "code": str(code) if code is not None else "",
                "name": _v(sh, r, B) or "",
                "spec": _v(sh, r, D),
                "condition": _v(sh, r, I),
                "row": r + 1, "lines": [], "factors": {},
                "total": None, "note": None, "total_note": None,
            }
            items.append(cur)
            continue
        if cur is None:
            continue
        a, b = _v(sh, r, A), _v(sh, r, B)
        if a is None and b is None:
            continue
        is_factor_row = a == "제적용변수" or (a is None and isinstance(b, str) and FACTOR_RE.match(b))
        if is_factor_row:
            for kc in range(B, 13, 2):  # B/C, D/E, F/G ... 쌍
                k = _v(sh, r, kc)
                if isinstance(k, str) and FACTOR_RE.match(k):
                    cur["factors"][k[:-1]] = _num(_v(sh, r, kc + 1))
            if _v(sh, r, S) is not None:
                cur["note"] = str(_v(sh, r, S))
                cur["total_note"] = _num(_v(sh, r, T))
            continue
        res_code = a
        if isinstance(res_code, float) and res_code.is_integer():
            res_code = str(int(res_code))
        cur["lines"].append({
            "res_code": None if res_code is None else str(res_code),
            "res_name": b,
            "cost_class": _v(sh, r, I),
            "base_qty": _num(_v(sh, r, N)),
            "unit": _v(sh, r, O),
            "qty": _num(_v(sh, r, P)),
            "unit_price": _num(_v(sh, r, Q)),
            "amount": _num(_v(sh, r, R)),
            "subtotal": _num(_v(sh, r, S)),
        })
        if _num(_v(sh, r, T)) is not None:
            cur["total"] = _num(_v(sh, r, T))
    return items


def import_file(xls_path, name, year, db_path=DEFAULT_DB):
    book = xlrd.open_workbook(str(xls_path), on_demand=True)
    con = connect(db_path)
    with con:
        old = con.execute("SELECT id FROM source WHERE name=?", (name,)).fetchall()
        for row in old:  # 같은 이름이면 덮어쓰기
            sid = row["id"]
            con.execute("DELETE FROM ilwi_factor WHERE item_id IN (SELECT id FROM ilwi_item WHERE source_id=?)", (sid,))
            con.execute("DELETE FROM ilwi_line WHERE item_id IN (SELECT id FROM ilwi_item WHERE source_id=?)", (sid,))
            con.execute("DELETE FROM ilwi_item WHERE source_id=?", (sid,))
            con.execute("DELETE FROM source WHERE id=?", (sid,))
        sid = con.execute("INSERT INTO source(name, year, file_name) VALUES (?,?,?)",
                          (name, year, Path(xls_path).name)).lastrowid
        stats = {}
        for sname in book.sheet_names():
            if sname in SKIP_SHEETS:
                continue
            items = parse_sheet(book.sheet_by_name(sname))
            stats[sname] = len(items)
            for seq, it in enumerate(items, 1):
                iid = con.execute(
                    "INSERT INTO ilwi_item(source_id, sheet, seq, code, pum_code, name, spec, condition,"
                    " subtotal_note, total, total_with_note, src_row) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (sid, sname.strip(), seq, it["code"], it["code"].replace("-", ""), it["name"],
                     it["spec"], it["condition"], it["note"], it["total"], it["total_note"], it["row"])).lastrowid
                for ls, ln in enumerate(it["lines"], 1):
                    con.execute(
                        "INSERT INTO ilwi_line(item_id, seq, res_code, res_name, cost_class, base_qty, unit,"
                        " qty, unit_price, amount, subtotal) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (iid, ls, ln["res_code"], ln["res_name"], ln["cost_class"], ln["base_qty"],
                         ln["unit"], ln["qty"], ln["unit_price"], ln["amount"], ln["subtotal"]))
                for k, v in it["factors"].items():
                    con.execute("INSERT OR REPLACE INTO ilwi_factor VALUES (?,?,?)", (iid, k, v))
    return stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xls")
    ap.add_argument("--name", required=True)
    ap.add_argument("--year", type=int)
    ap.add_argument("--db", default=str(DEFAULT_DB))
    a = ap.parse_args()
    stats = import_file(a.xls, a.name, a.year, a.db)
    for k, v in stats.items():
        print(f"{v:5d}  {k}")
    print(f"합계 {sum(stats.values())}건 → {a.db}")


if __name__ == "__main__":
    main()
