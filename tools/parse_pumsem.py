"""표준품셈(W63 배관) PDF 텍스트 → 공량 JSON.

사용: pdftotext -layout 품셈.pdf w63.txt
      python tools/parse_pumsem.py w63.txt data/posco.db data/pumsem_2025.json

- W6311/W6312(설치), W6351/W6352(철거): 옥내/옥외 × 용접식/나사식, 5K이상(플랜트직종)·5K미만(일반직종)
- W6315~W6322(VALVE/FITTING/FLANGE 취부), W6331(OIL FLUSHING), W6340(산세), W6342(PP), W6343(FRP)
- 비노무 행(소모자재·지급임차료 등)은 같은 코드의 기존 일위대가(2015)에서 가져오고, 없으면 기본값.
"""
import json
import re
from pathlib import Path
import sqlite3
import sys

# 직종 → 노임 코드, 편집본 PDF 오타 수정값은 data/pumsem_config.json (기밀, git 제외)
_CFG = json.load(open(Path(__file__).resolve().parent.parent / "data" / "pumsem_config.json", encoding="utf-8"))
TRADE = _CFG["TRADE"]
CORRECTIONS = {(c, n): (v, why) for c, n, v, why in _CFG["CORRECTIONS"]}
LOW = {"플랜트용접공": "용접공(일반)", "플랜트배관공": "배관공"}  # 5K미만 직종 변경 (R03, R04)
POS = {1: ("옥내", "용접식"), 2: ("옥내", "나사식"), 3: ("옥외", "용접식"), 4: ("옥외", "나사식")}

PIPE_SPEC = {
    "W6311": ("PLANT배관 탄소강관(SPP)", False, [["플랜트용접공", "플랜트배관공", "특별인부"], ["플랜트배관공", "플랜트용접공", "특별인부"]]),
    "W6312": ("PLANT배관 SCH40", False, [["플랜트용접공", "플랜트배관공", "특별인부"], ["플랜트배관공", "플랜트용접공", "특별인부"]]),
    "W6351": ("PLANT배관 철거 탄소강관(SPP)", True, [["특별인부", "배관공", "용접공(일반)"], ["특별인부", "배관공", "용접공(일반)"]]),
    "W6352": ("PLANT배관 철거 SCH40", True, [["특별인부", "배관공", "용접공(일반)"], ["특별인부", "배관공", "용접공(일반)"]]),
}
PAIR_SPEC = {  # 코드: (명칭, [주직종, 보조직종], 단위)
    "W6315": ("VALVE취부(SCREWED)", ["플랜트배관공", "특별인부"], "개"),
    "W6316": ("VALVE취부(WELDED-BACK SCREWED)", ["플랜트배관공", "특별인부"], "개"),
    "W6317": ("VALVE취부(FLANGE)", ["플랜트배관공", "특별인부"], "개"),
    "W6318": ("FITTING취부(SCREWED)", ["플랜트배관공", "특별인부"], "개"),
    "W6319": ("FITTING취부(FLANGE)", ["플랜트배관공", "특별인부"], "개"),
    "W6320": ("FLANGE취부(SCREWED)", ["플랜트배관공", "특별인부"], "조"),
    "W6321": ("FLANGE취부(SEAL-WELDED SCREWED)", ["플랜트배관공", "특별인부"], "조"),
    "W6322": ("FLANGE취부(S.O WELDED)", ["플랜트용접공", "특별인부"], "조"),
}
SIMPLE_SPEC = {
    "W6331": ("OIL FLUSHING", ["플랜트배관공", "보통인부"], "TON"),
    "W6340": ("산세", ["일반화학공", "용접공(일반)", "배관공", "특별인부"], "TON"),
    "W6342": ("PP배관", ["기계공사기사", "배관공", "보통인부"], "M"),
    "W6343": ("FRP배관", ["기계공사기사", "배관공", "보통인부"], "M"),
}
NUM = re.compile(r"^-?\d+(?:\.\d+)?$")


def sections(lines):
    cur, buf = None, []
    for ln in lines:
        m = re.search(r"WORK\s+CODE\s+W\s?(\d{4})", ln)
        if m:
            if cur:
                yield cur, buf
            cur, buf = "W" + m.group(1), []
        elif cur:
            buf.append(ln)
    if cur:
        yield cur, buf


def parse_pipe(code, body, warn):
    title, removal, trades = PIPE_SPEC[code]
    out, pair = [], None
    for ln in body:
        m = re.search(r"CODE\(Ⅰ\)\s+(\d)\s+(\d)", ln)
        if m:
            pair = (int(m.group(1)), int(m.group(2)))
            continue
        tok = ln.split()
        if pair is None or len(tok) < 9 or not re.fullmatch(r"\d{2}", tok[0]) or not tok[1].isdigit():
            continue
        nums = [float(t) for t in tok[2:] if NUM.match(t)]
        if len(nums) < 9:
            continue
        has_total = not removal  # 설치표는 끝에 용접식 합계(MD/ton) 칸이 항상 있음
        vals = nums[-7:-1] if has_total else nums[-6:]
        if has_total and abs(nums[-1] - sum(vals[:3])) > 0.15:
            warn.append(f"{code} CODE{pair[0]}{tok[0]} {tok[1]}A 합계 불일치(원문 확인): {vals[:3]} 합 {sum(vals[:3]):.1f} ≠ {nums[-1]}")
        od, t, w = nums[: len(nums) - (7 if has_total else 6)][-3:]
        size = int(tok[1])
        for k, ci in enumerate(pair):
            pos, joint = POS[ci]
            v = vals[k * 3:(k + 1) * 3]
            for cond, sub in (("5K이상", {}), ("5K미만", LOW)) if not removal else (("", {}),):
                names = [sub.get(n, n) for n in trades[k]]
                out.append({
                    "code": f"{code}{ci}{tok[0]}", "cond": cond, "unit": "TON", "size": size,
                    "name": f"{title} {pos} {joint} {size}A t{t} ({w}kg/m)" + (f" {cond}" if cond else ""),
                    "spec": {"od": od, "t": t, "w": w, "pos": pos, "joint": joint},
                    "labor": [{"rname": n, "rcode": TRADE[n], "base": b} for n, b in zip(names, v)],
                })
    return out


def parse_pairs(code, body, warn):
    title, trades, unit = PAIR_SPEC[code]
    out, cols, labels = [], None, []
    for i, ln in enumerate(body):
        s = ln.strip()
        if re.fullmatch(r"(\d\s+)+\d", s) and all(int(x) <= 6 for x in s.split()):
            cols = [int(x) for x in s.split()]
            labels = []
            for nxt in body[i + 1:i + 16]:
                lab = re.findall(r"\(([\d,\-\s]+(?:#|Lbs))\)", nxt) or re.findall(r"\b(\d+Lbs)\b", nxt) or re.findall(r"\b(Elbow|Tee|Cross)\b", nxt)
                if len(lab) >= len(cols):
                    labels = [x.replace(" ", "") for x in lab[:len(cols)]]
                    break
            continue
        m = re.match(r"^\s*(\d{2})\s+(\d+)\s*\([^)]*\)\s*(이하)?\s+(.*)$", ln)
        if not m or not cols:
            continue
        nums = [float(x) for x in m.group(4).split() if NUM.match(x)]
        if len(nums) % 2 or not nums or len(nums) > 2 * len(cols):
            warn.append(f"{code} 행 건너뜀(열 수 불일치): {s}")
            continue
        # 큰 SIZE는 고압 등급 칸이 비어 있음 → 앞쪽 등급부터 채움
        size = int(m.group(2))
        for k, ci in enumerate(cols[: len(nums) // 2]):
            lab = labels[k] if k < len(labels) else f"구분{ci}"
            out.append({
                "code": f"{code}{ci}{m.group(1)}", "cond": "", "unit": unit, "size": size,
                "name": f"{title} {lab} {size}A{'이하' if m.group(3) else ''}",
                "labor": [{"rname": n, "rcode": TRADE[n], "base": b} for n, b in zip(trades, nums[2 * k:2 * k + 2])],
            })
    return out


def parse_simple(code, body, warn):
    title, trades, unit = SIMPLE_SPEC[code]
    out = []
    for ln in body:
        m = re.match(r"^\s*(1\d\d)\s+Ø?(\d+)\s*(?:mm|m/m)?\s+(.*)$", ln)
        if not m:
            continue
        nums = [float(x) for x in m.group(3).split() if NUM.match(x)]
        if len(nums) < len(trades):
            continue
        v = nums[:len(trades)]
        if len(nums) > len(trades) and abs(sum(v) - nums[len(trades)]) > 0.02:
            warn.append(f"{code}{m.group(1)} 합계 불일치: {v} 합 {sum(v):.3f} ≠ {nums[len(trades)]}")
        size = int(m.group(2))
        out.append({"code": f"{code}{m.group(1)}", "cond": "", "unit": unit, "size": size,
                    "name": f"{title} {size}MM",
                    "labor": [{"rname": n, "rcode": TRADE[n], "base": b} for n, b in zip(trades, v)]})
    return out


def main(txt, db_path, out_path):
    lines = open(txt, encoding="utf-8").read().splitlines()
    items, warn = [], []
    for code, body in sections(lines):
        if code in PIPE_SPEC:
            items += parse_pipe(code, body, warn)
        elif code in PAIR_SPEC:
            items += parse_pairs(code, body, warn)
        elif code in SIMPLE_SPEC:
            items += parse_simple(code, body, warn)
        else:
            warn.append(f"{code}: 형식이 달라 제외(관만곡·장거리·이중보온관)")
    con = sqlite3.connect(db_path)
    # 코드 번호 정렬: 편집본 PDF는 CODE(Ⅱ)를 연번으로 다시 매긴 곳이 있음(예: W6319 125A 결번).
    # 기존 일위대가(포스코 시스템 코드)에서 같은 코드군·SIZE의 코드를 찾아 맞춘다. 배관(W6311/12/51/52)은 표 번호 그대로.
    known = {}
    for pc, nm in con.execute("SELECT DISTINCT pum_code, name FROM ilwi_item WHERE pum_code LIKE 'W63%'"):
        m = re.search(r"(\d+)\s*(?:MM|A)\b", nm or "", re.I)
        if m and len(pc) == 8:
            known.setdefault((pc[:6], int(m.group(1))), pc)
    groups = {}
    for it in items:
        if it["code"][:5] not in PIPE_SPEC:
            groups.setdefault(it["code"][:6], []).append(it)
    for g in groups.values():
        g.sort(key=lambda x: x["size"])
        delta = 0
        for it in g:  # 일치하는 SIZE가 있으면 그 차이를, 없으면 직전 차이를 적용
            k = known.get((it["code"][:6], it["size"]))
            if k:
                delta = int(k[6:]) - int(it["code"][6:])
            new = f"{it['code'][:6]}{int(it['code'][6:]) + delta:02d}"
            if new != it["code"]:
                warn.append(f"코드 정렬 {it['code']} → {new} ({it['name']})")
                it["code"] = new
    # 편집본 PDF의 명백한 오타 (원문 합계·2015 품셈·인접값으로 확인) → 바로잡음
    for it in items:
        for l in it["labor"]:
            fix = CORRECTIONS.get((it["code"], l["rname"]))
            if fix and abs(l["base"] - fix[0]) > 1e-9:
                warn.append(f"오타 수정 {it['code']} {it['name']} {l['rname']}: {l['base']} → {fix[0]} ({fix[1]})")
                l["base"] = fix[0]
    # 비노무 행: 2015 같은 코드 일위대가에서 복사 (없으면 기본)
    for it in items:
        row = con.execute("SELECT id FROM ilwi_item WHERE pum_code=? AND (condition=? OR ?='') AND name NOT LIKE '%철거%' "
                          "AND name NOT LIKE '%이설%' ORDER BY id LIMIT 1", (it["code"], it["cond"], it["cond"])).fetchone()
        other = []
        if row:
            for r in con.execute("SELECT res_code, res_name, unit, qty, cost_class FROM ilwi_line WHERE item_id=? ORDER BY seq", row):
                rc = r[0] or ""
                if rc.startswith("L"):
                    continue
                cls = "지급임차료" if rc.startswith("*") else ("간접재료비" if rc.startswith("Z") else
                      {"간재": "간접재료비", "직재": "직접재료비", "기계경비": "기계경비"}.get(r[4], "기계경비"))
                other.append({"cls": cls, "rcode": rc, "rname": r[1], "unit": r[2], "qty": r[3]})
        else:
            if it["code"][:5] in ("W6311", "W6312"):
                other.append({"cls": "간접재료비", "rcode": "Z71003", "rname": "배관류(1000MM 미만) 소모자재 생략단가", "unit": "TON", "qty": 1})
            other.append({"cls": "지급임차료", "rcode": "********", "rname": "지급임차료", "unit": "SIK", "qty": 0.03})
        it["other"] = other
    json.dump({"items": items, "warnings": warn}, open(out_path, "w", encoding="utf-8"), ensure_ascii=False)
    from collections import Counter
    print(Counter(i["code"][:5] for i in items))
    print(len(items), "items;", len(warn), "warnings")
    for w in warn[:40]:
        print(" !", w)


if __name__ == "__main__":
    main(*sys.argv[1:4])
