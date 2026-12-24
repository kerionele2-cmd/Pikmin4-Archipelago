"""Enrich real_creatures.json, real_treasures.json, and pikmin_stats.json from Echocolat's spreadsheet."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARSED = ROOT / "build" / "echocolat_parsed.json"
CREATURES_JSON = ROOT / "worlds" / "pikmin4" / "real_creatures.json"
TREASURES_JSON = ROOT / "worlds" / "pikmin4" / "real_treasures.json"
PIKMIN_JSON = ROOT / "worlds" / "pikmin4" / "pikmin_stats.json"


def _num(val: object) -> int | float | None:
    if val is None or val == "":
        return None
    try:
        f = float(str(val).strip())
        return int(f) if f.is_integer() else round(f, 3)
    except ValueError:
        return None


def _clean(val: object) -> str:
    return " ".join(str(val or "").split())


def main() -> None:
    if not PARSED.is_file():
        raise SystemExit(f"Missing {PARSED}")
    wb = json.loads(PARSED.read_text(encoding="utf-8"))

    # 1. Creatures
    c_rows = wb.get("Creatures", [])
    c_map: dict[str, dict] = {}
    for row in c_rows[1:]:
        if len(row) < 2 or not row[1]:
            continue
        code = _clean(row[1]).upper()
        max_life = _num(row[9]) if len(row) > 9 else None
        sparklium = _num(row[7]) if len(row) > 7 else None
        if max_life is not None and max_life >= 2500:
            tier = "boss"
        elif max_life is not None and max_life >= 1000:
            tier = "heavy"
        else:
            tier = "normal"
        c_map[code] = {
            "actor": _clean(row[3]) if len(row) > 3 else "",
            "scientific_name": _clean(row[4]) if len(row) > 4 else "",
            "family": _clean(row[5]) if len(row) > 5 else "",
            "weight": _num(row[6]) if len(row) > 6 else None,
            "sparklium": sparklium,
            "pikmin_seeds": _num(row[8]) if len(row) > 8 else None,
            "max_life": max_life,
            "player_damage": _num(row[10]) if len(row) > 10 else None,
            "other_damage": _num(row[11]) if len(row) > 11 else None,
            "starbit_amount": _num(row[12]) if len(row) > 12 else None,
            "tier": tier,
        }

    creatures = json.loads(CREATURES_JSON.read_text(encoding="utf-8"))
    c_matched = 0
    for code, info in creatures["codes"].items():
        extra = c_map.get(code.upper())
        if extra:
            info.update(extra)
            c_matched += 1
    creatures["stats_source"] = "Echocolat Pikmin 4 Datamining Spreadsheet"
    creatures["stats_matched"] = c_matched
    CREATURES_JSON.write_text(json.dumps(creatures, ensure_ascii=False, indent=2), encoding="utf-8")

    # 2. Treasures
    t_rows = wb.get("Treasures", [])
    t_map: dict[str, dict] = {}
    for row in t_rows[1:]:
        if len(row) < 2 or not row[1]:
            continue
        code = _clean(row[1]).upper()
        t_map[code] = {
            "actor": _clean(row[3]) if len(row) > 3 else "",
            "weight": _num(row[4]) if len(row) > 4 else None,
            "sparklium": _num(row[5]) if len(row) > 5 else None,
        }

    treasures = json.loads(TREASURES_JSON.read_text(encoding="utf-8"))
    t_matched = 0
    total_sparklium = 0
    heaviest: list[tuple[int | float, str, str]] = []
    for code, info in treasures["codes"].items():
        extra = t_map.get(code.upper())
        if extra:
            info.update(extra)
            t_matched += 1
            if isinstance(extra["sparklium"], (int, float)):
                total_sparklium += extra["sparklium"]
            if isinstance(extra["weight"], (int, float)):
                heaviest.append((extra["weight"], code, info.get("name_en", code)))
    treasures["stats_source"] = "Echocolat Pikmin 4 Datamining Spreadsheet"
    treasures["stats_matched"] = t_matched
    TREASURES_JSON.write_text(json.dumps(treasures, ensure_ascii=False, indent=2), encoding="utf-8")

    # 3. Pikmin stats
    p_rows = wb.get("Pikmin", [])
    p_headers = p_rows[0] if p_rows else []
    pikmin_entries: dict[str, dict] = {}
    for row in p_rows[1:]:
        if not row or not _clean(row[0]):
            continue
        raw_id = _clean(row[0])
        entry: dict = {}
        for idx, hdr in enumerate(p_headers):
            if idx >= len(row):
                continue
            val = row[idx]
            if hdr in ("Internal name", "Name", "ThrowHeight", "DigPower"):
                entry[hdr] = _clean(val)
            elif hdr.startswith("b") and hdr.endswith("Resist"):
                entry[hdr] = str(val).strip() in ("1", "1.0", "true", "True")
            else:
                entry[hdr] = _num(val)
        pikmin_entries[raw_id] = entry

    PIKMIN_JSON.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "source": "Echocolat Pikmin 4 Datamining Spreadsheet",
                "types": pikmin_entries,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    heaviest.sort(reverse=True)
    bosses = [
        (info.get("max_life") or 0, code, info.get("name_en", code))
        for code, info in creatures["codes"].items()
        if info.get("tier") == "boss"
    ]
    bosses.sort(reverse=True)

    print(f"Creatures matched: {c_matched}/{len(creatures['codes'])} (bosses={len(bosses)})")
    print("Top 5 bosses:", bosses[:5])
    print(f"Treasures matched: {t_matched}/{len(treasures['codes'])} (total sparklium={int(total_sparklium)})")
    print("Top 5 heaviest treasures:", heaviest[:5])
    print(f"Pikmin types exported: {len(pikmin_entries)} -> {list(pikmin_entries.keys())}")


if __name__ == "__main__":
    main()
