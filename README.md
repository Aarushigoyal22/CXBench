# CXBench
Customer experience and competitive benchmarking platform. **All data, brands and comments are synthetic.** Independent project with no affiliation to any research or consulting firm.

## Setup (Python 3.10+)
    pip install -r requirements.txt
    python etl.py        # generate, clean, load SQLite
    python reports.py    # Excel report and deck
    streamlit run app.py

## Layout
etl.py (generate + ETL) · sql/queries.sql · analytics.py · reports.py · app.py · notebooks/ · alteryx/ · data/ · reports/

## Method notes and limits
- Duplicates are removed by customer_id; rows with invalid Loyalty Score, CSAT or date are dropped; missing touchpoint ratings stay null.
- CSAT is the mean 1-5 rating. Regression is OLS on an ordinal outcome (robust errors), so read it as indicative.
- Sentiment uses a small transparent word list tuned to the templated comments. Real feedback needs a trained model.
- Relationships were designed into the synthetic data, so findings demonstrate method, not market facts.
