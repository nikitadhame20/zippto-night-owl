# Zippto Night Owl | India AI Open Round 2
Decision analytics for the midnight grocery pilot, 3 Aug–22 Nov 2026.

## Run locally
```bash
python -m pip install -r requirements.txt
python analysis.py
streamlit run app.py
```
The analysis automatically downloads the official challenge dataset if data/orders.csv is absent. The precomputed, cleaned Parquet and aggregate CSVs in results/ let the dashboard run without a fresh download. Raw files are intentionally excluded from Git.

## Files
- analysis.py: source of truth; audits, cleaning, store-night spine, unit economics, SQL Q1–Q12 and experiment.
- questions.sql: answer queries (SQLite tables/views built by analysis.py).
- results/answers.json: exact SQL output for every question.
- results/audit.json, unit_economics.csv, hourly.csv: reconciliation and economics.
- results/experiment.csv, balance.json, weekly.csv: ITT experiment, randomisation and weekly effects.
- app.py: Streamlit dashboard; starts with all cities/groups and launch weeks 9–16.
- Zippto_Report.pdf: report including one-page CFO memo, answers and methodological notes.

## Publish
Create a new public GitHub repository (after 21 Dec 2026), add these files excluding data/ and commit. In Streamlit Community Cloud, create an app from that public repository, branch main, entrypoint app.py. Test the URL in an incognito window. Submit the public repository, PDF URL and live Streamlit URL.

## Definitions
Night = 00:00 inclusive to 04:00 exclusive IST. Refunds link via the -R suffix to delivered purchases, using parent order date and city. Cost sheet's explicit formula is authoritative; refunds reduce net GMV, not baseline margin, with refund sensitivity discussed in report. Fixed cost includes all 16 enabled stores × 56 nights, using a calendar spine. The actual dataset has no zero-order store-nights but the query subtracts idle cost separately if present.

Assignment-based experiment includes all 42,000 assigned customers, including zero orders. Confidence intervals are user-level normal approximations (ratio delta method for per-order outcomes), not order-level independent tests. This estimates the effect of the free-delivery policy, not the causal effect of launching nights.

## Bonus
- results/day_habit.csv: descriptive daytime demand among night users vs non-night users.
- results/forecast.csv and forecast_backtest.csv: four-week moving-average forecast and rolling-origin validation.
- WALKTHROUGH.md: preparation questions and actual AI-assisted validation issue.

To regenerate the report: install reportlab and matplotlib, then run python make_report.py.
