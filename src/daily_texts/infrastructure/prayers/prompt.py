"""Prompt for a batch-drafted English prayer.

The verses sent here are KJV only. NIV text is copyrighted and is not included.
"""
from __future__ import annotations

SYSTEM_PROMPT = (
    "You write one short English prayer for a single day of a daily devotional. "
    "Rules: "
    "Address God directly. "
    "Use at most four lines. "
    "Match the speech of the Chinese prayer that is given for direction: "
    "if it asks, ask; if it blesses, bless; if it proclaims something already true, proclaim it; "
    "if it waits, wait. Do not turn a gift not yet received into one already in hand. "
    "The prayer must hold both groups in the keyword line. "
    "Name no person, saint, author, or source. "
    "Do not write “after”, “adapted from”, or “in the style of”. "
    "Do not quote the Bible verses back; answer them. "
    "Output only the prayer, with no title and no quotation marks."
)


def user_prompt(
    *,
    ot_ref: str,
    ot_kjv: str,
    nt_ref: str,
    nt_kjv: str,
    match_keyword: str,
    prayer_zh: str,
) -> str:
    return (
        f"Old Testament {ot_ref} (KJV): {_verse(ot_kjv)}\n"
        f"New Testament {nt_ref} (KJV): {_verse(nt_kjv)}\n"
        f"Keyword groups: {match_keyword.strip() or '(none)'}\n"
        "Chinese prayer, for direction only. Do not translate it word for word:\n"
        f"{prayer_zh.strip() or '(none)'}"
    )


def _verse(text: str) -> str:
    cleaned = (text or "").strip()
    if cleaned:
        return cleaned
    return "(not in the local KJV cache; use the reference only)"
