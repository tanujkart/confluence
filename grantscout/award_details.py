"""Fetch per-award detail from USAspending to recover the exact funding opportunity number (when the recipient
reported one). Cached to data/cache/award_details.json. Usage: python -m grantscout.award_details"""
import json, os, urllib.request
from concurrent.futures import ThreadPoolExecutor

URL = "https://api.usaspending.gov/api/v2/awards/{}/"


def get(gid):
    for _ in range(3):
        try:
            d = json.load(urllib.request.urlopen(URL.format(gid), timeout=60))
            fo = d.get("funding_opportunity") or {}
            return gid, {"opp_number": fo.get("number"), "goals": fo.get("goals"), "description": d.get("description")}
        except Exception:
            continue
    return gid, None


def main(data="data", since="2021-10-01", workers=8):
    raw = json.load(open(f"{data}/cache/awards_raw.json"))
    path = f"{data}/cache/award_details.json"
    have = json.load(open(path)) if os.path.exists(path) else {}
    ids = sorted({r["generated_internal_id"] for rows in raw.values() for r in rows
                  if r.get("generated_internal_id") and (r.get("Start Date") or "") >= since} - set(have))
    print(len(ids), "to fetch", flush=True)
    with ThreadPoolExecutor(workers) as ex:
        for k, (gid, d) in enumerate(ex.map(get, ids), 1):
            if d is not None:
                have[gid] = d
            if k % 100 == 0:
                json.dump(have, open(path, "w")); print(k, flush=True)
    json.dump(have, open(path, "w"))
    print("done", len(have))


if __name__ == "__main__":
    main()
