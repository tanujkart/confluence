import sys, json, pickle, re, collections; sys.path.insert(0,'.')
from grantscout.awards import by_agency
from grantscout.agencies import load_profiles
from grantscout.backtest import positives
from grantscout.scoring import Scorer
from grantscout.eligibility import reject_reasons, find_blockers, missing_fields
from dataclasses import replace
STATES="Alabama Alaska Arizona Arkansas California Colorado Connecticut Delaware Florida Georgia Hawaii Idaho Illinois Indiana Iowa Kansas Kentucky Louisiana Maine Maryland Massachusetts Michigan Minnesota Mississippi Missouri Montana Nebraska Nevada Hampshire Jersey Mexico York Dakota Ohio Oklahoma Oregon Pennsylvania Rhode Tennessee Texas Utah Vermont Virginia Washington Wisconsin Wyoming Dakota".split()
RX=re.compile(r"\b("+"|".join(STATES)+r")\b")
aw=by_agency(json.load(open("data/cache/awards_raw.json")))
opps=[o for o in pickle.load(open("data/cache/hist_opps.pkl","rb")) if o.post_date]
profs=load_profiles("data/agencies")
sc=Scorer(opps,list(profs.values()))
for c in profs:
    pos=positives(opps,aw[c]); byid={o.id:o for o in opps}
    other=[i for i in pos if RX.search(byid[i].title)]
    clean=[i for i in pos if i not in other]
    why=collections.Counter(); bl=collections.Counter()
    for i in clean:
        o=byid[i]; a=replace(o,status="forecasted" if o.is_forecast else "posted")
        r=reject_reasons(a,o.post_date)
        if r: why["gate: "+r[0][:40]]+=1; continue
        s,_,ov=sc.best_item(o,profs[c])
        if s<0.15: why["score<0.15"]+=1
        elif len(ov)<2: why["overlap<2"]+=1
        else: why["surfaced"]+=1
        for b in find_blockers(o): bl[(b.code,b.severity)]+=1
        for m in missing_fields(o): bl["MISSING "+m]+=1
    print(c,"positives",len(pos),"other-state-named",len(other),"clean",len(clean)); print("  ",dict(why)); print("  ",dict(bl))
