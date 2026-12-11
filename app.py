import pandas as pd, plotly.express as px, streamlit as st
from analytics import *
from reports import excel, deck
import etl, os
st.set_page_config("CXBench",layout="wide"); os.chdir(ROOT)
if not (ROOT/"data/cxbench.db").exists(): etl.run()
st.title("CXBench"); st.caption("Customer experience benchmarking · All data is SYNTHETIC")
try: base,_=load()
except Exception as e: st.error(f"Database error: {e}. Run: python etl.py"); st.stop()
sb=st.sidebar; sb.header("Filters")
lo,hi=pd.to_datetime(base.survey_date).agg(["min","max"]).dt.date
dr=sb.date_input("Survey dates",(lo,hi),min_value=lo,max_value=hi)
if len(dr)!=2: st.info("Pick an end date."); st.stop()
fl={c:sb.multiselect(c.replace("_"," ").title(),sorted(base[c].unique())) for c in ["brand","region","age_group","gender","income_band"]}
d,a=load(fl,*dr)
if d.empty: st.warning("No responses match these filters."); st.stop()
show=lambda f:st.plotly_chart(f,width="stretch")
T=st.tabs(["Executive","Benchmarking","Journey","Statistics","Feedback","Insights & Reports"])
with T[0]:
    k=st.columns(6)
    for c,(n,v) in zip(k,[("Responses",f"{len(d):,}"),("Loyalty Score",f"{loyalty(d.loyalty):.1f}"),("CSAT /5",f"{d.csat.mean():.2f}")]+[(g+"s",f"{(d.loyalty_group==g).mean():.1%}") for g in ["Promoter","Passive","Detractor"]]): c.metric(n,v)
    show(px.bar(a["brand"],x="brand",y=["promoters","passives","detractors"],title="Loyalty Score composition (%)",color_discrete_sequence=["#1b9e77","#bbbbbb","#d95f02"]))
    show(px.line(a["monthly"],x="month",y="loyalty",color="brand",title="Monthly Loyalty Score"))
with T[1]:
    st.dataframe(a["brand"].round(2),hide_index=True)
    for v,t in [("loyalty","Loyalty Score by region"),("csat","CSAT by region")]:
        show(px.imshow(a["region"].pivot(index="brand",columns="region",values=v),text_auto=".1f" if v=="loyalty" else ".2f",title=t,color_continuous_scale="RdYlGn",aspect="auto"))
    tp=a["touchpoint"].set_index("brand")
    show(px.imshow(tp-d[TP].mean(),text_auto=".2f",title="Strengths (+) and weaknesses (-) vs selection average",color_continuous_scale="RdBu",color_continuous_midpoint=0,aspect="auto"))
    if len(tp)<2: st.info("Select two or more brands to compare relative strengths.")
with T[2]:
    show(px.bar(d[TP].mean().sort_values(),orientation="h",title="Mean touchpoint rating"))
    show(px.bar(d.groupby("loyalty_group")[TP].mean().T,barmode="group",title="Ratings by Loyalty Score group (experience gaps)"))
    show(px.bar((d[TP]<=2).sum()/d[TP].notna().sum()*100,title="Share of low (1-2) ratings, %"))
with T[3]:
    r=drivers(d)
    if r:
        st.subheader("Satisfaction drivers"); st.dataframe(r[0].round(4))
        st.write(f"Together the touchpoints explain {r[1]:.0%} of CSAT variation. A coefficient is the CSAT change associated with a one-point rating rise. Tree importance is a second, non-linear view. Neither proves cause.")
        st.subheader("Customer segments (k-means)"); st.dataframe(segments(d).round(2))
        st.caption("Segment 1 has the highest Loyalty Score rating; compare rows to see what lower segments lack.")
    else: st.warning("At least 100 complete responses are needed for modelling.")
    st.subheader("Hypothesis tests (Kruskal-Wallis, Holm-adjusted)"); st.dataframe(tests(d),hide_index=True)
with T[4]:
    f=feedback(d)
    if f.empty: st.info("No comments in this selection.")
    else:
        show(px.histogram(f,x="brand",color="sentiment",barnorm="percent",title="Sentiment mix (%)"))
        show(px.histogram(f,x="theme",color="sentiment",barmode="group",title="Praise and complaint themes"))
        st.subheader("Most common complaints"); st.dataframe(f[f.sentiment=="Negative"].comment.value_counts().head(8))
with T[5]:
    for finding,rec in insights(d): st.markdown(f"**{finding}**  \n{rec}")
    if st.button("Prepare downloads"):
        st.download_button("Excel report",excel(d,a),"CXBench_Report.xlsx")
        st.download_button("Five-slide deck",deck(d,a),"CXBench_Deck.pptx",on_click="ignore")
    st.download_button("Filtered data (CSV)",d.to_csv(index=False),"cxbench_filtered.csv")
