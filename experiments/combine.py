import sys; sys.path.insert(0,'.')
import numpy as np
from experiments.scorers import *
res={}
for c,prof in profs.items():
    pos=positives(opps,aw[c]); y=np.array([o.id in pos for o in opps])
    res[c]=(y,score(prof,"whole","long",2,False),history(c))
def stats(y,s,h,t,mask,hist_on):
    hit=(s>=t)|((h>=1)&hist_on) if hist_on else (s>=t)
    p=y&mask; k=hit&mask
    tp=(k&p).sum(); return tp/max(p.sum(),1), tp/max(k.sum(),1), k.sum(), p.sum()
grid=np.arange(0.10,0.45,0.01)
for hist_on in (False,True):
    best=max(grid,key=lambda t: np.mean([ (lambda r: 2*r[0]*r[1]/max(r[0]+r[1],1e-9))(stats(*res[c],t,tune,hist_on)) for c in res]))
    print(f"\n{'TEXT + HISTORY' if hist_on else 'TEXT ONLY'}  threshold chosen on tune years = {best:.2f}")
    for c in res:
        rt=stats(*res[c],best,tune,hist_on); rs=stats(*res[c],best,test,hist_on)
        print(f"  {c:5} tune: recall {rt[0]:.0%} prec {rt[1]:.0%} surfaced {rt[2]:>3}   | TEST: recall {rs[0]:.0%} prec {rs[1]:.0%} surfaced {rs[2]:>3} of {int(test.sum())} (positives {rs[3]})")
# new-program discovery: positives whose program the agency had never won before
best=0.20
print("\nNEW-PROGRAM discovery (positives with no prior win), text only at t=%.2f"%best)
for c,(y,s,h) in res.items():
    m=y&(h==0); print(f"  {c:5} new-program positives {m.sum():>3}; caught by text: {(s[m]>=best).mean() if m.sum() else float('nan'):.0%}")
