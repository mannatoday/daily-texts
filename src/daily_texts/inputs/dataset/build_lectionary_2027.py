"""Align the weekday lectionary with moravian.org and fill 2027 Q1.

Checked against https://www.moravian.org/daily_texts/ on 2026-12-02.

Sundays match the Moravian Revised Common Lectionary. Weekdays copied from
the published site match through 2026-10-16. From 2026-10-17 the old generator
moved a chapter a day and ran ahead, especially in the New Testament (Acts,
while the official plan was still in John). Reformation Day and the Day of
Repentance fell on weekdays; the American site kept the continuous reading
on both, so those two days are put back on that reading.

Days after 2026-12-02 are not on the site yet. They continue from the official
Dec 2 assignment (Psalm 138:6-8, end of 1 Kings, John 20:10-23) at the same
pace: one psalm portion a day so the psalter ends with the year, and narrative
cuts of about a chapter. 2027 weekdays restart at Psalm 1, as 2026 did.
"""
from __future__ import annotations

import csv
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_DAYS_2027 = _HERE / "days_2027.csv"
_OUT_2026 = _HERE / "lectionary_2026_q4.csv"
_OUT_2027 = _HERE / "lectionary_2027_q1.csv"
_FIELDS = ["date", "track", "psalm", "ot_reading", "nt_reading", "epistle", "plan_id"]

# date -> (psalm, ot, nt). Verified on moravian.org unless noted.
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
        writer = csv.DictWriter(handle, fieldnames=_FIELDS, lineterminator="\n")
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


def main() -> None:
    lectionary = _read(_OUT_2026)
    psalms = iter(_LATE_2026_PSALMS)
    old_testament = iter(_kings2() + _chronicles())
    new_testament = iter(_narrative_nt())

    for row in lectionary:
        official = _OFFICIAL.get(row["date"])
        if official:
            plan = "moravian-inferred" if row["date"] in _INFERRED else "moravian-official"
            _apply(row, *official, plan)
            continue
        if row["date"] < "2026-12-03" or row["track"] != "weekday":
            continue
        _apply(row, next(psalms), next(old_testament), next(new_testament), "moravian-projected")

    leftover = list(psalms)
    if leftover:
        raise SystemExit(f"Psalm 150 was not reached; {len(leftover)} portions left")

    q1: list[dict[str, str]] = []
    psalms_2027 = iter(_psalms_2027())
    for day_row in _read(_DAYS_2027):
        if day_row["date"] > "2027-03-31":
            break
        if day_row["track"] == "sunday":
            q1.append(_festival_row(day_row))
            continue
        q1.append(
            {
                "date": day_row["date"],
                "track": "weekday",
                "psalm": next(psalms_2027),
                "ot_reading": next(old_testament),
                "nt_reading": next(new_testament),
                "epistle": "",
                "plan_id": "moravian-projected",
            }
        )

    _write(_OUT_2026, lectionary)
    _write(_OUT_2027, q1)
    print(f"updated { _OUT_2026.name }; wrote {len(q1)} Q1 rows")
    print("2027-01-02", q1[1]["psalm"], q1[1]["ot_reading"], q1[1]["nt_reading"])
    print("2027-03-31", q1[-1]["psalm"], q1[-1]["ot_reading"], q1[-1]["nt_reading"])


if __name__ == "__main__":
    main()
