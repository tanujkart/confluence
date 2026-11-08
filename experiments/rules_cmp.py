import sys, json, pickle; sys.path.insert(0,'.')
from grantscout.awards import by_agency
from grantscout.agencies import load_profiles
from grantscout.backtest import backtest
from grantscout.pipeline import Rules
aw=by_agency(json.load(open("data/cache/awards_raw.json"))); opps=pickle.load(open("data/cache/hist_opps.pkl","rb")); P=load_profiles("data/agencies")
cfgs={"min2":Rules(2,False),"min3":Rules(3,False),"min2+phrase":Rules(2,True),"min3+phrase":Rules(3,True)}
def agg(rep,sp):
    tp=sum(len(r[sp]["caught"]) for r in rep.values()); n=sum(r[sp]["surfaced"] for r in rep.values()); pos=sum(r[sp]["positives"] for r in rep.values())
    return tp/pos, tp/max(n,1), n
for use_hist in (False,True):
    print("\n==", "TEXT+HISTORY" if use_hist else "TEXT ONLY")
    for name,r in cfgs.items():
        rep=backtest(opps,P,aw,use_history=use_hist,rules=r)
        a=agg(rep,"tune"); b=agg(rep,"test"); f=lambda x:2*x[0]*x[1]/max(x[0]+x[1],1e-9)
        print(f"  {name:12} tune: recall {a[0]:.0%} prec>= {a[1]:.0%} F1 {f(a):.3f} n={a[2]:>3} | test: recall {b[0]:.0%} prec>= {b[1]:.0%} F1 {f(b):.3f} n={b[2]:>3}")
