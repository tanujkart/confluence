import sys, json, pickle; sys.path.insert(0,'.')
from grantscout.awards import by_agency
from grantscout.agencies import load_profiles
from grantscout.backtest import backtest
aw=by_agency(json.load(open("data/cache/awards_raw.json"))); opps=pickle.load(open("data/cache/hist_opps.pkl","rb")); P=load_profiles("data/agencies")
def agg(rep,sp):
    tp=sum(len(r[sp]["caught"]) for r in rep.values()); n=sum(r[sp]["surfaced"] for r in rep.values()); pos=sum(r[sp]["positives"] for r in rep.values()); return tp,n,pos
f1=lambda a: 2*(a[0]/a[2])*(a[0]/max(a[1],1))/max(a[0]/a[2]+a[0]/max(a[1],1),1e-9)
print("history_q  | TUNE caught/pos surfaced F1 | TEST caught/pos surfaced prec>=")
for q in (0.0,0.5,0.75,0.9,0.95):
    rep=backtest(opps,P,aw,history_q=q); a=agg(rep,"tune"); b=agg(rep,"test")
    print(f"  {q:4.2f}     | {a[0]:>3}/{a[2]} {a[1]:>4} {f1(a):.3f}        | {b[0]:>3}/{b[2]} {b[1]:>4} {b[0]/b[1]:.0%}")
