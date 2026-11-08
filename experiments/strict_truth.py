import sys, json, pickle; sys.path.insert(0,'.')
from grantscout.awards import by_agency
from grantscout.agencies import load_profiles
from grantscout.backtest import backtest
from grantscout.pipeline import Rules
aw=by_agency(json.load(open("data/cache/awards_raw.json"))); opps=pickle.load(open("data/cache/hist_opps.pkl","rb")); P=load_profiles("data/agencies")
det=json.load(open("data/cache/award_details.json")); raw=json.load(open("data/cache/awards_raw.json"))
real=lambda n: n and n.upper() not in ("NOT APPLICABLE","N/A","NONE","")
bynum={o.number.strip().upper():o.id for o in opps if o.number}
strict={"DACS":set(),"DEQ":set(),"NCEM":set()}
for rec,code in (("DACS","DACS"),("DEQ","DEQ"),("DPS","NCEM")):
    for r in raw[rec]:
        d=det.get(r["generated_internal_id"])
        if d and real(d["opp_number"]) and d["opp_number"].strip().upper() in bynum:
            if code=="NCEM" and r["Awarding Sub Agency"]!="Federal Emergency Management Agency": continue
            strict[code].add(bynum[d["opp_number"].strip().upper()])
print("exactly-confirmed wins in pool:",{k:len(v) for k,v in strict.items()})
def agg(rep,sp):
    tp=sum(len(r[sp]["caught"]) for r in rep.values()); n=sum(r[sp]["surfaced"] for r in rep.values()); pos=sum(r[sp]["positives"] for r in rep.values()); return tp,n,pos
for name,rules in (("no resemblance gate (history_sim=0)",Rules(history_sim=0.0)),("with gate (history_sim=0.10)",Rules(history_sim=0.10))):
    rep=backtest(opps,P,aw,rules=rules); a=agg(rep,"tune"); b=agg(rep,"test")
    ex=sum(1 for c in strict for i in strict[c] if i in rep[c]["_matches"]); tot=sum(len(v) for v in strict.values())
    surf=sum(len(r["_matches"]) for r in rep.values())
    print(f"{name:38} ALN-truth TEST recall {b[0]}/{b[2]} prec>= {b[0]/b[1]:.0%} surfaced {b[1]} | STRICT exact-opportunity wins surfaced {ex}/{tot} | total surfaced (all yrs) {surf}")
