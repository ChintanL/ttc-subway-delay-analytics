# TTC Subway Delay Analytics

Toronto's subway lost **53% more time to delays** in January to October 2025 than in the same months of 2019. This project finds out why, and tests where extra responders would be closest to the problem.

It covers 161,456 TTC incident records from January 2018 to October 2025, using SQL (DuckDB), Python, an interactive dashboard and a Power BI-ready star schema.

![Dashboard](docs/dashboard.png)

To explore the dashboard, open `docs/index.html` in a browser.

## What I found

| Question | Answer |
|---|---|
| Is it getting worse? | Lost time rose from 37,860 minutes in 2019 to 58,109 in 2025 (January to October each year). It has been roughly level since 2022, and fell 5.8% in 2025. |
| Are delays longer too? | Yes. 15.7% of delays ran past 10 minutes in 2025, up from 10.1% in 2019. |
| What drove the rise? | Security and disorder incidents account for about 55% of the added minutes from 2019 to 2024, mostly because there were more of them. Signals, track and power add 24%. |
| Where is time lost? | Bloor-Yonge ranks first. Sheppard West rose from 24th to 5th in the last 12 months, helped by one 900-minute weather closure. |
| Would fixed response posts help? | Partly. The 20 best station shifts, chosen on 2023–24 data, were near 8% of 2025 medical and security delay time. The same hours spread evenly would reach 3%. |
| Can weekly delays be forecast? | To within about 12%. Gradient boosting beat a 4-week average by only 2%, so I would use the average. |

**Recommendation:** put the first fixed posts at Bloor-Yonge on weekday afternoons and evenings, and use roaming teams elsewhere. Even 100 targeted shifts would sit near only 31% of the delay time, because incidents are spread so widely.

## How it works

```
data/raw (8 Excel files, 52 sheets)
   -> src/pipeline.py + src/clean.py    combine, standardise stations, lines and codes
   -> sql/01_star_schema.sql            remove duplicates, build 4 dimensions and 1 fact table
   -> sql/02_quality_checks.sql         stop the run if totals do not reconcile
   -> sql/analysis/*.sql                7 business questions
   -> src/forecast.py                   52-week rolling backtest
   -> docs/index.html, powerbi/         dashboard and Power BI files
```

Cleaning included:

- 1,335 raw station spellings mapped to 75 stations, with 0.5% of rows left unmapped
- 70 raw line codes mapped to 4 lines
- 229 duplicate rows removed

SQL techniques used: CTEs, `ROW_NUMBER`, `RANK`, `LAG`, running totals, rolling windows, filtered aggregates and percentiles.

## Run it

```bash
pip install -r requirements.txt
python src/pipeline.py
python src/forecast.py
python src/build_dashboard.py
python -m pytest
```

For Power BI, follow [powerbi/README.md](powerbi/README.md).

## Limits

- Lost time jumped in late 2021. Changes in service levels or in how staff log incidents could explain part of it, and this data cannot separate those effects.
- Minutes are train delay minutes, not passenger time.
- 61% of records have zero delay minutes. They count as incidents, not delays.
- The 10-minute threshold and the nine cause groups are my own choices, not TTC standards.
- The coverage test shows how close responders would be to delays. It does not show how many minutes they would save.
- The data ends in October 2025. To refresh it, replace the 2025 file in `data/raw` with a newer download and run the steps above.
- A few very long closures move station rankings. The largest is 900 minutes.

## Data and credits

- [TTC Subway Delay Data](https://open.toronto.ca/dataset/ttc-subway-delay-data/), City of Toronto Open Data. Contains information licensed under the Open Government Licence – Toronto.
- The raw files came from the copy in [asvath/SmartTransit](https://github.com/asvath/SmartTransit) (December 2025). Only the data was used.
- Built with help from Claude, an AI assistant.
- Independent project, not affiliated with the TTC or the City of Toronto.
