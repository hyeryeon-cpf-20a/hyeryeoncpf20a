"""일위대가 DB (SQLite) 스키마와 조회 함수."""
import sqlite3
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parent.parent / "data" / "posco.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS source (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,        -- 예: '일위대가 2015'
    year INTEGER,
    file_name TEXT,
    imported_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS ilwi_item (            -- 일위대가 1건
    id INTEGER PRIMARY KEY,
    source_id INTEGER NOT NULL REFERENCES source(id),
    sheet TEXT NOT NULL,       -- 원본 시트명
    seq INTEGER NOT NULL,      -- 시트 내 순서
    code TEXT NOT NULL,        -- 예: W6311-104
    pum_code TEXT,             -- 예: W6311104 (하이픈 제거)
    name TEXT NOT NULL,        -- 예: PLANT배관 탄소강관 옥내용접식 15A
    spec TEXT,                 -- 추가 규격 (보온 두께 등)
    condition TEXT,            -- 예: 5K이상
    subtotal_note TEXT,        -- 예: 유해할증10%
    total REAL,                -- 원본 총계
    total_with_note REAL,      -- 할증 반영 총계
    src_row INTEGER
);
CREATE TABLE IF NOT EXISTS ilwi_line (            -- 일위대가 구성 (노무/자재/경비)
    id INTEGER PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES ilwi_item(id),
    seq INTEGER NOT NULL,
    res_code TEXT,             -- 자원(노임·자재·장비) 코드
    res_name TEXT,             -- 예: 플랜트용접공
    cost_class TEXT,           -- 원본 비목 표시 (간재/직노/기계경비 등)
    base_qty REAL,             -- 공량 (품셈 기본량)
    unit TEXT,
    qty REAL,                  -- 소요량 (할증 반영)
    unit_price REAL,
    amount REAL,
    subtotal REAL
);
CREATE TABLE IF NOT EXISTS ilwi_factor (          -- 제적용변수 (A01, A05, F01 ...)
    item_id INTEGER NOT NULL REFERENCES ilwi_item(id),
    key TEXT NOT NULL,
    value REAL,
    PRIMARY KEY (item_id, key)
);
CREATE INDEX IF NOT EXISTS ix_item_code ON ilwi_item(code);
CREATE INDEX IF NOT EXISTS ix_item_sheet ON ilwi_item(sheet);
CREATE INDEX IF NOT EXISTS ix_line_item ON ilwi_line(item_id);
"""


def connect(path=DEFAULT_DB):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    return con


def find_items(con, keyword=None, sheet=None, code=None):
    sql = "SELECT * FROM ilwi_item WHERE 1=1"
    args = []
    if keyword:
        sql += " AND name LIKE ?"
        args.append(f"%{keyword}%")
    if sheet:
        sql += " AND sheet = ?"
        args.append(sheet)
    if code:
        sql += " AND code = ?"
        args.append(code)
    return con.execute(sql + " ORDER BY sheet, seq", args).fetchall()


def item_detail(con, item_id):
    item = con.execute("SELECT * FROM ilwi_item WHERE id=?", (item_id,)).fetchone()
    lines = con.execute("SELECT * FROM ilwi_line WHERE item_id=? ORDER BY seq", (item_id,)).fetchall()
    factors = {r["key"]: r["value"] for r in con.execute(
        "SELECT key, value FROM ilwi_factor WHERE item_id=?", (item_id,))}
    return item, lines, factors
