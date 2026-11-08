import re, unicodedata

_STOP = set("""a an and are as at be by for from has have in is it its of on or that the this to was were will with
their they we our your you not can may must shall also such these those other including include includes
program programs grant grants funding fund funds award awards applicant applicants eligible eligibility
opportunity application applications support supports state states united federal project projects""".split())

_WORD = re.compile(r"[a-z0-9]+")


def _stem(w: str) -> str:
    for suf in ("ations", "ation", "ings", "ing", "ies", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)] + ("y" if suf == "ies" else "")
    return w


def tokens(text: str) -> list[str]:
    """Whole-word tokens, stemmed, stopwords removed. Whole words only: 'rail' never matches 'trial'."""
    return [_stem(w) for w in _WORD.findall(clean(text).lower()) if w not in _STOP and len(w) > 2]


_TAG = re.compile(r"<[^>]+>")


def clean(text: str) -> str:
    t = _TAG.sub(" ", unicodedata.normalize("NFKC", text or "").replace("_x000D_", " "))
    return re.sub(r"\s+", " ", t.replace("&nbsp;", " ").replace("&amp;", "&")).strip()


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+|;\s+", clean(text))
    return [p.strip() for p in parts if len(p.strip()) > 20]
