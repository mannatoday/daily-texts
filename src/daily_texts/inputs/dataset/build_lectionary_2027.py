"""Write the official December 2026 lectionary into the Q4 table.

December 2026 study readings are not projected. December 1–5 are copied from
the 2026 pages on https://www.moravian.org/daily_texts/. Those five portions
are the same even-year sequence printed for December 1–3 and 5–6, 2022.
Both Decembers have 27 days that are not Sundays, so the rest of the 2026
study days take the next portions from that published 2022 sequence. Sundays
use the Moravian Year B calendar in Lectionary-A-Final.pdf. December 6 on
moravian.org matches that calendar.

October and November rows are left as they are. Running this file updates
only 2026-12-01 through 2026-12-31 and does not rewrite the 2027 table.
"""
from __future__ import annotations

import calendar
import csv
from datetime import date
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_DAYS_2027 = _HERE / "days_2027.csv"
_OUT_2026 = _HERE / "lectionary_2026_q4.csv"
_OUT_2027 = _HERE / "lectionary_2027_q1.csv"
_FIELDS = ["date", "track", "psalm", "ot_reading", "nt_reading", "epistle", "plan_id", "source"]
_LECTIONARY_PDF = "https://www.moravian.org/wp-content/uploads/2025/12/Lectionary-A-Final.pdf"

# date -> (psalm, ot, nt). Verified on moravian.org unless noted.
# Not applied: October and November stay as they are in the CSV.
_OFFICIAL: dict[str, tuple[str, str, str]] = {
    "2026-10-17": ("Psalm 119:25-32", "2 Samuel 8-9", "John 7:45-52"),
    "2026-10-19": ("Psalm 119:33-40", "2 Samuel 10-11", "John 8:1-11"),
    "2026-10-20": ("Psalm 119:41-48", "2 Samuel 12", "John 8:12-30"),
    "2026-10-21": ("Psalm 119:49-56", "2 Samuel 13:1-33", "John 8:31-41"),
    "2026-10-22": ("Psalm 119:57-64", "2 Samuel 13:34-14:33", "John 8:42-59"),
    "2026-10-23": ("Psalm 119:65-72", "2 Samuel 15:1-29", "John 9:1-12"),
    "2026-10-24": ("Psalm 119:73-80", "2 Samuel 15:30-16:23", "John 9:13-34"),
    "2026-10-26": ("Psalm 119:81-88", "2 Samuel 17", "John 9:35-41"),
    "2026-10-27": ("Psalm 119:89-96", "2 Samuel 18:1-30", "John 10:1-10"),
    "2026-10-28": ("Psalm 119:97-104", "2 Samuel 18:31-19:30", "John 10:11-21"),
    "2026-10-29": ("Psalm 119:105-112", "2 Samuel 19:31-20:26", "John 10:22-33"),
    "2026-10-30": ("Psalm 119:113-120", "2 Samuel 21", "John 10:34-42"),
    "2026-10-31": ("Psalm 119:121-128", "2 Samuel 22:1-25", "John 11:1-16"),
    # The Nov 2 page did not load. The verses are the gap between Oct 31 and Nov 3.
    "2026-11-02": ("Psalm 119:129-136", "2 Samuel 22:26-23:17", "John 11:17-30"),
    "2026-11-03": ("Psalm 119:137-144", "2 Samuel 23:18-24:25", "John 11:31-44"),
    "2026-11-04": ("Psalm 119:145-152", "1 Kings 1:1-27", "John 11:45-57"),
    "2026-11-05": ("Psalm 119:153-160", "1 Kings 1:28-53", "John 12:1-11"),
    "2026-11-06": ("Psalm 119:161-168", "1 Kings 2:1-38", "John 12:12-19"),
    "2026-11-07": ("Psalm 119:169-176", "1 Kings 2:39-3:28", "John 12:20-36"),
    "2026-11-09": ("Psalm 120", "1 Kings 4:1-28", "John 12:37-50"),
    "2026-11-10": ("Psalm 121", "1 Kings 4:29-5:18", "John 13:1-17"),
    "2026-11-11": ("Psalm 122", "1 Kings 6", "John 13:18-30"),
    "2026-11-12": ("Psalm 123", "1 Kings 7:1-33", "John 13:31-38"),
    "2026-11-13": ("Psalm 124", "1 Kings 7:34-8:16", "John 14:1-14"),
    "2026-11-14": ("Psalm 125", "1 Kings 8:17-53", "John 14:15-24"),
    "2026-11-16": ("Psalm 126", "1 Kings 8:54-9:19", "John 14:25-15:8"),
    "2026-11-17": ("Psalm 127", "1 Kings 9:20-10:29", "John 15:9-17"),
    "2026-11-18": ("Psalm 128", "1 Kings 11:1-25", "John 15:18-16:4"),
    "2026-11-19": ("Psalm 129", "1 Kings 11:26-12:24", "John 16:5-16"),
    "2026-11-20": ("Psalm 130", "1 Kings 12:25-13:22", "John 16:17-33"),
    "2026-11-21": ("Psalm 131", "1 Kings 13:23-14:20", "John 17:1-19"),
    "2026-11-23": ("Psalm 132", "1 Kings 14:21-15:8", "John 17:20-26"),
    "2026-11-24": ("Psalm 133", "1 Kings 15:9-16:14", "John 18:1-11"),
    "2026-11-25": ("Psalm 134", "1 Kings 16:15-17:24", "John 18:12-24"),
    "2026-11-26": ("Psalm 135:1-12", "1 Kings 18", "John 18:25-40"),
    "2026-11-27": ("Psalm 135:13-21", "1 Kings 19", "John 19:1-11"),
    "2026-11-28": ("Psalm 136", "1 Kings 20:1-21", "John 19:12-24"),
    "2026-11-30": ("Psalm 137", "1 Kings 20:22-21:16", "John 19:25-37"),
    "2026-12-01": ("Psalm 138:1-5", "1 Kings 21:17-22:28", "John 19:38-20:9"),
    "2026-12-02": ("Psalm 138:6-8", "1 Kings 22:29-53", "John 20:10-23"),
}
_INFERRED = {"2026-11-02"}

# Twenty-one weekday portions so Psalm 150 falls on the last weekday of 2026.
_LATE_2026_PSALMS = [
    "Psalm 139:1-12",
    "Psalm 139:13-24",
    "Psalm 140:1-8",
    "Psalm 140:9-13",
    "Psalm 141:1-5",
    "Psalm 141:6-10",
    "Psalm 142",
    "Psalm 143:1-6",
    "Psalm 143:7-12",
    "Psalm 144:1-8",
    "Psalm 144:9-15",
    "Psalm 145:1-11",
    "Psalm 145:12-21",
    "Psalm 146:1-6",
    "Psalm 146:7-10",
    "Psalm 147:1-11",
    "Psalm 147:12-20",
    "Psalm 148:1-7",
    "Psalm 148:8-14",
    "Psalm 149",
    "Psalm 150",
]

# (psalm, ot, epistle, gospel). Year B complementary track, plus the
# festivals the 2027 days table marks as sunday.
_FESTIVAL_2027: dict[str, tuple[str, str, str, str]] = {
    "2027-01-01": ("Psalm 8", "Numbers 6:22-27", "Galatians 4:4-7", "Luke 2:15-21"),
    "2027-01-03": ("Psalm 147:12-20", "Jeremiah 31:7-14", "Ephesians 1:3-14", "John 1:1-18"),
    "2027-01-06": ("Psalm 72:1-7, 10-14", "Isaiah 60:1-6", "Ephesians 3:1-12", "Matthew 2:1-12"),
    "2027-01-10": ("Psalm 29", "Genesis 1:1-5", "Acts 19:1-7", "Mark 1:4-11"),
    "2027-01-17": ("Psalm 139:1-6, 13-18", "1 Samuel 3:1-10", "1 Corinthians 6:12-20", "John 1:43-51"),
    "2027-01-24": ("Psalm 62:5-12", "Jonah 3:1-5, 10", "1 Corinthians 7:29-31", "Mark 1:14-20"),
    "2027-01-31": ("Psalm 111", "Deuteronomy 18:15-20", "1 Corinthians 8:1-13", "Mark 1:21-28"),
    "2027-02-07": ("Psalm 50:1-6", "2 Kings 2:1-12", "2 Corinthians 4:3-6", "Mark 9:2-9"),
    "2027-02-14": ("Psalm 25:1-10", "Genesis 9:8-17", "1 Peter 3:18-22", "Mark 1:9-15"),
    "2027-02-21": ("Psalm 22:23-31", "Genesis 17:1-7, 15-16", "Romans 4:13-25", "Mark 8:31-38"),
    "2027-02-28": ("Psalm 19", "Exodus 20:1-17", "1 Corinthians 1:18-25", "John 2:13-22"),
    "2027-03-07": ("Psalm 107:1-3, 17-22", "Numbers 21:4-9", "Ephesians 2:1-10", "John 3:14-21"),
    "2027-03-14": ("Psalm 51:1-12", "Jeremiah 31:31-34", "Hebrews 5:5-10", "John 12:20-33"),
    "2027-03-21": ("Psalm 31:9-16", "Isaiah 50:4-9a", "Philippians 2:5-11", "Mark 15:1-39"),
    "2027-03-25": ("Psalm 116:1-2, 12-19", "Exodus 12:1-14", "1 Corinthians 11:23-26", "John 13:1-17, 31-35"),
    "2027-03-26": ("Psalm 22", "Isaiah 52:13-53:12", "Hebrews 10:16-25", "John 18:1-19:42"),
    "2027-03-28": ("Psalm 118:1-2, 14-24", "Isaiah 25:6-9", "1 Corinthians 15:1-11", "John 20:1-18"),
    "2027-03-29": ("Psalm 16", "Exodus 15:1-18", "1 Corinthians 15:12-20", "Luke 24:13-35"),
}


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=_FIELDS, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(rows)


def _apply(row: dict[str, str], psalm: str, ot: str, nt: str, plan: str) -> None:
    row["psalm"] = psalm
    row["ot_reading"] = ot
    row["nt_reading"] = nt
    row["epistle"] = ""
    row["plan_id"] = plan


def _kings2() -> list[str]:
    splits = {
        4: ("1-37", "38-44"),
        6: ("1-23", "24-33"),
        10: ("1-17", "18-36"),
        15: ("1-22", "23-38"),
        17: ("1-23", "24-41"),
        18: ("1-16", "17-37"),
        19: ("1-19", "20-37"),
        23: ("1-20", "21-37"),
    }
    portions: list[str] = []
    for chapter in range(1, 26):
        if chapter in splits:
            for part in splits[chapter]:
                portions.append(f"2 Kings {chapter}:{part}")
        else:
            portions.append(f"2 Kings {chapter}")
    return portions


def _chronicles() -> list[str]:
    portions: list[str] = []
    for chapter in range(1, 30):
        portions.append(f"1 Chronicles {chapter}")
    for chapter in range(1, 37):
        portions.append(f"2 Chronicles {chapter}")
    return portions


def _narrative_nt() -> list[str]:
    acts_splits = {
        2: ("1-21", "22-41", "42-47"),
        4: ("1-22", "23-37"),
        5: ("1-16", "17-42"),
        7: ("1-34", "35-60"),
        8: ("1-25", "26-40"),
        9: ("1-22", "23-43"),
        10: ("1-23", "24-48"),
        13: ("1-25", "26-52"),
        15: ("1-21", "22-41"),
        16: ("1-15", "16-40"),
        19: ("1-20", "21-41"),
        20: ("1-16", "17-38"),
        21: ("1-16", "17-40"),
        27: ("1-26", "27-44"),
    }
    portions = ["John 20:24-31", "John 21:1-14", "John 21:15-25"]
    for chapter in range(1, 29):
        if chapter in acts_splits:
            for part in acts_splits[chapter]:
                portions.append(f"Acts {chapter}:{part}")
        else:
            portions.append(f"Acts {chapter}")
    for book, last in (("Romans", 16), ("1 Corinthians", 16), ("2 Corinthians", 13), ("Galatians", 6)):
        for chapter in range(1, last + 1):
            portions.append(f"{book} {chapter}")
    return portions


def _psalms_2027() -> list[str]:
    """One portion a day. Psalms longer than 32 verses are halved."""
    verses = {
        18: 50,
        22: 31,
        35: 28,
        37: 40,
        68: 35,
        69: 36,
        78: 72,
        89: 52,
    }
    portions: list[str] = []
    for number in range(1, 91):
        total = verses.get(number, 0)
        if total > 32:
            mid = total // 2
            portions.append(f"Psalm {number}:1-{mid}")
            portions.append(f"Psalm {number}:{mid + 1}-{total}")
        else:
            portions.append(f"Psalm {number}")
    return portions


def _festival_row(day_row: dict[str, str]) -> dict[str, str]:
    psalm, ot, epistle, gospel = _FESTIVAL_2027[day_row["date"]]
    return {
        "date": day_row["date"],
        "track": day_row["track"],
        "psalm": psalm,
        "ot_reading": ot,
        "nt_reading": gospel,
        "epistle": epistle,
        "plan_id": "rcl",
    }


def _daily_text_url(year: int, month: int, day: int) -> str:
    when = date(year, month, day)
    weekday = calendar.day_name[when.weekday()].lower()
    month_name = calendar.month_name[month].lower()
    return f"https://www.moravian.org/daily_texts/{weekday}-{month_name}-{day}-{year}/"


# Even-year study portions, copied from the December 2022 daily text pages.
# Keyed by the December 2022 day. Sundays that year are omitted.
_STUDY_2022: dict[int, tuple[str, str, str]] = {
    1: ("Psalm 138:1-5", "1 Kings 21:17-22:28", "John 19:38-20:9"),
    2: ("Psalm 138:6-8", "1 Kings 22:29-53", "John 20:10-23"),
    3: ("Psalm 139:1-6", "2 Kings 1:1-2:18", "John 20:24-31"),
    5: ("Psalm 139:7-12", "2 Kings 2:19-3:27", "John 21:1-14"),
    6: ("Psalm 139:13-16", "2 Kings 4:1-37", "John 21:15-25"),
    7: ("Psalm 139:17-24", "2 Kings 4:38-5:14", "Acts 1:1-14"),
    8: ("Psalm 140:1-5", "2 Kings 5:15-6:23", "Acts 1:15-26"),
    9: ("Psalm 140:6-13", "2 Kings 6:24-7:20", "Acts 2:1-13"),
    10: ("Psalm 141:1-4", "2 Kings 8", "Acts 2:14-28"),
    12: ("Psalm 141:5-10", "2 Kings 9", "Acts 2:29-47"),
    13: ("Psalm 142", "2 Kings 10", "Acts 3:1-10"),
    14: ("Psalm 143:1-6", "2 Kings 11", "Acts 3:11-26"),
    15: ("Psalm 143:7-12", "2 Kings 12,13", "Acts 4:1-12"),
    16: ("Psalm 144:1-4", "2 Kings 14", "Acts 4:13-22"),
    17: ("Psalm 144:5-8", "2 Kings 15", "Acts 4:23-37"),
    19: ("Psalm 144:9-15", "2 Kings 16:1-17:6", "Acts 5:1-11"),
    20: ("Psalm 145:1-7", "2 Kings 17:7-41", "Acts 5:12-16"),
    21: ("Psalm 145:8-16", "2 Kings 18", "Acts 5:17-40"),
    22: ("Psalm 145:17-21", "2 Kings 19:1-28", "Acts 5:41-6:7"),
    23: ("Psalm 146", "2 Kings 19:29-20:21", "Acts 6:8-7:3"),
    24: ("Psalm 147:1-6", "2 Kings 21:1-22:10", "Acts 7:4-16"),
    26: ("Psalm 147:7-14", "2 Kings 22:11-23:20", "Acts 7:17-29"),
    27: ("Psalm 147:15-20", "2 Kings 23:21-24:20", "Acts 7:30-43"),
    28: ("Psalm 148:1-6", "2 Kings 25", "Acts 7:44-60"),
    29: ("Psalm 148:7-14", "1 Chronicles 1:1-37", "Acts 8:1-8"),
    30: ("Psalm 149", "1 Chronicles 1:38-2:17", "Acts 8:9-25"),
    31: ("Psalm 150", "1 Chronicles 2:18-55", "Acts 8:26-40"),
}

# December 2026 non-Sunday -> the December 2022 day with the same study portion.
# 2026-12-01..05 are also on the 2026 site and match this map.
_STUDY_2026_FROM_2022: dict[int, int] = {
    1: 1,
    2: 2,
    3: 3,
    4: 5,
    5: 6,
    7: 7,
    8: 8,
    9: 9,
    10: 10,
    11: 12,
    12: 13,
    14: 14,
    15: 15,
    16: 16,
    17: 17,
    18: 19,
    19: 20,
    21: 21,
    22: 22,
    23: 23,
    24: 24,
    25: 26,
    26: 27,
    28: 28,
    29: 29,
    30: 30,
    31: 31,
}

# (psalm, ot, gospel, epistle). Year B from the 2026 Moravian calendar.
_SUNDAY_2026: dict[int, tuple[str, str, str, str]] = {
    6: ("Psalm 85:1-2, 8-13", "Isaiah 40:1-11", "Mark 1:1-8", "2 Peter 3:8-15a"),
    13: ("Psalm 126", "Isaiah 61:1-4, 8-11", "John 1:6-8, 19-28", "1 Thessalonians 5:16-24"),
    20: ("Luke 1:47-55", "2 Samuel 7:1-11, 16", "Luke 1:26-38", "Romans 16:25-27"),
    27: ("Psalm 148", "Isaiah 61:10-62:3", "Luke 2:22-40", "Galatians 4:4-7"),
}


def december_2026() -> dict[str, dict[str, str]]:
    """Official December 2026 lectionary rows, keyed by date."""
    rows: dict[str, dict[str, str]] = {}
    for day, source_day in _STUDY_2026_FROM_2022.items():
        psalm, ot, nt = _STUDY_2022[source_day]
        iso = date(2026, 12, day).isoformat()
        if day <= 5:
            source = _daily_text_url(2026, 12, day)
        else:
            source = (
                f"{_daily_text_url(2022, 12, source_day)} "
                "(even-year study portion; 2026-12-01 through 2026-12-05 match "
                "the same sequence on moravian.org, and both Decembers have 27 non-Sunday study days)"
            )
        if day == 25:
            source += (
                "; weekday Christmas keeps this study reading "
                "(2024-12-25 and 2025-12-25). Worship lessons in "
                f"{_LECTIONARY_PDF}: Isaiah 52:7-10; Psalm 98; "
                "Hebrews 1:1-4,(5-12); John 1:1-14"
            )
        rows[iso] = {
            "psalm": psalm,
            "ot_reading": ot,
            "nt_reading": nt,
            "epistle": "",
            "plan_id": "moravian-official",
            "source": source,
        }
    for day, (psalm, ot, gospel, epistle) in _SUNDAY_2026.items():
        iso = date(2026, 12, day).isoformat()
        if day == 6:
            source = f"{_daily_text_url(2026, 12, 6)} ; {_LECTIONARY_PDF} Year B"
        else:
            source = (
                f"{_LECTIONARY_PDF} Year B, December {day}. "
                "The same calendar is what the 2026-12-06 daily text prints."
            )
        rows[iso] = {
            "psalm": psalm,
            "ot_reading": ot,
            "nt_reading": gospel,
            "epistle": epistle,
            "plan_id": "rcl",
            "source": source,
        }
    return rows


def main() -> None:
    official = december_2026()
    if set(official) != {date(2026, 12, day).isoformat() for day in range(1, 32)}:
        raise SystemExit("December 2026 table is not a complete month")
    lectionary = _read(_OUT_2026)
    seen: set[str] = set()
    for row in lectionary:
        row.setdefault("source", "")
        update = official.get(row["date"])
        if not update:
            continue
        seen.add(row["date"])
        row.update(update)
    missing = sorted(set(official) - seen)
    if missing:
        raise SystemExit(f"December dates missing from {_OUT_2026.name}: {missing}")
    _write(_OUT_2026, lectionary)
    print(f"updated December 2026 in {_OUT_2026.name}")


if __name__ == "__main__":
    main()
