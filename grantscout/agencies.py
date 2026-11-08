from __future__ import annotations
import glob, os, yaml
from .models import AgencyProfile, ProfileItem


def load_profiles(dirpath: str) -> dict[str, AgencyProfile]:
    out = {}
    for f in sorted(glob.glob(os.path.join(dirpath, "*.yaml"))):
        d = yaml.safe_load(open(f))
        items = [ProfileItem(id=i["id"], text=i["text"], kind=i.get("kind", "goal"), weight=i.get("weight", 1.0),
                             source=i.get("source", d.get("source", "")), keywords=tuple(i.get("keywords", ())))
                 for i in d["items"]]
        out[d["code"]] = AgencyProfile(d["code"], d["name"], items, tuple(d.get("excluded_topics", ())))
    return out


def add_project_need(profile: AgencyProfile, text: str, who: str = "employee", weight: float = 1.3,
                     keywords: tuple[str, ...] = ()) -> ProfileItem:
    """Employee-entered project needs sit alongside plan goals and outrank them slightly (real, funded intent)."""
    item = ProfileItem(id=f"need-{len([i for i in profile.items if i.kind=='project_need'])+1}", text=text,
                       kind="project_need", weight=weight, source=f"entered by {who}", keywords=keywords)
    profile.items.append(item)
    return item
