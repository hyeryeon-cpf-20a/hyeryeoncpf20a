"""일위대가 DB 조회.

  python -m posco_piping.query 검색 "탄소강관 옥내용접식 40A"
  python -m posco_piping.query 시트
  python -m posco_piping.query 상세 W6311-108 --sheet "배관SPP(옥내용접5K이상)"
"""
import argparse

from .db import connect, find_items, item_detail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["검색", "시트", "상세"])
    ap.add_argument("arg", nargs="?")
    ap.add_argument("--sheet")
    a = ap.parse_args()
    con = connect()
    if a.cmd == "시트":
        for r in con.execute("SELECT sheet, COUNT(*) n FROM ilwi_item GROUP BY sheet ORDER BY MIN(id)"):
            print(f"{r['n']:5d}  {r['sheet']}")
    elif a.cmd == "검색":
        words = (a.arg or "").split()
        rows = find_items(con, sheet=a.sheet)
        for r in rows:
            if all(w in r["name"] for w in words):
                print(f"{r['code']:12s} {r['condition'] or '':6s} {r['name']}  [{r['sheet']}]")
    else:
        for r in find_items(con, code=a.arg, sheet=a.sheet):
            item, lines, factors = item_detail(con, r["id"])
            print(f"\n{item['code']}  {item['name']} {item['spec'] or ''} {item['condition'] or ''}  [{item['sheet']}]")
            for ln in lines:
                print(f"  {ln['res_code'] or '':12s} {ln['res_name'] or '':28s} 공량={ln['base_qty']!s:8s} "
                      f"{ln['unit'] or '':4s} 소요량={ln['qty']}")
            if factors:
                print("  적용변수:", ", ".join(f"{k}={v}" for k, v in factors.items()))


if __name__ == "__main__":
    main()
