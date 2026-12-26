# Zippto Night Owl: are late-night orders making or losing money?

## 1. Introduction
Zippto is a 10-minute grocery delivery app in four cities. It launched midnight-to-4 AM delivery on 28 September 2026. This project was built for the AccioJob Round 2 Data Analyst (Gen AI) Build Challenge.

## 2. Problem statement
The CFO believes night delivery loses money. The Growth Team believes it builds customer habits.

## 3. Business objectives
Measure night demand, service and profit; find the cities losing most; test whether free delivery increases night ordering.

## 4. Dataset
About 340,000 raw order rows over 16 weeks from 3 August 2026, plus customers, stores, riders, experiment groups and cost files. Source: the official challenge ZIP (v1.1). The dataset is **not** included in this repository because no redistribution permission is stated.

## 5. Tech stack
Python 3.12+, pandas, NumPy, DuckDB (SQL), pytest, Git.

## 6. Architecture
`raw ZIP -> inspect -> clean -> processed CSV -> DuckDB SQL + pandas check -> validation -> answers.md`

## 7. Folder structure
```
zippto-night-owl/
├── data/               raw and processed data (git-ignored)
├── docs/               answers, data dictionary, cleaning notes, guides
├── queries/            q01 to q12 SQL
├── reports/            data quality report, diagnostics, results
├── src/                config, download, inspect, clean, analysis, validation, report
├── tests/              pytest suite
├── run_all.py
└── requirements.txt
```

## 8. Data cleaning
Removed 3,702 duplicate rows, excluded test and cancelled orders, unified 13 city spellings into 4, converted 102,224 UTC stamps to IST and linked refunds to original orders. Details: [docs/data_cleaning.md](docs/data_cleaning.md).

## 9. Questions and results
Full SQL, method and limits: [docs/answers.md](docs/answers.md). "Since launch" applies to Q2 to Q9 and Q12.

| # | Question | Result |
|---|---|---|
| 1 | Delivered orders, 16 weeks | 316,981 |
| 2 | Net GMV by city | 1. Bengaluru Rs 32,123,772; 2. Mumbai Rs 29,164,027; 3. Gurugram Rs 17,017,373; 4. Hyderabad Rs 16,815,853 |
| 3 | Night share of orders | 16.89% |
| 4 | AOV, night / day | Rs 475.08 / Rs 575.30 |
| 5 | On time, night / day | 80.31% / 66.58% |
| 6 | Contribution margin per order, night / day | **-Rs 21.52** / Rs 97.17 |
| 7 | Most negative night city | Hyderabad, -Rs 52.14 (Gurugram -50.65, Mumbai -9.41, Bengaluru -1.77) |
| 8 | Night repeat rate | 85.72% (7,687 of 8,968) |
| 9 | Refund rate, night / day | 2.72% / 1.81% |
| 10 | Duplicate rows removed | 3,702 |
| 11 | Raw UTC rows | 102,224 |
| 12 | Night orders per assigned user | free 0.7467 (15,754 / 21,098), control 0.6501 (13,589 / 20,902), lift **+14.86%** |

## 10. SQL methodology
One file per question, run by DuckDB on the cleaned tables (Q10 and Q11 use raw rows). Store-nights are generated as 16 night-enabled stores x 56 nights, so a night with no orders is still charged. The experiment uses a LEFT JOIN from assigned users.

## 11. Business insights
- **The CFO is right about today's economics.** Night lost about Rs 6.3 lakh in 8 weeks after store costs.
- **The loss comes from fixed store cost.** Orders earn Rs 48.71 each before it. Break-even is about 47 orders per store-night; the average is 33.
- **The Growth Team has partial support.** 85.7% of night customers ordered at night again, but this is not causal proof of a habit.
- **Free delivery buys volume at a price.** Orders per user rose 14.9%, while night margin per assigned user (before store cost) fell from Rs 40.30 to Rs 27.82.
- **Options to test:** charge a night fee, limit night delivery to stronger stores, and pilot changes in Hyderabad and Gurugram first. These are hypotheses, not proven fixes.

## 12. Installation (Windows PowerShell)
```powershell
cd zippto-night-owl
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 13. Run
```powershell
.\.venv\Scripts\python.exe run_all.py
```
The first step downloads the data. If that fails, save the official ZIP as `data\raw\zippto_night_owl_v1.1.zip` and run again.

## 14. Limitations
- Results cover 8 weeks after launch.
- The cost sheet excludes refunds from net revenue and has no day store cost.
- The extra cost of rider or staff idle time is not modelled beyond the given rates.
- Some night orders may be day demand that moved to night.

## 15. Dashboard and report
To be added later.
