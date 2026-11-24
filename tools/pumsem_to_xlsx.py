"""품셈 공량 JSON → 엑셀 (프로그램에서 읽는 '품셈공량' 시트 형식).

열: 코드 | 조건 | 명칭 | 단위 | SIZE | 비목 | 자원코드 | 자원명 | 자원단위 | 공량(노무) 또는 수량(기타)
같은 코드+조건의 행들이 일위대가 1건이 된다. 노무(직접노무비) 행의 값은 할증 전 '공량'.
"""
import json
import sys

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

src, dst = sys.argv[1], sys.argv[2]
d = json.load(open(src, encoding="utf-8"))
wb = Workbook()
ws = wb.active
ws.title = "품셈공량"
hdr = ["코드", "조건", "명칭", "단위", "SIZE", "비목", "자원코드", "자원명", "자원단위", "공량/수량"]
ws.append(hdr)
for c in ws[1]:
    c.font = Font(bold=True)
    c.fill = PatternFill("solid", fgColor="DDE6F3")
for it in d["items"]:
    for l in it["labor"]:
        ws.append([it["code"], it["cond"], it["name"], it["unit"], it["size"], "직접노무비", l["rcode"], l["rname"], "MD", l["base"]])
    for o in it["other"]:
        ws.append([it["code"], it["cond"], it["name"], it["unit"], it["size"], o["cls"], o["rcode"], o["rname"], o["unit"], o["qty"]])
for col, w in zip("ABCDEFGHIJ", [11, 8, 52, 6, 7, 11, 12, 34, 8, 10]):
    ws.column_dimensions[col].width = w
ws.freeze_panes = "A2"
wn = wb.create_sheet("확인사항")
wn.append(["파싱·대조 중 확인한 사항 (원문 PDF 대비)"])
for w in d["warnings"]:
    wn.append([w])
wn.column_dimensions["A"].width = 110
wb.save(dst)
print(dst, ws.max_row - 1, "rows")
