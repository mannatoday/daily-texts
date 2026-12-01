"""English prayer credit lines.

A primary prayer is credited to the person who wrote the words we quote.
An adapted prayer is never credited to a person.
"""
from __future__ import annotations

import re

ADAPTED_CITATION = "Adapted prayer"

_PAREN = re.compile(r"\s*\([^)]*\)")
_EMPTY_NAMES = {"", "—", "-", "–"}


def _clean_name(value: str) -> str:
    name = _PAREN.sub("", value or "")
    name = name.split("；")[0].strip()
    if name in _EMPTY_NAMES:
        return ""
    return name


def english_citation(*, author: str = "", work: str = "", translator: str = "") -> str:
    """``Author, "Work"`` or ``Author, "Work," tr. Translator``.

    A missing author leaves the quoted work on its own. A missing work leaves
    the author. An empty translator is left off, including a dash placeholder.
    """
    author = _clean_name(author)
    translator = _clean_name(translator)
    work = (work or "").strip().strip('"').strip()
    if author and work:
        base = f'{author}, "{work}"'
    elif work:
        base = f'"{work}"'
    else:
        base = author
    if translator and base:
        if base.endswith('"'):
            base = base[:-1] + ',"'
        base = f"{base} tr. {translator}"
    return base
