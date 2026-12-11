"""SQL access, statistics, text intelligence and insights."""
import re, sqlite3, numpy as np, pandas as pd, statsmodels.api as sm
from pathlib import Path
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor
from etl import TP
ROOT=Path(__file__).parent
Q={m[0]:m[1] for m in re.findall(r"-- name: (\w+)\n(.*?);",(ROOT/"sql/queries.sql").read_text(),re.S)}

def load(filters=None,start=None,end=None):
    """Return (filtered rows, SQL aggregates). Values are parameterised."""
    where,p=["1=1"],[]
    for col,vals in (filters or {}).items():
        assert col in {"brand","region","age_group","gender","income_band"}
        if vals: where.append(f"{col} IN ({','.join('?'*len(vals))})"); p+=list(vals)
    if start: where.append("survey_date>=?"); p.append(str(start))
    if end: where.append("survey_date<=?"); p.append(str(end))
    c=sqlite3.connect(ROOT/"data/cxbench.db")
    c.execute(f"CREATE TEMP TABLE f AS SELECT * FROM responses WHERE {' AND '.join(where)}",p)
    d=pd.read_sql("SELECT * FROM f",c); a={k:pd.read_sql(q,c) for k,q in Q.items()}; c.close()
    return d,a

def loyalty(s): return 100*((s>=9).mean()-(s<=6).mean())

def drivers(d):
    x=d.dropna(subset=TP)
    if len(x)<100: return None
    m=sm.OLS(x.csat,sm.add_constant(x[TP])).fit(cov_type="HC3")
    tree=DecisionTreeRegressor(max_depth=4,min_samples_leaf=30,random_state=0).fit(x[TP],x.csat)
    t=pd.DataFrame({"coefficient":m.params[TP],"p_value":m.pvalues[TP],"tree_importance":tree.feature_importances_,"mean_rating":x[TP].mean()})
    return t.sort_values("coefficient",ascending=False),m.rsquared

def segments(d,k=4):
    x=d.dropna(subset=TP)
    if len(x)<100: return None
    cols=TP+["loyalty"]
    lab=KMeans(k,n_init=10,random_state=0).fit_predict(StandardScaler().fit_transform(x[cols]))
    g=x.assign(segment=lab).groupby("segment")
    out=g[cols].mean(); out["customers"]=g.size()
    return out.sort_values("loyalty",ascending=False).reset_index(drop=True).rename_axis("segment (1 = happiest)").rename(index=lambda i:i+1)

def tests(d):
    rows=[]
    for col in ["brand","region","age_group","gender","income_band"]:
        g=[v.csat.values for k,v in d.groupby(col) if k!="Unknown" and len(v)>=30]
        if len(g)<2 or d.csat.nunique()<2: continue
        h,p=stats.kruskal(*g); rows.append([col,h,p])
    t=pd.DataFrame(rows,columns=["segment","H","p_value"])
    if len(t):  # Holm correction for multiple tests
        t["p_adjusted"]=sm.stats.multipletests(t.p_value,method="holm")[1]
        t["meaning"]=np.where(t.p_adjusted<.05,"Satisfaction differs between groups","No reliable difference found")
    return t

POS=set("quick easy great reliable smooth helpful clear fair friendly".split())
NEG=set("slow confusing unreliable disappointing crashing frustrating hidden unfair terrible unresolved".split())
THEMES={"onboarding":"sign","product":"product","digital_app":"app","billing":"bill|charge","support":"support"}
def feedback(d):
    x=d[d.comment.fillna("")!=""].copy()
    w=x.comment.str.lower().str.findall(r"[a-z]+")
    score=w.map(lambda t:sum(i in POS for i in t)-sum(i in NEG for i in t))
    x["sentiment"]=np.select([score>0,score<0],["Positive","Negative"],"Neutral")
    x["theme"]="other"
    for k,v in THEMES.items(): x.loc[x.comment.str.lower().str.contains(rf"\b(?:{v})"),"theme"]=k
    return x

def insights(d):
    """List of (finding, recommendation) computed from the current selection."""
    if len(d)<100: return [("Fewer than 100 responses selected.","Widen the filters before drawing conclusions.")]
    out=[]; b=d.groupby("brand").loyalty.agg(loyalty).sort_values(ascending=False)
    if len(b)>1: out.append((f"{b.index[0]} leads (Loyalty Score {b.iloc[0]:.0f}); {b.index[-1]} trails (Loyalty Score {b.iloc[-1]:.0f}).",f"Study {b.index[0]}'s practices and set a gap-closing target for {b.index[-1]}."))
    r=drivers(d)
    if r:
        t=r[0]; top=t.index[0]
        out.append((f"{top.replace('_',' ').title()} has the strongest association with satisfaction (+{t.coefficient.iloc[0]:.2f} CSAT per rating point).",f"Prioritise {top.replace('_',' ')} and test changes before scaling."))
    low=d[TP].mean().idxmin()
    out.append((f"{low.replace('_',' ').title()} is the lowest-rated touchpoint ({d[low].mean():.2f}/5).",f"Run a root-cause review of {low.replace('_',' ')}."))
    f=feedback(d); n=f[f.sentiment=="Negative"].theme.value_counts()
    if len(n): out.append((f"{n.index[0].replace('_',' ').title()} is the most common complaint ({n.iloc[0]/n.sum():.0%} of negative comments).",f"Assign an owner and track {n.index[0].replace('_',' ')} complaints monthly."))
    return out
