"""배관 일위대가 HTML 빌드.

결과물 3가지
1. data/배관일위대가.html        로컬용 단일 파일 (할증표·단중표·기본 자료 포함, 기밀 — git 제외)
2. docs/index.html               웹(GitHub Pages)용 — 프로그램만, 자료 없음 (공개 저장소에 올라감)
3. data/배관일위대가_자료팩.json  웹 버전에서 한 번 불러오는 자료 (기본 자료 + 할증표·단중표, 기밀 — git 제외)

기밀 자료는 data/ 에만 둔다: factor_tables.js(매뉴얼 할증표), pipe_weights.js(단중표), seed.json(일위대가 자료).
"""
import datetime
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
html = (ROOT / "app" / "app.html").read_text(encoding="utf-8")
lib = (ROOT / "vendor" / "xlsx.full.min.js").read_text(encoding="utf-8").replace("</script", "<\\/script")
for mark in ("/*@SHEETJS@*/", "/*@TABLES@*/", "/*@PIPEW@*/", "/*@SEED@*/", "/*@VERSION@*/"):
    assert mark in html, mark


def rd(name):
    f = DATA / name
    return f.read_text(encoding="utf-8") if f.exists() else ""


try:
    rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
except OSError:
    rev = ""
version = datetime.date.today().strftime("%y.%m.%d") + (f"-{rev}" if rev else "")
base = html.replace("/*@SHEETJS@*/", lib).replace("/*@VERSION@*/", version)

# 1) 로컬 전체본
tables, pipew, seed_txt = rd("factor_tables.js"), rd("pipe_weights.js"), rd("seed.json")
if tables:
    seed = "const SEED = " + seed_txt.replace("</", "<\\/") + ";" if seed_txt else ""
    ui = rd("ui_ref.json")
    uijs = ("const UI_REF = " + ui.replace("</", "<\\/") + ";") if ui else ""
    full = base.replace("/*@TABLES@*/", tables + "\n" + uijs).replace("/*@PIPEW@*/", pipew).replace("/*@SEED@*/", seed)
    (DATA / "배관일위대가.html").write_text(full, encoding="utf-8")
    print("로컬용:", DATA / "배관일위대가.html", f"{len(full.encode()) / 1024:.0f} KB")

# 2) 웹 공개본 — 자료 없음. 기밀 표식이 섞이면 중단.
web = base.replace("/*@TABLES@*/", "").replace("/*@PIPEW@*/", "").replace("/*@SEED@*/", "")
for bad in ("F01_TABLE = {", "A05_TABLE = {", "PIPE_W = {", "const SEED = ", "\"items\":[", "\"rcode\":\"L0",
            "UI_REF = ", "야산지 25%", "공통적용기준 1.39", "강 건너기"):
    assert bad not in web, f"웹 공개본에 기밀 자료가 섞였습니다: {bad}"
docs = ROOT / "docs"
docs.mkdir(exist_ok=True)
(docs / "index.html").write_text(web, encoding="utf-8")
(docs / ".nojekyll").write_text("", encoding="utf-8")
print("웹용:", docs / "index.html", f"{len(web.encode()) / 1024:.0f} KB")

# 3) 자료 팩 (node로 JS 표를 읽어 JSON으로)
if tables and seed_txt:
    js = tables + "\n" + pipew + "\nprocess.stdout.write(JSON.stringify({F01_COLS, F01_TABLE, A05_SIZES, A05_TABLE" + \
         (", PIPE_SIZES, PIPE_OD, PIPE_W, PIPE_T_REF" if pipew else "") + "}));"
    ref = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    if rd("ui_ref.json"):
        ref.update(json.loads(rd("ui_ref.json")))
    pack = json.loads(seed_txt)
    pack["refTables"] = ref
    pack["packVersion"] = version
    (DATA / "배관일위대가_자료팩.json").write_text(json.dumps(pack, ensure_ascii=False), encoding="utf-8")
    print("자료 팩:", DATA / "배관일위대가_자료팩.json", f"{(DATA / '배관일위대가_자료팩.json').stat().st_size / 1024:.0f} KB")
