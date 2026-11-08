"""Integrity guard: every profile quote must appear verbatim in its source plan, so evidence never drifts."""
import glob, os, re, unicodedata, yaml, pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")


def norm(s):
    s = unicodedata.normalize("NFKC", s).replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", "", s).lower()   # whitespace-insensitive: PDF extraction drops/adds spaces


@pytest.mark.parametrize("f", sorted(glob.glob(os.path.join(ROOT, "data", "agencies", "*.yaml"))))
def test_quotes_verbatim(f):
    d = yaml.safe_load(open(f))
    plan = os.path.join(ROOT, d["plan_file"])
    if not os.path.exists(plan):
        pytest.skip("raw plan text not present")
    raw = norm(open(plan).read())
    missing = [i["id"] for i in d["items"] if norm(i["text"]) not in raw]
    assert not missing, f"not verbatim in {d['plan_file']}: {missing}"
