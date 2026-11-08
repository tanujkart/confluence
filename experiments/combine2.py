import sys; sys.path.insert(0,'.')
import numpy as np
from experiments.scorers import *
res={}
for c,prof in profs.items():
    pos=positives(opps,aw[c]); y=np.array([o.id in pos for o in opps])
    res[c]=(y,score(prof,"whole","long",2,False),history(c))
def st(c,q,mask,hist_on):
    y,s,h=res[c]; t=np.quantile(s[tune],q)           # threshold ALWAYS derived from tune years only
    hit=(s>=t)|((h>=1) if hist_on else False)
    p=y&mask; k=hit&mask; tp=(k&p).sum()
    return tp/max(p.sum(),1), tp/max(k.sum(),1), int(k.sum()), int(p.sum()), t
f1=lambda r: 2*r[0]*r[1]/max(r[0]+r[1],1e-9)
qs=np.arange(0.80,0.996,0.005)
for hist_on in (False,True):
    q=max(qs,key=lambda q: np.mean([f1(st(c,q,tune,hist_on)) for c in res]))
    print(f"\n{'TEXT + HISTORY' if hist_on else 'TEXT ONLY'}: text threshold = top {1-q:.1%} of scores (chosen on tune years)")
    for c in res:
        a=st(c,q,tune,hist_on); b=st(c,q,test,hist_on)
        print(f"  {c:5} tune: recall {a[0]:.0%} prec {a[1]:.0%} n={a[2]:>3} | TEST: recall {b[0]:.0%} prec {b[1]:.0%} surfaced {b[2]:>3} (pos {b[3]}) t={b[4]:.3f}")
q=0.97
print("\nNEW-PROGRAM discovery (positives with NO prior win), text only, top 3%:")
for c,(y,s,h) in res.items():
    m=y&(h==0); t=np.quantile(s[tune],q); print(f"  {c:5} new-program positives {m.sum():>3}; caught by text: {(s[m]>=t).mean():.0%}  (random would be ~3%)")
