"""Excel report and five-slide deck, built from whatever selection is passed in."""
import io, pandas as pd
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Font, PatternFill
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.util import Inches as I, Pt
from pptx.dml.color import RGBColor
from analytics import *
NAVY=RGBColor(16,42,67)

def excel(d,a):
    buf=io.BytesIO(); r=drivers(d)
    sheets={"Executive Summary":pd.DataFrame(insights(d),columns=["Finding","Recommendation"]),"Brands":a["brand"],"Regions":a["region"],"Touchpoints":a["touchpoint"],"Hypothesis Tests":tests(d)}
    if r: sheets["Drivers"]=r[0].reset_index(names="touchpoint")
    with pd.ExcelWriter(buf,engine="openpyxl") as w:
        for name,t in sheets.items():
            t.round(4).to_excel(w,sheet_name=name,index=False,startrow=2); s=w.sheets[name]
            s["A1"]=f"CXBench | {name} | SYNTHETIC DATA | n={len(d):,}"; s["A1"].font=Font(bold=True,size=14)
            for c in s[3]: c.font=Font(bold=True,color="FFFFFF"); c.fill=PatternFill("solid",fgColor="102A43")
            for i,c in enumerate(t.columns): s.column_dimensions[chr(65+i)].width=85 if c in("Finding","Recommendation") else 18
        s=w.sheets["Brands"]; ch=BarChart(); ch.title="Loyalty Score by brand"; end=3+len(a["brand"])
        ch.add_data(Reference(s,min_col=3,min_row=3,max_row=end),titles_from_data=True); ch.set_categories(Reference(s,min_col=1,min_row=4,max_row=end))
        ch.x_axis.delete=False; ch.y_axis.delete=False; s.add_chart(ch,"A12")
    return buf.getvalue()

def deck(d,a):
    p=Presentation(); p.slide_width,p.slide_height=I(13.333),I(7.5)
    def slide(title):
        s=p.slides.add_slide(p.slide_layouts[5]); t=s.shapes.title
        t.left,t.top,t.width,t.height=I(.6),I(.3),I(12.1),I(1); t.text=title
        t.text_frame.paragraphs[0].font.size=Pt(28); t.text_frame.paragraphs[0].font.color.rgb=NAVY
        text(s,"CXBench · Synthetic data for demonstration",.6,6.8,12,.4,11); return s
    def text(s,body,x,y,w,h,size=18):
        tf=s.shapes.add_textbox(I(x),I(y),I(w),I(h)).text_frame; tf.word_wrap=True; tf.text=body
        for q in tf.paragraphs: q.font.size=Pt(size); q.space_after=Pt(14)
    def chart(s,cats,vals,name):
        c=CategoryChartData(); c.categories=cats; c.add_series(name,[round(float(v),2) for v in vals])
        g=s.shapes.add_chart(51,I(.6),I(1.6),I(7.8),I(4.9),c).chart; g.has_legend=False; g.has_title=True; g.chart_title.text_frame.text=name
        pl=g.plots[0]; pl.has_data_labels=True; pl.data_labels.number_format="0.00" if "coef" in name or "Mean" in name else "0.0"; g.category_axis.tick_label_position=-4134; pl.data_labels.number_format_is_linked=False
    ins=insights(d); b=a["brand"]
    s=slide("Executive summary")
    text(s,f"Loyalty Score {loyalty(d.loyalty):.1f}   |   CSAT {d.csat.mean():.2f}/5   |   {len(d):,} responses",.6,1.5,12,.6,24)
    text(s,"\n".join(f for f,_ in ins),.6,2.5,12,4)
    s=slide(f"{b.brand.iloc[0]} leads the brand ranking on Loyalty Score"); chart(s,list(b.brand),b.loyalty,"Loyalty Score")
    text(s,"\n".join(f"{x.brand}: CSAT {x.csat:.2f}, detractors {x.detractors:.0f}%" for x in b.itertuples()),8.8,1.8,4,4.6,16)
    m=d[TP].mean().sort_values(); s=slide(f"{m.index[0].replace('_',' ').title()} is the weakest journey touchpoint")
    chart(s,[i.replace("_"," ") for i in m.index],m,"Mean rating (1-5)")
    gap=d.groupby("loyalty_group")[TP].mean(); 
    if {"Promoter","Detractor"}<=set(gap.index):
        g=(gap.loc["Promoter"]-gap.loc["Detractor"]).sort_values(ascending=False)
        text(s,"Promoter minus detractor rating\n"+"\n".join(f"{k.replace('_',' ')}: {v:.2f}" for k,v in g.items()),8.8,1.8,4,4.6,16)
    r=drivers(d); s=slide("What is associated with satisfaction")
    if r:
        chart(s,[i.replace("_"," ") for i in r[0].index],r[0].coefficient,"Regression coefficient")
        text(s,f"The five touchpoints explain {r[1]:.0%} of variation in satisfaction.\nEach bar is the CSAT change per one-point rating increase, holding the others constant.\nThese are associations, not proof of cause.",8.8,1.8,4,4.6,16)
    s=slide("Recommended actions"); text(s,"\n".join(f"{i}. {rec}" for i,(_,rec) in enumerate(ins,1)),.6,1.7,12,4.8,22)
    buf=io.BytesIO(); p.save(buf); return buf.getvalue()

if __name__=="__main__":
    d,a=load()
    (ROOT/"reports/CXBench_Report.xlsx").write_bytes(excel(d,a)); (ROOT/"reports/CXBench_Executive_Deck.pptx").write_bytes(deck(d,a))
    for f,r in insights(d): print(f,"->",r)
