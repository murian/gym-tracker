#!/usr/bin/env python3
"""Build log.json for the Gym Session Guide from the sheet's Log tab.

Usage: python3 tools/build_log.py ROWS.json log.json

ROWS.json is what a readCells of Log!A1:N27 returns: either the whole
value object or just its "rows" mapping ({"3": ["Mon · Upper A", "Bench press", "'35", ...]}).
Rows are matched by session + exercise name, so reordering rows is safe.
Exit code 0 = log.json written, 3 = no change (file left as is), 1 = error.
"""
import json, sys, datetime
from zoneinfo import ZoneInfo

KEYS = {
    ("Mon", "Bench press"): "mon-A1", ("Mon", "Pull-up"): "mon-A2",
    ("Mon", "Incline DB press"): "mon-B1", ("Mon", "Chest-supported row"): "mon-B2",
    ("Mon", "Dips"): "mon-C1", ("Mon", "Hammer curl"): "mon-C2",
    ("Mon", "EMOM finisher (total push-ups)"): "mon-F",
    ("Tue", "Back squat"): "tue-A", ("Tue", "Romanian deadlift"): "tue-B",
    ("Tue", "Bulgarian split squat"): "tue-C1", ("Tue", "Toes-to-bar"): "tue-C2",
    ("Tue", "Ab wheel rollout"): "tue-D1", ("Tue", "Cable crunch"): "tue-D2",
    ("Thu", "Incline bench"): "thu-A1", ("Thu", "Chin-up"): "thu-A2",
    ("Thu", "Cable fly"): "thu-B1", ("Thu", "Lateral raise"): "thu-B2",
    ("Thu", "EZ-bar curl"): "thu-C1", ("Thu", "Skull crusher"): "thu-C2",
    ("Thu", "AMRAP finisher (rounds + reps)"): "thu-F",
    ("Sat", "Push press"): "sat-A", ("Sat", "Metcon (code + score)"): "sat-B",
    ("Sat", "Cable curl"): "sat-C1", ("Sat", "Rope pushdown"): "sat-C2",
    ("Sat", "Face pull"): "sat-C3",
}

def text(cell):
    if cell is None:
        return ""
    if isinstance(cell, dict):
        if "formula" in cell:
            return text(cell.get("value"))
        if "shown" in cell:
            return str(cell["shown"])
        for k in ("date", "time", "dateTime", "markdown"):
            if k in cell:
                return str(cell[k])
        return ""
    if isinstance(cell, bool):
        return "yes" if cell else ""
    if isinstance(cell, float) and cell.is_integer():
        return str(int(cell))
    s = str(cell).strip()
    return s[1:] if s.startswith("'") else s

def main(src, dst):
    data = json.load(open(src))
    rows = data.get("rows", data) if isinstance(data, dict) else data
    if "value" in rows and isinstance(rows["value"], dict):
        rows = rows["value"].get("rows", {})
    log, seen = {}, set()
    for num, cells in rows.items():
        if not isinstance(cells, list) or len(cells) < 2:
            continue
        session, name = text(cells[0])[:3], text(cells[1])
        key = KEYS.get((session, name))
        if not key:
            continue
        weeks = [text(c) for c in cells[2:14]]
        log[key] = weeks + [""] * (12 - len(weeks))
        seen.add(key)
    missing = sorted(set(KEYS.values()) - seen)
    if len(seen) < len(KEYS) // 2:
        print("Too few Log rows matched; refusing to write.", missing, file=sys.stderr)
        return 1
    if missing:
        print("Rows not found (skipped):", missing, file=sys.stderr)
    try:
        old = json.load(open(dst)).get("log")
    except Exception:
        old = None
    if old == log:
        print("No change.")
        return 3
    out = {
        "source": "Claude sheet, Log tab",
        "synced": datetime.datetime.now(ZoneInfo("Europe/Amsterdam")).isoformat(timespec="minutes"),
        "log": log,
    }
    with open(dst, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    print(f"Wrote {dst}: {sum(1 for v in log.values() for x in v if x)} filled cells.")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
