import sys, json, pickle, re, collections, itertools; sys.path.insert(0,'.')
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import roc_auc_score
from grantscout.awards import by_agency
from grantscout.agencies import load_profiles
from grantscout.backtest import positives, alns
from grantscout.text import tokens, sentences
from experiments.diag import RX
aw=by_agency(json.load(open("data/cache/awards_raw.json")))
opps=[o for o in pickle.load(open("data/cache/hist_opps.pkl","rb")) if o.post_date and not RX.search(o.title)]
profs=load_profiles("data/agencies")
yr=np.array([o.post_date.year for o in opps]); tune=yr<=2023; test=yr>=2024
print("pool",len(opps),"tune",tune.sum(),"test",test.sum())

def chunks(text):
    parts=[]
    for s in re.split(r"[;:]\s+|,\s+(?:and|or)\s+|\s+and\s+(?=[a-z]+ing\b)", text):
        if len(tokens(s))>=3: parts.append(s)
    return parts or [text]

def otext(o,mode):
    if mode=="short": return f"{o.title}. {o.title}. {' '.join(o.funding_categories)}. {o.summary[:600]}"
    return f"{o.title}. {o.title}. {' '.join(o.funding_categories)}. {o.summary[:2500]}"

def score(prof, item_mode, o_mode, ngram, agg=False):
    an=(lambda t: tokens(t)) if ngram==1 else (lambda t: (lambda w: w+[a+"_"+b for a,b in zip(w,w[1:])])(tokens(t)))
    items=[(i.text,i.weight) for i in prof.items]
    if agg: items=[(" ".join(t for t,_ in items),1.0)]
    elif item_mode=="chunk": items=[(c,w) for t,w in items for c in chunks(t)]
    docs=[otext(o,o_mode) for o in opps]
    v=TfidfVectorizer(analyzer=an,sublinear_tf=True).fit(docs+[t for t,_ in items])
    S=(v.transform(docs)@v.transform([t for t,_ in items]).T).toarray()*np.array([w for _,w in items])
    return S.max(1)

def history(code):
    h=np.zeros(len(opps)); wins=collections.defaultdict(list)
    for a in aw[code]:
        if a.start: wins[a.aln].append(a.start)
    for k,o in enumerate(opps):
        h[k]=sum(1 for l in alns(o) for d in wins.get(l,[]) if d<o.post_date)
    return h

if __name__=="__main__":
    variants={"A baseline":("whole","long",1,False),"B chunk":("chunk","long",1,False),"C short-opp":("whole","short",1,False),
              "D bigram":("whole","long",2,False),"E chunk+short":("chunk","short",1,False),"F chunk+short+bigram":("chunk","short",2,False),"G agg-profile":("whole","long",1,True)}
    for c,prof in profs.items():
        pos=positives(opps,aw[c]); y=np.array([o.id in pos for o in opps])
        print(f"\n{c}: positives tune {y[tune].sum()} test {y[test].sum()}")
        for name,args in variants.items():
            s=score(prof,*args)
            print(f"  {name:22} AUC tune {roc_auc_score(y[tune],s[tune]):.3f}  test {roc_auc_score(y[test],s[test]):.3f}")
        h=history(c); print(f"  {'history only (prior wins>0)':22} AUC tune {roc_auc_score(y[tune],h[tune]):.3f}  test {roc_auc_score(y[test],h[test]):.3f}; pos with history: {(h[y]>0).mean():.0%}")
