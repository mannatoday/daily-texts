from __future__ import annotations

# Site-facing version codes (URL ?version=, picker values, JSON keys).
DEFAULT_VERSION = "RCUV"
DEFAULT_ENGLISH_VERSION = "NIV"

# (site_code, label shown in the picker)
SITE_VERSIONS: list[tuple[str, str]] = [
    ("CUV", "和合本"),
    ("RCUV", "和合本修訂版"),
    ("CNVT", "新譯本"),
    ("CSBT", "中文標準譯本"),
    ("WCB", "環球聖經譯本"),
    ("OCCBT", "當代譯本"),
]

# NIV routes through API.Bible; KJV is public domain via bible-api.com.
# NLT and NIrV were dropped: they shared NIV's API.Bible route and failed
# together whenever that route was rate-limited.
ENGLISH_VERSIONS: list[tuple[str, str]] = [
    ("NIV", "NIV"),
    ("KJV", "KJV"),
]

# Site code → FHL qb.php version parameter.
FHL_VERSION_CODES: dict[str, str | None] = {
    "CUV": "unv",
    "RCUV": "rcuv",
    "CNVT": "ncv",
    "CSBT": "csb",
    "WCB": "wcb",
}

# Site code → lookup version passed to BibleService.lookup.
# Chinese codes on FHL use the FHL parameter. English codes name the English source.
ENGLISH_LOOKUP_VERSIONS: dict[str, str] = {
    "KJV": "kjv",
    "NIV": "niv",
}

# Site code → cache key for Chinese texts that are not on FHL.
# OCCBT is the Traditional Biblica Open Chinese Contemporary Bible (2023),
# CC BY-SA 4.0, read from the eBible.org USFM zip. It is not an FHL code.
NON_FHL_VERSION_CODES: dict[str, str] = {
    "OCCBT": "occbt",
}

# Site code → Bible Gateway version query parameter (for optional external links).
# OCCBT is not listed: Bible Gateway does not serve this open edition.
GATEWAY_VERSION_CODES: dict[str, str] = {
    "CUV": "CUV",
    "RCUV": "RCU17TS",
    "CNVT": "CNVT",
    "CSBT": "CSBT",
    "KJV": "KJV",
    "NIV": "NIV",
}

# Shown in the footer while that version is selected, and on a share card
# when that copyrighted version is chosen. CUV and KJV are public domain.
VERSION_NOTICES: dict[str, str] = {
    "RCUV": "經文引自《和合本修訂版》，版權屬於香港聖經公會。",
    "CNVT": "經文引自《新譯本》，版權屬於環球聖經公會。",
    "CSBT": "經文引自《中文標準譯本》，版權屬於亞洲聖經協會。",
    "WCB": "經文引自《環球聖經譯本》，版權屬於環球聖經公會。",
    "NIV": (
        "Scripture quotations taken from The Holy Bible, New International Version®, "
        "NIV®. Copyright © 1973, 1978, 1984, 2011 by Biblica, Inc.™ "
        "Used by permission. All rights reserved worldwide."
    ),
    # Required notice from the edition's copyright page (eBible.org/cmncbt copr.htm),
    # plus the CC BY-SA 4.0 link and a no-modification statement.
    "OCCBT": (
        "Biblica® 聖經，當代譯本™開放資源 "
        "版權所有©1979, 2005, 2007, 2012, 2023 Biblica, Inc. "
        "Biblica® Open Chinese Contemporary Bible™ (Traditional Script) "
        "Copyright © 1979, 2005, 2007, 2012, 2023 by Biblica, Inc. "
        "“Biblica” 是國際聖經協會在美國專利和商標局注冊的商標。獲得授權使用。 "
        "“Biblica” is a trademark registered in the United States Patent and Trademark Office "
        "by Biblica, Inc. Used with permission. "
        "經文照錄，未作改動。Scripture is quoted without modification. "
        "Licensed under CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0)."
    ),
}


def lookup_version(site_code: str) -> str | None:
    """Cache key and BibleService.lookup version for a site code.

    English codes, the open Chinese text, and FHL codes each keep their own key.
    """
    english = ENGLISH_LOOKUP_VERSIONS.get(site_code)
    if english:
        return english
    local = NON_FHL_VERSION_CODES.get(site_code)
    if local:
        return local
    return FHL_VERSION_CODES.get(site_code)


def gateway_version(site_code: str) -> str:
    return GATEWAY_VERSION_CODES.get(site_code, GATEWAY_VERSION_CODES[DEFAULT_VERSION])
