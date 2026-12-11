"""Synthetic data generation and ETL: raw CSV -> clean CSV + SQLite."""
import sqlite3, numpy as np, pandas as pd
BRANDS=["Aster","Borealis","Cobalt","Dunmore","Everly"]
TP=["onboarding","product","digital_app","billing","support"]
REGIONS=["North","South","East","West"]
GOOD={"onboarding":"Signing up was quick and easy","product":"Great product quality, very reliable","digital_app":"The app is smooth and helpful","billing":"Billing is clear and fair","support":"Support staff were friendly and helpful"}
BAD={"onboarding":"Sign up was slow and confusing","product":"Product is unreliable and disappointing","digital_app":"The app keeps crashing, very frustrating","billing":"Hidden charges on my bill, unfair","support":"Support wait was terrible and unresolved"}

def generate(n=5600,seed=42):
    r=np.random.default_rng(seed)
    b=r.integers(0,5,n)
    d=pd.DataFrame({"customer_id":[f"C{i:05d}" for i in range(n)],"brand":np.array(BRANDS)[b],
      "survey_date":(pd.Timestamp("2025-01-01")+pd.to_timedelta(r.integers(0,630,n),"D")).strftime("%Y-%m-%d"),
      "region":r.choice(REGIONS,n),"age_group":r.choice(["18-29","30-44","45-59","60+"],n,p=[.25,.35,.25,.15]),
      "gender":r.choice(["Female","Male","Other"],n,p=[.49,.49,.02]),"income_band":r.choice(["Low","Middle","High"],n,p=[.3,.5,.2])})
    effect=r.normal(0,.35,(5,5))+np.array([.3,.1,0,-.1,-.25])[:,None]
    s=np.clip(np.rint(3.5+effect[b]+r.normal(0,.9,(n,5))),1,5)
    score=s@np.array([.1,.3,.15,.15,.3])
    d[TP]=s
    d["csat"]=np.clip(np.rint(score+r.normal(0,.45,n)),1,5)
    d["loyalty"]=np.clip(np.rint(7.4+2.2*(score-3.5)+r.normal(0,1.4,n)),0,10)
    text=[]
    for row,v in zip(s,d.loyalty):
        good = v>=9 or (v>=7 and r.random()<.5)
        t=TP[int((row+r.random(5)*.1).argmax() if good else (row+r.random(5)*.1).argmin())]
        text.append((GOOD if good else BAD)[t])
    d["comment"]=text
    # deliberately inject quality problems
    pick=lambda p:r.random(n)<p
    d.loc[pick(.05),"brand"]=d.brand.str.upper()+" "
    m=pick(.08); d.loc[m,"survey_date"]=pd.to_datetime(d.loc[m,"survey_date"]).dt.strftime("%d/%m/%Y")
    d.loc[pick(.015),"loyalty"]=99
    for c in ["region","age_group","comment","billing"]: d.loc[pick(.03),c]=np.nan
    return pd.concat([d,d.sample(160,random_state=seed)],ignore_index=True)

def transform(raw):
    d=raw.drop_duplicates("customer_id").copy()
    d["brand"]=d.brand.str.strip().str.title()
    iso=pd.to_datetime(d.survey_date,format="%Y-%m-%d",errors="coerce")
    d["survey_date"]=iso.fillna(pd.to_datetime(d.survey_date,format="%d/%m/%Y",errors="coerce")).dt.strftime("%Y-%m-%d")
    for c in TP+["csat"]: d[c]=pd.to_numeric(d[c],errors="coerce").where(lambda x:x.between(1,5))
    d["loyalty"]=pd.to_numeric(d.loyalty,errors="coerce").where(lambda x:x.between(0,10))
    d=d[d.brand.isin(BRANDS)].dropna(subset=["loyalty","csat","survey_date"]).copy()
    d[["region","age_group","gender","income_band"]]=d[["region","age_group","gender","income_band"]].fillna("Unknown")
    d["comment"]=d.comment.fillna("")
    d["loyalty_group"]=pd.cut(d.loyalty,[-1,6,8,10],labels=["Detractor","Passive","Promoter"]).astype(str)
    return d  # missing touchpoint ratings stay null (not invented)

def run():
    raw=generate(); raw.to_csv("data/synthetic_raw.csv",index=False)
    d=transform(pd.read_csv("data/synthetic_raw.csv")); d.to_csv("data/synthetic_clean.csv",index=False)
    with sqlite3.connect("data/cxbench.db") as c:
        d.to_sql("responses",c,index=False,if_exists="replace")
        c.execute("CREATE INDEX ix ON responses(brand,survey_date)")
    print(f"raw={len(raw)} clean={len(d)}")
if __name__=="__main__": run()
