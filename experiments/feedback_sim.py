import sys, json, pickle, random; sys.path.insert(0,'.')
from grantscout.awards import by_agency
from grantscout.agencies import load_profiles
from grantscout.backtest import backtest
from grantscout.feedback import FeedbackStore, FeedbackModel
aw=by_agency(json.load(open("data/cache/awards_raw.json"))); opps=pickle.load(open("data/cache/hist_opps.pkl","rb")); P=load_profiles("data/agencies")
base=backtest(opps,P,aw,use_history=False)       # text-only: where feedback should matter most
def tot(rep,sp):
    tp=sum(len(r[sp]["caught"]) for r in rep.values()); n=sum(r[sp]["surfaced"] for r in rep.values()); pos=sum(r[sp]["positives"] for r in rep.values())
    return tp,n,pos
for frac in (0.3,1.0):
    random.seed(7); st=FeedbackStore()
    for code,r in base.items():
        for oid,m in r["_matches"].items():
            if m.opportunity.post_date.year in (2022,2023) and random.random()<frac:
                st.vote(m,"good" if oid in r["_positives"] else "bad","sim",reason="wrong_topic")
    rep=backtest(opps,P,aw,use_history=False,feedback=FeedbackModel(st.votes()))
    b=tot(base,"test"); a=tot(rep,"test")
    print(f"votes on {frac:.0%} of tune-year matches ({len(st.votes())} votes): TEST before: caught {b[0]}/{b[2]}, surfaced {b[1]}, prec>= {b[0]/b[1]:.1%} | after: caught {a[0]}/{a[2]}, surfaced {a[1]}, prec>= {a[0]/a[1]:.1%}")
