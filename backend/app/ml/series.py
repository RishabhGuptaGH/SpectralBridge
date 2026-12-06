"""Conservative edition keys for the two catalogs."""
import re
import unicodedata

from ..models import Problem


_ROMAN = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X")
_EDITION = re.compile(
    r"(?:\s*[-:(]\s*|\s+)(?:(?:part|version)\s+(\d+)|"
    r"(?:part\s+)?(" + "|".join(reversed(_ROMAN)) + r"))\)?(?:\s+[-–—]\s+.*)?$", re.I,
)
_CF_VERSION = re.compile(r"\s*\((?:easy|easier|medium|hard|harder|simple|simplified|small|large)"
                         r"(?:\s+(?:version|edition))?\)\s*$", re.I)


def edition(problem: Problem) -> tuple[tuple[str, ...], int] | None:
    title = unicodedata.normalize("NFKC", problem.title).strip()
    if problem.platform == "codeforces":
        contest, _, slot = problem.id.removeprefix("cf:").partition("/")
        index = re.fullmatch(r"([a-zA-Z]+)(\d+)", problem.index or slot)
        if not index:
            return None
        stem = _CF_VERSION.sub("", title)
        stem = re.sub(r"^(short|long)\s+", "", stem, flags=re.I)
        key = (problem.platform, problem.contest_id or contest, index[1].upper())
        part = int(index[2])
    else:
        mark = _EDITION.search(title)
        stem = title[:mark.start()] if mark else title
        key = (problem.platform,)
        part = 1
        # Bare Arabic suffixes need another numbered title to corroborate them.
        # Keep these separate from unnumbered titles such as "Reordered Power".
        number = re.fullmatch(r"(.+) ([1-9]\d?)", title) if not mark else None
        if number and not re.search(r"\b(of|by|to|than|size|base|modulo|equals?)$", number[1], re.I):
            return (problem.platform, "numbered", number[1].casefold()), int(number[2])
        if mark:
            part = int(mark[1]) if mark[1] else _ROMAN.index(mark[2].upper()) + 1
    return (*key, " ".join(stem.casefold().split())), part
