# Alteryx build guide (mirrors etl.py; not built or tested in Alteryx)
1. **Input Data**: data/synthetic_raw.csv, field types as string.
2. **Unique** on customer_id (keep U output).
3. **Data Cleansing**: trim whitespace and title-case `brand`. Leave null ratings as null.
4. **Formula**:
   - `survey_date`: IF Contains([survey_date],"/") THEN DateTimeParse([survey_date],"%d/%m/%Y") ELSE DateTimeParse([survey_date],"%Y-%m-%d") ENDIF
   - each touchpoint and csat: IF ToNumber([x])>=1 AND ToNumber([x])<=5 THEN ToNumber([x]) ELSE Null() ENDIF (set output type Double with a Select tool)
   - region, age_group: IF IsEmpty([x]) THEN "Unknown" ELSE [x] ENDIF
5. **Filter**: !IsEmpty([loyalty]) AND ToNumber([loyalty])>=0 AND ToNumber([loyalty])<=10 AND !IsNull([csat]) AND !IsNull([survey_date])
6. **Formula** `loyalty_group`: IF ToNumber([loyalty])>=9 THEN "Promoter" ELSEIF ToNumber([loyalty])>=7 THEN "Passive" ELSE "Detractor" ENDIF
7. **Formula** `loyalty_points`: IF [loyalty_group]="Promoter" THEN 100 ELSEIF [loyalty_group]="Detractor" THEN -100 ELSE 0 ENDIF
8. **Summarize**: group by brand; Avg(loyalty_points) as brand_loyalty; Avg(csat) as brand_csat.
9. **Join** step 7 (left) to step 8 (right) on brand.
10. **Output Data**: SQLite table `responses_alteryx`; second Output for the brand summary CSV.

Check: row count must equal the `clean=` count printed by etl.py.
